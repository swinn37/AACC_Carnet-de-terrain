"""Le même sentier, à une autre saison : l'agent reconnaît, dans ta collection, une balade passée par les mêmes
sentiers, et compare les deux côte à côte.

Chaque balade de la collection garde le chemin suivi (carnet/mapping.py) et la position de chaque observation.
Après un carnet, l'agent mesure combien de kilomètres de ce chemin longent (à moins de 150 m) le chemin d'une
balade précédente. À partir d'un kilomètre, et du quart du plus court des deux chemins, c'est le même sentier :
il préfère alors celle d'un autre mois (une autre saison), puis celle qui en partage le plus.

La comparaison ne dit que ce qui se mesure :
- les espèces des deux balades, celles d'une saison seulement, les groupes (plantes, champignons, oiseaux...) ;
- « au même endroit » : les observations des deux balades faites à moins de 350 m l'une de l'autre ;
- pour chaque espèce d'une seule saison, la part de ses observations faites en France le mois de l'autre balade
  (liste hors-ligne des espèces, carnet/data/frequences.tsv.gz) : « hors saison en octobre : 0,1 % de ses
  observations », ou « toujours là en octobre », croisée ailleurs mais pas cette fois.
Le modèle d'écriture n'en fait qu'un court récit, à partir de ces seuls faits, relu par le garde-fou des chiffres.

La page (saisons.html, à côté du carnet) est une seule page HTML, images comprises. Elle ne quitte pas la machine.

    python -m carnet.saisons --balade 2023-10-07 [--avec 2023-05-18] [--collection DOSSIER] [--sortie saisons.html]
"""
from __future__ import annotations

import re

import argparse
import datetime as dt
import math
import os
import pathlib

from . import collection

HERE = pathlib.Path(__file__).parent
SEUIL_M = 150     # un point du chemin à moins de 150 m de l'autre chemin est sur le même sentier
MIN_KM = 1.0      # au moins 1 km en commun...
MIN_PART = 0.25   # ...et au moins le quart du plus court des deux chemins
PAIRE_M = 350     # deux observations à moins de 350 m l'une de l'autre : « au même endroit »
PAIRES = 4        # au plus 4 endroits, à 400 m au moins les uns des autres
HORS_SAISON = 0.02  # moins de 2 % des observations de l'espèce en France ce mois-là : hors saison
# et quatre fois moins qu'au mois où elle a été vue ; deux fois moins : plus rare ; sinon : toujours là
# deux encres et leurs lavis : la première balade (par date), puis la seconde ; vérifiées pour les daltonismes
# (bleu-vert et rouille, écart OKLab de 11 au pire, 23 en vision normale, sur le papier du carnet)
ENCRES = [("#7cc0a9", "#1f8a70"), ("#e59a6c", "#c2541f")]


def _xy(lat: float, lon: float, lat0: float) -> tuple[float, float]:
    return lon * 111320 * math.cos(math.radians(lat0)), lat * 110540


def _ligne(chemin, lat0):
    from shapely.geometry import LineString
    pts = [_xy(la, lo, lat0) for la, lo in chemin]
    return LineString(pts if len(pts) > 1 else pts * 2)


def commun_km(chemin: list, autre: list, seuil: float = SEUIL_M) -> float:
    """Les kilomètres de `chemin` qui longent `autre` à moins de `seuil` mètres."""
    if len(chemin) < 2 or len(autre) < 2:
        return 0.0
    lat0 = chemin[0][0]
    return _ligne(chemin, lat0).intersection(_ligne(autre, lat0).buffer(seuil)).length / 1000


def longueur_km(chemin: list) -> float:
    return _ligne(chemin, chemin[0][0]).length / 1000 if len(chemin) > 1 else 0.0


def distance_m(a: dict, b: dict) -> float:
    (x0, y0), (x1, y1) = _xy(a["lat"], a["lon"], a["lat"]), _xy(b["lat"], b["lon"], a["lat"])
    return math.hypot(x1 - x0, y1 - y0)


