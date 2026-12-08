"""L'appli locale : on glisse le dossier d'une balade dans le navigateur, on regarde l'agent travailler,
on répond à ses questions avec la photo ou le chant sous les yeux, puis on lit et on imprime le carnet.

    python -m carnet.appli          (ou lancer-appli.bat)

Un petit serveur sur 127.0.0.1, avec la seule bibliothèque standard : rien ne sort de l'ordinateur.
L'agent tourne dans un fil à part et publie ce qu'il fait (carnet/evenements.py) ; la page le reçoit en
direct (Server-Sent Events) et le rejoue en entier si on la recharge.
"""
from __future__ import annotations

import argparse
import functools
import json
import mimetypes
import os
import pathlib
import queue
import re
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import anglais, collection, evenements, partage, render, sciences, telephone, voix
from .ingest import PHOTO_EXT, SOUND_EXT, TIME_IN_NAME

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
DEMO = ROOT / "demo"
SORTIE = ROOT / "sortie"
ENVOIS = SORTIE / "_envois"  # les dossiers glissés dans la page, recopiés ici
LIEUX = {"balade-fontainebleau": "Forêt de Fontainebleau", "balade-camargue": "Camargue", "balade-pyrenees": "Massif du Néouvielle",
         "balade-fontainebleau-automne": "Forêt de Fontainebleau"}
GARDES = PHOTO_EXT | SOUND_EXT | telephone.CATEGORIES["videos"] | {".gpx", ".md", ".json", ".zip"}
JOURNAL = re.compile(r"\[\s*[\d.]+ s\] ")  # une ligne du journal de l'agent, telle que Journal.log l'écrit


def url(path) -> str:
    """Adresse d'un fichier de demo/ ou de sortie/ dans l'appli ; "" pour tout le reste."""
    if not path:
        return ""
    p = pathlib.Path(path).resolve()
    for route, base in (("/demo/", DEMO), ("/sortie/", SORTIE)):
        if p.is_relative_to(base.resolve()):
            return route + urllib.parse.quote(p.relative_to(base.resolve()).as_posix())
    return ""


def liberer_gpu():
    """Entre deux balades, l'appli ne garde rien sur la carte graphique : d'autres programmes peuvent s'en servir."""
    import gc
    gc.collect()
    torch = sys.modules.get("torch")
    if torch is not None and torch.cuda.is_available():
        torch.cuda.empty_cache()


def nom_propre(s: str) -> str:
    return re.sub(r"[^\w-]+", "-", s, flags=re.U).strip("-")[:60] or "balade"


def dossier_cache(o) -> pathlib.Path:
    return pathlib.Path(getattr(o, "cache", None) or (pathlib.Path.home() / ".cache" / "carnet-de-terrain"))


def balades_du_telephone() -> list[dict]:
    """Les balades reçues du téléphone, la plus récente d'abord, et si leur carnet est déjà fait."""
    out = []
    for d in sorted(ENVOIS.glob("telephone-*"), reverse=True) if ENVOIS.exists() else []:
        try:
            fiche = json.loads((d / telephone.FICHE).read_text(encoding="utf-8"))
            bilan = json.loads((d / telephone.RANGEE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue  # envoi pas encore fini
        out.append({"id": d.name, "nom": fiche.get("nom", ""), "debut": fiche.get("debut"), **bilan,
                    "carnet": url(SORTIE / d.name / "carnet.html") if (SORTIE / d.name / "carnet.html").exists() else ""})
    return out[:6]


def preparer(src: pathlib.Path):
    """Un dossier copié depuis le téléphone (sa copie .zip, décompressée ou non) est rangé comme un envoi par le Wi-Fi."""
    for z in list(src.rglob("*.zip")):
        telephone.deballer(z, z.parent)
    for fiche in src.rglob(telephone.FICHE):
        if not (fiche.parent / telephone.RANGEE).exists():
            telephone.ranger(fiche.parent)


class Atelier:
    """Une balade à la fois (une seule carte graphique) : les événements, la question en cours, le fil de l'agent."""

    def __init__(self, options):
        self.o = options
        self.telephone: telephone.Reception | None = None
        self.cond = threading.Condition()
        self.events: list[dict] = []
        self.tour = 0
        self.fil: threading.Thread | None = None
        self.reponses: queue.Queue = queue.Queue()
        self.question = None
        self.seul = False
        self.carnet: pathlib.Path | None = None  # le carnet écrit, que le bouton « envoyer à un ami » recopie
        self.balade: pathlib.Path | None = None  # ses photos et ses chants, pour « partager avec la science »
        self.infos: dict = {}  # son lieu et sa date
        self.partage = threading.Lock()
        self._console = 0.0

    # --- événements -------------------------------------------------------------------------------------
    def publier(self, ev: dict):
        ev = dict(ev, t=round(time.time(), 1))
        for k in ("image", "sonogram", "audio", "fichier"):
            if k in ev:
                ev[k] = url(ev[k])
        with self.cond:
            self.events.append(ev)
            self.cond.notify_all()

    def console(self, ligne: str, retour: bool):
        # ponytail: les barres de progression (\r) sont limitées à 3 par seconde, le reste passe en entier
        now = time.time()
        if not (self.fil and self.fil.is_alive()) or retour and now - self._console < 0.33:
            return
        self._console = now
        self.publier({"type": "console", "ligne": ligne[:300]})

    # --- questions ----------------------------------------------------------------------------------------
    def demander(self, q: dict):
        if self.seul:
            return None
        q = dict(q, id=len(self.events))
        self.question = q
        self.publier(dict(q, type="question", genre=q["type"]))
        r = self.reponses.get()
        self.question = None
        self.publier({"type": "reponse", "id": q["id"], "reponse": r})
        return r

    def repondre(self, qid, r):
        if self.question and self.question["id"] == qid:
            self.reponses.put(r or None)

    def laisser_seul(self):
        self.seul = True
        if self.question:
            self.reponses.put(None)

    # --- l'agent ------------------------------------------------------------------------------------------
    def lancer(self, balade: pathlib.Path, lieu: str, anglais: bool = False) -> bool:
        if self.fil and self.fil.is_alive():
            return False
        with self.cond:
            self.events, self.tour, self.seul, self.carnet = [], self.tour + 1, False, None
            self.balade, self.infos = balade, {}
            self.cond.notify_all()
        self.fil = threading.Thread(target=self._travail, args=(balade, lieu, anglais), daemon=True)
        self.fil.start()
        return True

    def _travail(self, balade: pathlib.Path, lieu: str, en_anglais: bool = False):
        from . import agent
        out = SORTIE / balade.name
        self.publier({"type": "debut", "nom": balade.name, "lieu": lieu, "sortie": str(out)})
        try:
            preparer(balade)
            fichiers = sorted(p for p in balade.rglob("*") if p.is_file())
            self.publier({"type": "balade",
                          "photos": [{"nom": p.name, "url": url(p)} for p in fichiers if p.suffix.lower() in PHOTO_EXT],
                          "sons": [{"nom": p.name, "url": url(p)} for p in fichiers if p.suffix.lower() in SOUND_EXT]})
            o = self.o
            vision = o.llm if o.llm.startswith("ollama:") else None
            c = agent.run(str(balade), str(out), llm_spec=o.llm, lieu=lieu or None, cache_dir=o.cache, online=True,
                          vision_check=vision, poser=True, peinture=o.peinture)
            if en_anglais or getattr(o, "anglais", False):  # la version anglaise, dans le même fichier
                c["en"] = anglais.traduire(c, o.llm, dossier_cache(o))
            credits = render.credits(balade)
            html = out / "carnet.html"
            render.render(c, str(html), credits)
            self.carnet, self.infos = html, {"lieu": c.get("lieu") or "", "date": c.get("date") or ""}
            self.publier({"type": "carnet", "url": url(html) + f"?v={int(time.time())}", "titre": c["titre"],
                          "date": c["date"], "lieu": c["lieu"], "especes": len(c["entries"]),
                          "collection": url(out / "ma-collection.html") + f"?v={int(time.time())}",
                          "saisons": url(out / "saisons.html") + f"?v={int(time.time())}" if c.get("saisons") else "",
                          "saisons_avec": (c.get("saisons") or {}).get("avec", "")})
            pdf = render.to_pdf(c, str(html.with_suffix(".pdf")), credits)
            self.publier({"type": "pdf", "url": url(pdf) if pdf else "",
                          "erreur": "" if pdf else "Il faut Edge, Chrome ou Chromium sur cet ordinateur pour imprimer le PDF."})
            # le carnet est déjà là ; sa lecture à voix haute arrive quelques minutes après, dans la même page
            if not getattr(o, "sans_voix", False):
                try:
                    if voix.lire_carnet(c, out / "_atelier"):
                        if c.get("en"):  # l'étape de la voix entre aussi au journal anglais (le reste vient du cache)
                            c["en"] = anglais.traduire(c, o.llm, dossier_cache(o))
                        render.render(c, str(html), credits)
                        b = c.get("bilan") or {}
                        # le bilan et ses moments forts, que l'appli lit à voix haute dès qu'il est prêt (la fin du travail)
                        self.publier({"type": "voix", "url": url(html) + f"?v={int(time.time())}",
                                      "bilan": url(c.get("voix", {}).get("bilan")),
                                      "moments": [f"{m['time']} · {m['nom']} ({m['etiquette']})" for m in b.get("moments", [])]})
                except Exception:
                    traceback.print_exc()  # pas de voix, mais le carnet reste
        except BaseException as ex:  # SystemExit compris : « aucune photo ni aucun son »
            traceback.print_exc()
            self.publier({"type": "erreur", "message": str(ex) or ex.__class__.__name__})
        finally:
            liberer_gpu()
        self.publier({"type": "fin"})


class Preparations:
    """« Avant la balade » : une préparation à la fois, dans un fil à part ; la page suit ses étapes."""

    def __init__(self, options):
        self.o = options
        self.verrou = threading.Lock()
        self.fil: threading.Thread | None = None
        self.etat: dict = {"etapes": [], "fini": True}

    def lancer(self, lieu: str, date: str, envies: str) -> str:
        """"" si la préparation démarre, sinon pourquoi."""
        import datetime as dt
        if not lieu:
            return "Dis-moi où tu vas."
        try:
            jour = dt.date.fromisoformat(date) if date else dt.date.today() + dt.timedelta(days=1)
        except ValueError:
            return "Je ne comprends pas cette date."
        with self.verrou:
            if self.fil and self.fil.is_alive():
                return "Je prépare déjà une sortie."
            self.etat = {"etapes": [], "fini": False, "lieu": lieu}
            self.fil = threading.Thread(target=self._travail, args=(lieu, jour, envies), daemon=True)
            self.fil.start()
        return ""

    def _travail(self, lieu, jour, envies):
        from . import preparation
        try:
            p = preparation.preparer(lieu, jour, envies, self.o.llm, getattr(self.o, "cache", None), True,
                                     sortie=SORTIE / "preparations" / f"{jour.isoformat()}_{preparation.nom_propre(lieu)}",
                                     suivre=lambda s: self.etat["etapes"].append(s))
            lien = f"{telephone.APPLI}#guetter=" + preparation.pour_telephone(p)
            self.etat["resultat"] = {
                "lieu": p["lieu"], "date": p["date_fr"], "conseil": p["conseil"], "mode": p["mode"], "modele": p["modele"],
                "paris": [{k: e[k] for k in ("fr", "sci", "etiquette", "pourquoi", "nouvelle")} for e in p["paris"]],
                "attendues": len(p["attendues"]), "source": p["source"], "collection": p["collection"],
                "fiche": url(p["html"]) + f"?v={int(time.time())}", "qr": preparation.qr_svg(lien), "lien": lien}
        except Exception as ex:
            traceback.print_exc()
            self.etat["erreur"] = str(ex) or ex.__class__.__name__
        finally:
            self.etat["fini"] = True


class Sortie:
    """Recopie ce que l'agent écrit dans la console vers la page, ligne par ligne, sans rien enlever au terminal."""

    def __init__(self, flux, atelier: Atelier):
        self.flux, self.atelier, self.reste = flux, atelier, ""

    def write(self, s: str):
        self.flux.write(s)
        self.reste += s
        *lignes, self.reste = re.split(r"(\r|\n)", self.reste)
        for ligne, sep in zip(lignes[::2], lignes[1::2]):
            if ligne.strip() and not JOURNAL.match(ligne):  # les étapes du journal arrivent déjà en entier
                self.atelier.console(ligne.strip(), sep == "\r")
        return len(s)

    def flush(self):
        self.flux.flush()

    def __getattr__(self, k):
        return getattr(self.flux, k)


@functools.lru_cache(maxsize=1)
def _mots_des_noms() -> list[tuple[list[str], dict]]:
    from . import checklist
    from .questions import _norm
    return [(re.split(r"[\s'-]+", _norm(s["fr"] + " " + s["sci"])), s) for s in checklist.load().species.values()]


def especes(q: str, limite: int = 8) -> list[dict]:
    """Noms où chaque mot tapé commence un mot du nom (français ou latin, sans accents) : « branchipe stag »."""
    from .questions import _norm
    mots = re.split(r"[\s'-]+", _norm(q))
    if len("".join(mots)) < 2:
        return []
    # ponytail: parcours des 30 000 espèces à chaque frappe, ~20 ms ; un vrai index si la liste grossit
    hits = [s for ws, s in _mots_des_noms() if all(any(w.startswith(m) for w in ws) for m in mots if m)]
    return [{"sci": s["sci"], "fr": s["fr"]} for s in sorted(hits, key=lambda s: -s["obs"])[:limite]]


def demos() -> list[dict]:
    out = []
    for d in sorted(p for p in DEMO.iterdir() if p.is_dir()) if DEMO.exists() else []:
        fichiers = sorted(p for p in d.rglob("*") if p.is_file())
        photos = [p for p in fichiers if p.suffix.lower() in PHOTO_EXT]
        sons = [p for p in fichiers if p.suffix.lower() in SOUND_EXT]
        if photos or sons:
            # la date de la balade, lue dans le nom de sa première photo : deux balades au même endroit se distinguent
            m = TIME_IN_NAME.search((photos or sons)[0].name)
            date = collection.date_fr(f"{m[1]}-{m[2]}-{m[3]}") if m else ""
            out.append({"id": d.name, "lieu": LIEUX.get(d.name, d.name.replace("balade-", "").capitalize()),
                        "photos": len(photos), "sons": len(sons), "apercu": [url(p) for p in photos[:5]], "date": date})
    return out


def handler(atelier: Atelier, port: int, preparations: Preparations | None = None):
    hotes = {f"127.0.0.1:{port}", f"localhost:{port}"}
    preparations = preparations or Preparations(atelier.o)

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _envoyer(self, code: int, corps: bytes = b"", type_: str = "application/json; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def _json(self, obj, code=200):
            self._envoyer(code, json.dumps(obj, ensure_ascii=False).encode())

        def _sur(self) -> bool:
            """Seule la page de l'appli parle au serveur : pas un autre site ouvert dans le navigateur."""
            origine = self.headers.get("Origin")
            if self.headers.get("Host") not in hotes or (origine and urllib.parse.urlsplit(origine).netloc not in hotes):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))  # vidé, sinon Windows coupe la connexion
                self._envoyer(403, b"interdit", "text/plain")
                return False
            return True

        def _corps(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")

        def _fichier(self, base: pathlib.Path, rel: str):
            p = (base / urllib.parse.unquote(rel)).resolve()
            if not p.is_relative_to(base.resolve()) or not p.is_file():
                return self._envoyer(404, b"introuvable", "text/plain")
            type_ = mimetypes.guess_type(p.name)[0] or {".webp": "image/webp", ".woff2": "font/woff2"}.get(p.suffix, "application/octet-stream")
            taille = p.stat().st_size
            debut, fin = 0, taille - 1
            m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))  # pour avancer dans un enregistrement
            m = m if m and (m[1] or m[2]) else None
            if m:
                debut, fin = (int(m[1]), min(int(m[2] or taille - 1), taille - 1)) if m[1] else (max(0, taille - int(m[2])), taille - 1)
            self.send_response(206 if m else 200)
            self.send_header("Content-Type", type_)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(fin - debut + 1))
            if m:
                self.send_header("Content-Range", f"bytes {debut}-{fin}/{taille}")
            self.end_headers()
            with p.open("rb") as f:
                f.seek(debut)
                reste = fin - debut + 1
                while reste > 0:
                    bloc = f.read(min(1 << 20, reste))
                    if not bloc:
                        break
                    self.wfile.write(bloc)
                    reste -= len(bloc)

        def _flux(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            tour, _, i = (self.headers.get("Last-Event-ID") or "").partition("-")
            tour, i = atelier.tour, (int(i) + 1 if i.isdigit() and tour == str(atelier.tour) else 0)
            while True:
                with atelier.cond:
                    atelier.cond.wait_for(lambda: atelier.tour != tour or len(atelier.events) > i, timeout=15)
                    if atelier.tour != tour:  # une nouvelle balade a commencé : on repart de son début
                        tour, i = atelier.tour, 0
                    evs = atelier.events[i:]
                try:
                    if not evs:
                        self.wfile.write(b": rien de neuf\n\n")
                    for ev in evs:
                        self.wfile.write(f"id: {tour}-{i}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n".encode())
                        i += 1
                    self.wfile.flush()
                except OSError:  # la page est fermée
                    return

        def do_GET(self):
            if not self._sur():
                return
            chemin, _, qs = self.path.partition("?")
            if chemin == "/":
                return self._fichier(HERE / "static", "appli.html")
            if chemin == "/api/evenements":
                return self._flux()
            if chemin == "/api/demos":
                return self._json(demos())
            if chemin == "/api/especes":
                return self._json(especes(urllib.parse.parse_qs(qs).get("q", [""])[0]))
            if chemin == "/api/preparation":
                return self._json(preparations.etat)
            if chemin == "/api/telephone":
                etat = atelier.telephone.etat() if atelier.telephone else {"actif": False}
                return self._json(dict(etat, recues=balades_du_telephone()))
            for prefixe, base in (("/static/", HERE / "static"), ("/demo/", DEMO), ("/sortie/", SORTIE)):
                if chemin.startswith(prefixe):
                    return self._fichier(base, chemin[len(prefixe):])
            self._envoyer(404, b"introuvable", "text/plain")

        def do_PUT(self):
            """Un fichier du dossier glissé dans la page : /api/envoi/<balade>/<chemin dans le dossier>."""
            if not self._sur():
                return
            parts = [urllib.parse.unquote(x) for x in self.path.split("?")[0].split("/")[3:]]
            n = int(self.headers.get("Content-Length") or 0)
            bad = len(parts) < 2 or any(x in ("", ".", "..") or re.search(r"[:/\\]", x) for x in parts)
            if bad or pathlib.Path(parts[-1]).suffix.lower() not in GARDES:
                self.rfile.read(n)
                return self._json({"ok": False, "raison": "fichier ignoré"}, 400)
            dest = ENVOIS.joinpath(nom_propre(parts[0]), *parts[1:])
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("wb") as f:
                while n > 0:
                    bloc = self.rfile.read(min(1 << 20, n))
                    if not bloc:
                        break
                    f.write(bloc)
                    n -= len(bloc)
            date = self.headers.get("X-Date")  # la date du fichier sert d'heure aux sons sans heure dans leur nom
            if date and date.isdigit():
                os.utime(dest, (int(date) / 1000, int(date) / 1000))
            self._json({"ok": True})

        def do_POST(self):
            if not self._sur():
                return
            chemin = self.path.split("?")[0]
            corps = self._corps()
            if chemin == "/api/lancer":
                src = corps.get("demo") and DEMO / nom_propre(corps["demo"]) or corps.get("envoi") and ENVOIS / nom_propre(corps["envoi"])
                if not src or not src.is_dir():
                    return self._json({"ok": False, "raison": "Je ne trouve pas ce dossier."}, 404)
                lieu = (corps.get("lieu") or "").strip()[:80] or (LIEUX.get(src.name, "") if corps.get("demo") else "")
                if not lieu and (src / telephone.FICHE).is_file():  # le nom tapé sur le téléphone avant de partir
                    try:
                        lieu = str(json.loads((src / telephone.FICHE).read_text(encoding="utf-8")).get("nom") or "")[:80]
                    except ValueError:
                        pass
                ok = atelier.lancer(src, lieu, bool(corps.get("anglais")))
                return self._json({"ok": ok, "raison": "" if ok else "Une balade est déjà en cours."}, 200 if ok else 409)
            if chemin == "/api/telephone":  # « Recevoir du téléphone » : le serveur du réseau local s'ouvre
                if atelier.telephone is None:
                    port = getattr(atelier.o, "port_telephone", telephone.PORT)
                    try:
                        atelier.telephone = telephone.Reception(ENVOIS, telephone.cle(dossier_cache(atelier.o)), port).demarrer()
                    except OSError:
                        return self._json({"ok": False, "raison": f"Le port {port} est déjà pris : ferme l'autre appli qui s'en sert."}, 409)
                return self._json(dict(atelier.telephone.etat(), ok=True, recues=balades_du_telephone()))
            if chemin == "/api/preparer":  # « Avant la balade » : où, quand, tes envies
                raison = preparations.lancer(str(corps.get("lieu") or "").strip()[:80], str(corps.get("date") or "")[:10],
                                             str(corps.get("envies") or "").strip()[:120])
                return self._json({"ok": not raison, "raison": raison}, 409 if raison else 200)
            if chemin == "/api/reponse":
                atelier.repondre(corps.get("id"), corps.get("reponse"))
                return self._json({"ok": True})
            if chemin == "/api/seul":
                atelier.laisser_seul()
                return self._json({"ok": True})
            if chemin == "/api/partager":  # une copie à envoyer : un seul fichier, qui s'ouvre chez n'importe qui
                if not (atelier.carnet and atelier.carnet.is_file()):
                    return self._json({"ok": False, "raison": "Le carnet n'est pas encore écrit."}, 409)
                try:
                    with atelier.partage:  # deux clics de suite n'écrivent pas le même fichier en même temps
                        r = partage.partager(atelier.carnet, max_mo=9.0)  # la limite la plus courante des messageries
                except Exception as ex:
                    traceback.print_exc()
                    return self._json({"ok": False, "raison": str(ex) or ex.__class__.__name__}, 500)
                return self._json({"ok": True, "url": url(r["chemin"]), "nom": r["nom"], "taille": partage.mo(r["octets"])})
            if chemin == "/api/sciences":  # les observations sûres, prêtes à importer : rien ne part d'ici
                json_ = atelier.carnet and atelier.carnet.with_name("carnet.json")
                if not (json_ and json_.is_file()):
                    return self._json({"ok": False, "raison": "Le carnet n'est pas encore écrit."}, 409)
                try:
                    with atelier.partage:
                        r = sciences.exporter_carnet(json_, balade=atelier.balade, **atelier.infos)
                except Exception as ex:
                    traceback.print_exc()
                    return self._json({"ok": False, "raison": str(ex) or ex.__class__.__name__}, 500)
                return self._json({"ok": True, "lisez_moi": url(r["dossier"] / "LISEZ-MOI.txt"),
                                   **{k: r[k] for k in ("pretes", "espece", "genre", "gardees", "faune_france", "medias", "demo")}})
            if chemin == "/api/ouvrir":  # le dossier du carnet (ou celui des sciences participatives), dans l'explorateur
                ev = next((e for e in reversed(atelier.events) if e["type"] == "debut"), None)
                d = ev and pathlib.Path(ev["sortie"]) / (sciences.DOSSIER if corps.get("quoi") == "sciences" else "")
                if d and d.is_dir():
                    d = str(d)
                    os.startfile(d) if hasattr(os, "startfile") else subprocess.Popen(
                        ["open" if sys.platform == "darwin" else "xdg-open", d])
                return self._json({"ok": bool(ev)})
            self._envoyer(404, b"introuvable", "text/plain")

    return H


class Serveur(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"  # sous Windows, SO_REUSEADDR laisserait deux serveurs sur le même port


def serveur(o) -> tuple[Serveur, Atelier]:
    atelier = Atelier(o)
    evenements.abonnes.append(atelier.publier)
    evenements.repondre = atelier.demander
    try:
        srv = Serveur(("127.0.0.1", o.port), None)
    except OSError:
        srv = Serveur(("127.0.0.1", 0), None)  # port déjà pris (l'appli tourne déjà ?) : un port libre
    srv.RequestHandlerClass = handler(atelier, srv.server_address[1])
    return srv, atelier


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(prog="carnet.appli", description="Carnet de terrain, dans le navigateur, en local.")
    ap.add_argument("--port", type=int, default=8765, help="port local (défaut : 8765, ou un port libre)")
    ap.add_argument("--llm", default="ollama:ministral-3:8b", help="modèle d'écriture, comme pour python -m carnet")
    ap.add_argument("--peinture", default="auto", choices=["auto", "ia", "opencv"], help="aquarelles, comme pour python -m carnet")
    ap.add_argument("--cache", default=None, help="dossier du cache hors-ligne et de la mémoire des réponses")
    ap.add_argument("--sans-navigateur", action="store_true", help="ne pas ouvrir le navigateur")
    ap.add_argument("--sans-voix", action="store_true", help="ne pas lire le carnet à voix haute, comme pour python -m carnet")
    ap.add_argument("--anglais", action="store_true",
                    help="toujours ajouter la version anglaise du carnet, comme pour python -m carnet (sinon : la case de la page)")
    ap.add_argument("--port-telephone", type=int, default=telephone.PORT,
                    help=f"port du réseau local où le téléphone envoie ses balades (défaut : {telephone.PORT})")
    o = ap.parse_args()
    srv, atelier = serveur(o)
    sys.stdout, sys.stderr = Sortie(sys.stdout, atelier), Sortie(sys.stderr, atelier)
    adresse = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"Carnet de terrain est ouvert dans ton navigateur : {adresse}\n(ferme cette fenêtre pour arrêter)", flush=True)
    if o.llm.startswith("ollama:"):
        from .llm import verifier_ollama
        probleme = verifier_ollama(o.llm)
        if probleme:  # l'appli s'ouvre quand même : l'agent ira au bout avec sa règle fixe et des phrases types
            print("Attention : " + probleme.replace("relance avec", "relance l'appli avec"), flush=True)
    if not o.sans_navigateur:
        webbrowser.open(adresse)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