def _mois(bid: str) -> int:
    return int(bid[5:7])


def meme_sentier(balades: list[dict], bid: str) -> tuple[dict, float] | None:
    """La balade de la collection qui suit le même sentier que la balade `bid`, et les km en commun ; None sinon.
    D'abord celles d'un autre mois que `bid` (une autre saison), puis celle qui partage le plus de chemin."""
    ici = next((b for b in balades if b["id"] == bid), None)
    if not ici or len(ici.get("chemin") or []) < 2:
        return None
    lici = longueur_km(ici["chemin"])
    choix = []
    for b in balades:
        if b["id"] == bid or b["id"][:10] == bid[:10] or len(b.get("chemin") or []) < 2:
            continue
        km = commun_km(ici["chemin"], b["chemin"])
        if km >= MIN_KM and km >= MIN_PART * min(lici, longueur_km(b["chemin"])):
            choix.append((_mois(b["id"]) != _mois(bid), km, b))
    if not choix:
        return None
    _, km, b = max(choix, key=lambda x: (x[0], x[1]))
    return b, km


def _nom_mois(bid: str) -> str:
    return collection.MOIS[_mois(bid) - 1]


def _de(mois: str) -> str:
    """« d'avril », « d'octobre », « de mai »."""
    return ("d'" if mois[0] in "aeiouéè" else "de ") + mois


def _pct(x: float) -> str:
    v = round(x * 100, 1) if x < 0.1 else round(x * 100)
    return f"{v:g}".replace(".", ",") + " %"


class Saisons:
    """La part des observations de chaque espèce faites en France chaque mois (liste hors-ligne), genre compris."""

    def __init__(self, cl=None):
        if cl is None:
            from . import checklist
            cl = checklist.load()
        if not hasattr(cl, "months"):
            cl._frequencies()
        self.cl = cl
        self._genres: dict[str, list[int]] | None = None

    def mois(self, sci: str) -> list[int] | None:
        m = self.cl.months.get(sci.lower())
        if m:
            return m
        if " " in sci:
            return None
        if self._genres is None:  # un genre (Russula) : la somme de ses espèces
            self._genres = {}
            for k, v in self.cl.months.items():
                g = self._genres.setdefault(k.split()[0], [0] * 12)
                for i, n in enumerate(v):
                    g[i] += n
        return self._genres.get(sci.lower())

    def part(self, sci: str, mois: int) -> float | None:
        m = self.mois(sci)
        return m[mois - 1] / sum(m) if m and sum(m) >= 12 else None

    def phrase(self, sci: str, mois_ici: int, mois_la: int) -> tuple[str, str]:
        """Pour une espèce vue seulement au mois `mois_ici` : ce qu'on sait d'elle au mois `mois_la`.
        Renvoie (étiquette, phrase) ; ("", "") sans données."""
        la, ici = self.part(sci, mois_la), self.part(sci, mois_ici)
        if la is None:
            return "", ""
        nom_la, nom_ici = collection.MOIS[mois_la - 1], collection.MOIS[mois_ici - 1]
        chiffres = f"{_pct(la)} de ses observations en France sont faites en {nom_la}" + (
            f", {_pct(ici)} en {nom_ici}" if ici is not None else "")
        ici = ici if ici is not None else 1 / 12
        if la < HORS_SAISON and ici >= 4 * la:
            return "hors saison", f"Hors saison en {nom_la} : {chiffres}."
        if la < ici / 2:
            return "plus rare", f"Plus rare en {nom_la} : {chiffres}."
        return "toujours là", f"Toujours là en {nom_la}, mais pas dans ce carnet : {chiffres}."


def _fiche(b: dict, o: dict, dossier: pathlib.Path) -> dict:
    v = dossier / "vignettes" / o["vignette"] if o.get("vignette") else None
    ch = dossier / "chants" / o["chant"] if o.get("chant") else None  # l'extrait du chant (collection.noter)
    return dict(o, balade=b["id"], vignette_chemin=str(v) if v and v.exists() else "",
                chant_chemin=str(ch) if ch and ch.exists() else "",
                rang=o.get("rank", "espèce"))


def comparer(dossier, bid: str, autre_id: str | None = None, cl=None) -> dict | None:
    """La comparaison des deux balades, en faits seulement (prête pour JSON). None s'il n'y a pas de même sentier."""
    dossier = pathlib.Path(dossier or collection.DEFAUT)
    balades = collection._charge(dossier)
    ici = next((b for b in balades if b["id"] == bid), None)
    if ici is None:
        return None
    if autre_id:
        la = next((b for b in balades if b["id"] == autre_id), None)
        if la is None or len(ici.get("chemin") or []) < 2 or len(la.get("chemin") or []) < 2:
            return None
        km = commun_km(ici["chemin"], la["chemin"])
    else:
        trouve = meme_sentier(balades, bid)
        if not trouve:
            return None
        la, km = trouve
    a, b = sorted((ici, la), key=lambda x: x["id"])  # la plus ancienne à gauche
    S = Saisons(cl)
    ma, mb = _mois(a["id"]), _mois(b["id"])
    meme_mois = ma == mb
    nom = {a["id"]: _nom_mois(a["id"]) + (f" {a['id'][:4]}" if meme_mois else ""),
           b["id"]: _nom_mois(b["id"]) + (f" {b['id'][:4]}" if meme_mois else "")}

    def gardees(x):  # sûres et probables ; les espèces d'abord, puis genres et familles (non comptés comme espèces)
        return ([_fiche(x, o, dossier) for o in x["obs"] if o["confidence"] in collection.SURES]
                + [_fiche(x, o, dossier) for o in x.get("autres", []) if o["confidence"] in collection.SURES])

    oa, ob = gardees(a), gardees(b)
    sa = {o["sci"]: o for o in oa if o["rang"] == "espèce"}
    sb = {o["sci"]: o for o in ob if o["rang"] == "espèce"}
    # un genre d'une balade et une espèce de ce genre dans l'autre : on ne les dit pas « d'une seule saison »
    genres_a = {s.split()[0] for s in sa} | {o["sci"] for o in oa if o["rang"] == "genre"}
    genres_b = {s.split()[0] for s in sb} | {o["sci"] for o in ob if o["rang"] == "genre"}

    def seule(liste, autres_genres, m_ici, m_la):
        out = []
        for o in liste:
            if o["rang"] == "espèce" and o["sci"] in (sb if liste is oa else sa):
                continue
            if o["rang"] == "genre" and o["sci"] in autres_genres:
                continue
            if o["rang"] not in ("espèce", "genre"):
                continue  # une famille, un règne : trop vague pour dire qu'elle manque à l'autre saison
            etiquette, phrase = S.phrase(o["sci"], m_ici, m_la)
            out.append(dict(o, saison=etiquette, phrase=phrase))
        rang = {"hors saison": 0, "plus rare": 1, "toujours là": 2}  # ce que la saison explique d'abord
        return sorted(out, key=lambda o: rang.get(o["saison"], 3))

    communes = [{"sci": s, "fr": sb[s]["fr"], "group": sb[s]["group"], "a": sa[s], "b": sb[s]} for s in sa if s in sb]
    seulement_a = seule(oa, genres_b, ma, mb)
    seulement_b = seule(ob, genres_a, mb, ma)

    # au même endroit : les paires les plus proches d'abord, une observation par paire, des endroits distincts
    cands = sorted(((distance_m(x, y), x, y) for x in oa for y in ob if x.get("lat") is not None
                    and y.get("lat") is not None), key=lambda t: t[0])
    paires, pris_a, pris_b = [], set(), set()
    for d, x, y in cands:
        if d > PAIRE_M or len(paires) >= PAIRES:
            break
        if id(x) in pris_a or id(y) in pris_b or any(distance_m(y, p["b"]) < 400 for p in paires):
            continue
        pris_a.add(id(x)); pris_b.add(id(y))
        paires.append({"a": x, "b": y, "m": round(d / 10) * 10, "lieu": y.get("near") or x.get("near") or ""})
    paires.sort(key=lambda p: (p["b"].get("n") or 0, p["b"]["time"]))
    for i, p in enumerate(paires, 1):
        p["i"] = i

    ordre = {g: i for i, g in enumerate(collection.GROUPES)}
    groupes = {}
    for cote, liste in (("a", oa), ("b", ob)):
        for o in liste:
            g = groupes.setdefault(o["group"], {"groupe": collection.PLURIEL.get(o["group"], o["group"] + "s"),
                                                "a": 0, "b": 0, "rang": ordre.get(o["group"], 99)})
            g[cote] += 1
    groupes = sorted(groupes.values(), key=lambda g: (-(g["a"] + g["b"]), g["rang"]))

    def infos(x):
        return {"id": x["id"], "date": collection.date_fr(x["id"]), "mois": nom[x["id"]], "titre": x["titre"],
                "lieu": x["lieu"], "km": x["km"], "duree": x["duree"], "carnet": x["carnet"],
                "especes": len({o["sci"] for o in x["obs"] if o["confidence"] in collection.SURES}),
                "chemin": x.get("chemin") or []}

    lieux = list(dict.fromkeys(o.get("near") for o in oa if o.get("near") and o.get("near") in {y.get("near") for y in ob}))
    hors_a = sum(o["saison"] == "hors saison" for o in seulement_a)
    hors_b = sum(o["saison"] == "hors saison" for o in seulement_b)
    return {"a": infos(a), "b": infos(b), "ici": bid, "commun_km": round(km, 1), "lieux": lieux,
            "communes": communes, "seulement_a": seulement_a, "seulement_b": seulement_b, "paires": paires,
            "groupes": groupes, "hors_a": hors_a, "hors_b": hors_b,
            "titre": f"Le même sentier, en {nom[a['id']]} et en {nom[b['id']]}"}


def _noms(liste, k=6) -> str:
    noms = [o["fr"] for o in liste][:k]
    return ", ".join(noms) + ("…" if len(liste) > k else "")


def faits(comp: dict) -> str:
    """Ce que le modèle a le droit de dire : rien d'autre que ces lignes."""
    a, b = comp["a"], comp["b"]

    def tally(cote):
        return ", ".join(f"{g[cote]} {g['groupe'].lower()}" for g in comp["groupes"] if g[cote])
    lignes = [f"- Sentier : {a['lieu'] or b['lieu']} ; {str(comp['commun_km']).replace('.', ',')} km de chemin en commun"
              + (f" ; lieux-dits communs : {', '.join(comp['lieux'][:5])}" if comp["lieux"] else ""),
              f"- Balade en {a['mois']} ({a['date']}) : {tally('a')}",
              f"- Balade en {b['mois']} ({b['date']}) : {tally('b')}",
              "- Espèces des deux balades : " + (_noms(comp["communes"]) or "aucune"),
              f"- Seulement en {a['mois']} : " + (_noms(comp["seulement_a"]) or "aucune"),
              f"- Seulement en {b['mois']} : " + (_noms(comp["seulement_b"]) or "aucune")]
    if comp["seulement_a"]:
        lignes.append(f"- Parmi les {len(comp['seulement_a'])} espèces vues seulement en {a['mois']}, {comp['hors_a']} sont "
                      f"hors saison en {b['mois']} (moins de 2 % de leurs observations en France sont faites ce mois-là)")
    if comp["seulement_b"]:
        lignes.append(f"- Parmi les {len(comp['seulement_b'])} espèces vues seulement en {b['mois']}, {comp['hors_b']} sont "
                      f"hors saison en {a['mois']}")
    for p in comp["paires"][:3]:
        lignes.append(f"- Au même endroit{(' (' + p['lieu'] + ')') if p['lieu'] else ''} : {p['a']['fr']} en {a['mois']}, "
                      f"{p['b']['fr']} en {b['mois']}")
    return "\n".join(lignes)


def recit(comp: dict, llm=None) -> tuple[str, int]:
    """Le court récit de la page : écrit par le modèle à partir des faits, relu par le garde-fou ; sinon une phrase type.
    Renvoie (récit, phrases retirées)."""
    a, b = comp["a"], comp["b"]
    base = (f"Même sentier, autre saison : {str(comp['commun_km']).replace('.', ',')} km parcourus deux fois, "
            f"en {a['mois']} puis en {b['mois']}.")
    if comp["seulement_a"] and comp["hors_a"]:
        base += (f" Sur les {len(comp['seulement_a'])} espèces de {a['mois']} absentes en {b['mois']}, "
                 f"{comp['hors_a']} sont hors saison ce mois-là : c'est le calendrier qui a changé, pas le sentier.")
    if not llm or getattr(llm, "kind", "none") == "none":
        return base, 0
    from .agent import SYSTEM, clean, guard
    f = faits(comp)
    texte = clean(llm.chat(SYSTEM, f + "\n\nÉcris le récit qui ouvre la page : 50 mots au maximum, deux ou trois phrases, "
                           f"qui comparent ce sentier en {a['mois']} et en {b['mois']} et citent trois ou quatre espèces de la "
                           "liste. Ton sobre de relevé naturaliste : seulement des noms d'espèces, des mois, des lieux-dits et "
                           "les chiffres donnés ; aucune description, aucune odeur, lumière ou météo, aucune explication que "
                           "les faits ne donnent pas.", max_tokens=140, temperature=0.2))
    texte = phrases_entieres(texte)
    texte, n = guard(texte, f)
    return (texte or base), n


def phrases_entieres(texte: str, mots: int = 55) -> str:
    """Le modèle continue parfois après son récit par des listes (« Mai 2023 : 6 oiseaux, 7 plantes, ») jusqu'à la limite
    de jetons : on ne garde que des phrases finies, avant la première liste, tant qu'elles tiennent dans les 50 mots
    demandés (un peu de marge)."""
    garde, n = [], 0
    for ph in re.split(r"(?<=[.!?…])\s+", texte.strip()):
        n += len(ph.split())
        bouts = ph.split(",")
        liste = len(bouts) >= 4 and len(ph.split()) / len(bouts) <= 4  # « Pic noir, Rossignol philomèle, Mycène rose, … »
        if not re.search(r"[.!?…]$", ph) or n > mots or liste:
            break
        garde.append(ph)
    return " ".join(garde)


def carte(comp: dict, cache, online: bool = True) -> dict:
    """Les deux chemins sur la même carte aquarelle : la première balade en bleu-vert, tirets ; la seconde en rouille,
    pointillés ; un repère numéroté par endroit revu."""
    from . import mapping
    a, b = comp["a"], comp["b"]
    pts = [{"lat": la, "lon": lo, "kind": "photo", "time": "", "n": None} for la, lo in a["chemin"] + b["chemin"]]
    for p in comp["paires"]:
        x, y = p["a"], p["b"]
        pts.append({"lat": (x["lat"] + y["lat"]) / 2, "lon": (x["lon"] + y["lon"]) / 2, "kind": "photo", "time": "",
                    "n": p["i"], "couleur": "#4a3a2c"})
    return mapping.build_map(pts, cache, online=online, trace=b["chemin"], couleurs=ENCRES[1],
                             autres=[(a["chemin"], ENCRES[0])], drapeaux=False)


def page(comp: dict, out_html, cache=None, online: bool = True, liens: dict | None = None, texte: str = "") -> str:
    """Écrit la page de la comparaison (une seule page HTML, images comprises)."""
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from .render import datauri
    out = pathlib.Path(out_html)
    cache = pathlib.Path(cache or (pathlib.Path.home() / ".cache" / "carnet-de-terrain"))
    for cote in ("a", "b"):
        x = comp[cote]
        lien = (liens or {}).get(x["id"][:10], "")
        if not lien:
            try:
                lien = pathlib.Path(os.path.relpath(x["carnet"], out.resolve().parent)).as_posix()
            except ValueError:  # Windows : carnet sur un autre disque
                lien = pathlib.Path(x["carnet"]).as_uri()
        x["lien"] = lien

    def img(o):
        return datauri(o["vignette_chemin"]) if o.get("vignette_chemin") else ""

    def chant(o):  # le chant enregistré, à réécouter depuis la page (qui reste un seul fichier)
        return datauri(o["chant_chemin"]) if o.get("chant_chemin") else ""
    for o in comp["seulement_a"] + comp["seulement_b"]:
        o["image_uri"], o["chant_uri"] = img(o), chant(o)
    for c in comp["communes"] + comp["paires"]:
        c["image_a"], c["image_b"], c["chant_a"], c["chant_b"] = img(c["a"]), img(c["b"]), chant(c["a"]), chant(c["b"])
    try:
        svg = carte(comp, cache, online)["svg"]
    except Exception as ex:  # pas de tuiles en cache et pas de réseau : la page sans la carte
        print("Carte des deux saisons impossible :", ex)
        svg = ""
    fonts = {k: datauri(HERE / "static" / "fonts" / f) for k, f in
             (("caveat", "caveat.woff2"), ("fell", "fell.woff2"), ("fell_italic", "fell-italic.woff2"))}
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html", "j2"]))
    maxi = max([max(g["a"], g["b"]) for g in comp["groupes"]] or [1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(env.get_template("saisons.html.j2").render(s=comp, carte=svg, fonts=fonts, maxi=maxi,
                                                              texte=texte or recit(comp)[0], encres=ENCRES),
                   encoding="utf-8")
    return str(out)


def noter(c: dict, debut: dt.datetime, carnet, dossier=None, llm=None, cache=None, online: bool = True) -> str | None:
    """Après collection.noter : cherche dans la collection une balade passée par les mêmes sentiers. S'il y en a une,
    écrit saisons.html à côté du carnet, marque les planches revues au même endroit (e["meme_endroit"]) et le tampon
    de la couverture (c["saisons"]). Renvoie le détail de l'étape pour le journal (None si la collection est vide)."""
    dossier = pathlib.Path(dossier or collection.DEFAUT)
    bid = debut.strftime("%Y-%m-%dT%H:%M")  # comme collection.noter
    autres = [b for b in collection._charge(dossier) if b["id"] != bid]
    if not autres:
        return None
    comp = comparer(dossier, bid)
    if not comp:
        return (f"aucune de tes {len(autres)} autres balades ne suit ces sentiers" if len(autres) > 1 else
                "ta seule autre balade ne suit pas ces sentiers")
    texte, retirees = recit(comp, llm)
    carnet = pathlib.Path(carnet)
    page(comp, carnet.parent / "saisons.html", cache, online, texte=texte)
    ici, la = (comp["a"], comp["b"]) if comp["a"]["id"] == bid else (comp["b"], comp["a"])
    cote_ici = "a" if ici is comp["a"] else "b"
    cote_la = "b" if cote_ici == "a" else "a"
    for p in comp["paires"]:
        x, y = p[cote_ici], p[cote_la]
        for e in c["entries"]:
            if x.get("n") is not None and e.get("n") == x["n"]:
                e["meme_endroit"] = (f"Au même endroit le {la['date']} : {y['fr']}"
                                     + (f" ({y['rank']})" if y.get("rank", "espèce") != "espèce" else "")
                                     + (f", à {p['m']} m d'ici" if p["m"] >= 50 else ""))
    avant = la["id"] < ici["id"]
    km = str(comp["commun_km"]).replace(".", ",")
    c["saisons"] = {"page": "saisons.html", "chiffre": f"{km} km",
                    "texte": f"{'déjà parcourus' if avant else 'parcourus aussi'} le {la['date']}",
                    "avec": la["date"]}
    sa, sb = comp["seulement_a"], comp["seulement_b"]
    detail = (f"{km} km de cette balade longent ta balade du {la['date']}" + (f" ({la['lieu']})" if la["lieu"] else "")
              + f" : je compare les deux saisons — {collection._pl(len(comp['communes']), 'espèce', 'espèces')} aux deux, "
              f"{len(sa)} seulement en {comp['a']['mois']}, {len(sb)} seulement en {comp['b']['mois']}")
    if sa:
        detail += f" ; {comp['hors_a']} des {len(sa)} de {comp['a']['mois']} sont hors saison en {comp['b']['mois']}"
    if sb:
        detail += f", {comp['hors_b']} des {len(sb)} {_de(comp['b']['mois'])} hors saison en {comp['a']['mois']}"
    if comp["paires"]:
        detail += f" ; {collection._pl(len(comp['paires']), 'endroit revu', 'endroits revus')}"
    if retirees:
        detail += f" ; {retirees} phrase(s) du récit retirée(s) par le garde-fou"
    return detail


def main():
    ap = argparse.ArgumentParser(prog="carnet.saisons",
                                 description="Le même sentier à deux saisons : compare deux balades de ta collection.")
    ap.add_argument("--balade", required=True, metavar="AAAA-MM-JJ", help="la balade à comparer (sa date)")
    ap.add_argument("--avec", default=None, metavar="AAAA-MM-JJ",
                    help="l'autre balade (sinon : celle de ta collection qui suit le plus les mêmes sentiers)")
    ap.add_argument("--collection", default=None, metavar="DOSSIER", help=f"dossier de la collection (défaut : {collection.DEFAUT})")
    ap.add_argument("--sortie", default="saisons.html", help="page à écrire (défaut : saisons.html)")
    ap.add_argument("--llm", default="none", help="modèle qui écrit le récit : ollama:<modèle> ou none (défaut : phrase type)")
    ap.add_argument("--cache", default=None, help="dossier du cache hors-ligne (tuiles de la carte)")
    ap.add_argument("--hors-ligne", action="store_true", help="n'utiliser que le cache, aucune connexion")
    ap.add_argument("--lien", action="append", default=[], metavar="AAAA-MM-JJ=CARNET",
                    help="carnet de la balade de cette date, vu depuis la page (si les carnets ont été déplacés)")
    a = ap.parse_args()
    dossier = pathlib.Path(a.collection or collection.DEFAUT)
    ids = [b["id"] for b in collection._charge(dossier)]
    bid = next((i for i in ids if i.startswith(a.balade)), None)
    avec = next((i for i in ids if i.startswith(a.avec)), None) if a.avec else None
    if not bid or (a.avec and not avec):
        raise SystemExit(f"Balade introuvable dans {dossier} : {a.balade if not bid else a.avec} "
                         f"(balades : {', '.join(i[:10] for i in ids) or 'aucune'})")
    comp = comparer(dossier, bid, avec)
    if not comp:
        raise SystemExit("Ces deux balades ne suivent pas les mêmes sentiers." if avec else
                         "Aucune autre balade de ta collection ne suit les mêmes sentiers.")
    from .llm import LLM
    texte, _ = recit(comp, LLM(a.llm, a.cache) if a.llm != "none" else None)
    print("Page écrite :", page(comp, a.sortie, a.cache, not a.hors_ligne, dict(x.split("=", 1) for x in a.lien), texte))


if __name__ == "__main__":
    main()
