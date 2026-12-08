"""Ta collection : toutes les espèces de toutes tes balades, rangées sur ton ordinateur.

Après chaque carnet, l'agent y range la balade et la compare aux balades d'avant (dans l'ordre des dates,
pas des lancements). Dans le carnet, il signale les premières fois (première rencontre avec l'espèce,
premier chant enregistré, première photo) et, pour les autres, depuis quand l'espèce est dans ta collection.
Une balade relancée remplace la précédente : rien n'est compté deux fois. Les observations « à confirmer »
sont gardées, mais ne comptent ni dans la collection ni comme première fois tant qu'elles ne sont pas confirmées.

Le dossier de la collection (par défaut ~/.cache/carnet-de-terrain/collection/) contient collection.json,
une vignette par espèce et par balade, et l'extrait de chaque chant enregistré (chants/), à réécouter depuis la page.
Il ne quitte pas la machine ; pour tout oublier, efface-le.

    python -m carnet.collection [--collection DOSSIER] [--sortie ma-collection.html]

Depuis une autre interface : resume() donne toute la collection (un dict prêt pour JSON),
page() écrit la page « Ma collection » (une seule page HTML, images comprises).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import shutil

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
        "décembre"]  # comme agent.MOIS, sans charger tout l'agent (OpenCV...) pour une page de collection
HERE = pathlib.Path(__file__).parent
DEFAUT = pathlib.Path.home() / ".cache" / "carnet-de-terrain" / "collection"
SURES = ("sûr", "probable")
GROUPES = ["Oiseau", "Papillon", "Insecte", "Coléoptère", "Araignée", "Crustacé", "Plante", "Fougère", "Conifère",
           "Champignon", "Être vivant"]
PLURIEL = {"Oiseau": "Oiseaux", "Animal": "Animaux", "Être vivant": "Autres êtres vivants"}


def date_fr(iso: str) -> str:
    d = dt.date.fromisoformat(iso[:10])
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}"


def _pl(n: int, un: str, plusieurs: str) -> str:
    return f"{n} {un if n == 1 else plusieurs}"


def _liste(noms: list[str], k: int = 5) -> str:
    return ", ".join(noms[:k]) + ("…" if len(noms) > k else "")


def _charge(dossier: pathlib.Path) -> list[dict]:
    f = dossier / "collection.json"
    return json.loads(f.read_text(encoding="utf-8"))["balades"] if f.exists() else []


def _vignette(src: str, dest: pathlib.Path) -> str:
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    im.thumbnail((480, 480))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "WEBP", quality=80)
    return dest.name


def _chant(src: str | None, dest: pathlib.Path) -> str:
    """L'extrait du chant tel que le carnet le fait entendre (quelques secondes, en MP3), gardé pour la page."""
    if not src or not pathlib.Path(src).exists():
        return ""
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest.name


def noter(c: dict, debut: dt.datetime, carnet, dossier=None) -> str:
    """Range la balade `c` (le résultat de agent.run) dans la collection, marque ses premières fois
    (e["premiere"], e["deja"], c["collection"]) et écrit ma-collection.html à côté du carnet.
    Renvoie le détail de l'étape pour le journal de l'agent."""
    from . import checklist
    cl = checklist.load()
    dossier = pathlib.Path(dossier or DEFAUT)
    carnet = pathlib.Path(carnet)
    bid = debut.strftime("%Y-%m-%dT%H:%M")  # ponytail: une balade = son heure de départ, deux balades ne partent pas à la même minute
    ici, autres = [], []  # (entrée du carnet, observation rangée) ; les genres, familles... à part
    for e in c["entries"]:
        espece = e["rank"] == "espèce"  # un genre ou une famille n'est pas une espèce de plus : gardé à part
        sci = (cl.get(e["sci"]) or {}).get("sci", e["sci"]) if espece else e["sci"]  # ancien nom (Sylvia → Curruca)
        art = e.get("image") or e.get("sonogram")
        v = _vignette(art, dossier / "vignettes" / f"{bid.replace(':', '')}_{sci.replace(' ', '_')}.webp") \
            if art and pathlib.Path(art).exists() else ""
        o = {"sci": sci, "fr": e["fr"], "group": e["group"], "kind": e["kind"], "confidence": e["confidence"],
             "time": e["time"], "near": e.get("near") or "", "vignette": v, "aquarelle": bool(e.get("image")),
             "chant": _chant(e.get("audio"), dossier / "chants" / f"{bid.replace(':', '')}_{sci.replace(' ', '_')}.mp3")}
        # où et dans quel ordre : de quoi reconnaître le même sentier à une autre saison (carnet/saisons.py)
        o.update({k: e[k] for k in ("n", "lat", "lon") if e.get(k) is not None})
        if espece:
            ici.append((e, o))
        else:
            autres.append(dict(o, rank=e["rank"]))
    balades = [b for b in _charge(dossier) if b["id"] != bid] + [
        {"id": bid, "titre": c["titre"], "lieu": c["lieu"], "km": round(c["km"], 1), "duree": c["duree"],
         "carnet": str(carnet.resolve()), "obs": [o for _, o in ici], "autres": autres,
         "chemin": [list(p) for p in (c.get("carte") or {}).get("chemin", [])]}]
    balades.sort(key=lambda b: b["id"])
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "collection.json").write_text(json.dumps({"balades": balades}, ensure_ascii=False, indent=1),
                                             encoding="utf-8")

    premier = not any(b["id"] < bid for b in balades)
    avant = [(b, o) for b in balades if b["id"] < bid for o in b["obs"] if o["confidence"] in SURES]
    sures = [(e, o) for e, o in ici if o["confidence"] in SURES]
    total = len({o["sci"] for b in balades for o in b["obs"] if o["confidence"] in SURES})
    nouvelles, chants, photos, revues = [], [], [], []
    for e, o in [] if premier else sures:  # premier carnet : tout serait « première fois », on le dit une seule fois
        deja = [(b, x) for b, x in avant if x["sci"] == o["sci"]]
        if not deja:
            e["premiere"] = "Première fois !"
            nouvelles.append(e["fr"])
            continue
        if "son" in o["kind"] and not any("son" in x["kind"] for _, x in deja):
            e["premiere"] = "Premier chant"
            chants.append(e["fr"])
        elif "photo" in o["kind"] and not any("photo" in x["kind"] for _, x in deja):
            e["premiere"] = "Première photo"
            photos.append(e["fr"])
        b0 = deja[0][0]
        n = len({b["id"] for b, _ in deja}) + 1
        e["deja"] = (f"Dans ta collection depuis le {date_fr(b0['id'])}" + (f" ({b0['lieu']})" if b0["lieu"] else "")
                     + f" · {n}e rencontre")
        revues.append(e["fr"])

    n_prem = len(nouvelles) + len(chants) + len(photos)
    if premier:
        chiffre, texte = len({o["sci"] for _, o in sures}), "espèces ouvrent ta collection"
    elif n_prem:
        chiffre, texte = n_prem, "première fois" if n_prem == 1 else "premières fois"
    else:
        chiffre, texte = total, "espèces dans ta collection"
    c["collection"] = {"chiffre": chiffre, "texte": texte, "page": "ma-collection.html", "total": total}
    page(dossier, carnet.parent / "ma-collection.html")

    attente = len(ici) - len(sures)
    attente = f" ({_pl(attente, 'à confirmer, pas encore comptée', 'à confirmer, pas encore comptées')})" if attente else ""
    if premier:
        return f"premier carnet de ta collection : {_pl(chiffre, 'espèce', 'espèces')} pour commencer{attente}"
    faits = []
    if nouvelles:
        faits.append(f"{_pl(len(nouvelles), 'espèce jamais rencontrée', 'espèces jamais rencontrées')} avant : {_liste(nouvelles)}")
    if chants:
        faits.append("premier chant enregistré pour " + _liste(chants))
    if photos:
        faits.append("première photo pour " + _liste(photos))
    if revues:
        faits.append(f"{_pl(len(revues), 'retrouvaille', 'retrouvailles')} : {_liste(revues)}")
    return (" ; ".join(faits) + f"{attente} ; ta collection compte maintenant {_pl(total, 'espèce', 'espèces')} "
            f"en {_pl(len(balades), 'balade', 'balades')}")


def resume(dossier=None) -> dict:
    """Toute la collection, prête pour JSON : les balades (la plus récente d'abord), les espèces
    (par groupe puis par nom), celles qui restent à confirmer, et les totaux."""
    dossier = pathlib.Path(dossier or DEFAUT)
    balades = _charge(dossier)
    esp: dict[str, dict] = {}
    for b in balades:
        for o in b["obs"]:
            s = esp.setdefault(o["sci"], {"sci": o["sci"], "fr": o["fr"], "group": o["group"], "vignette": "",
                                          "aquarelle": False, "chant": "", "chant_de": None, "rencontres": [],
                                          "a_confirmer": 0})
            if o["vignette"] and (o["aquarelle"] or not s["aquarelle"]):  # la plus récente aquarelle, sinon un sonogramme
                s["vignette"], s["aquarelle"] = str(dossier / "vignettes" / o["vignette"]), o["aquarelle"]
            if o["confidence"] not in SURES:
                s["a_confirmer"] += 1
                continue
            chant = dossier / "chants" / o["chant"] if o.get("chant") else None  # le plus récent, d'une balade comptée
            if chant and chant.exists():
                s["chant"] = str(chant)
                s["chant_de"] = {"date": date_fr(b["id"]), "lieu": b["lieu"], "heure": o["time"]}
            s["fr"], s["group"] = o["fr"], o["group"]
            s["rencontres"].append({"balade": b["id"], "date": date_fr(b["id"]), "lieu": b["lieu"], "heure": o["time"],
                                    "lieu_dit": o["near"], "kind": o["kind"], "confidence": o["confidence"]})
    especes = []
    for s in esp.values():
        r = s.pop("rencontres")
        if not r:
            continue
        s.update({"vu": any("photo" in x["kind"] for x in r), "entendu": any("son" in x["kind"] for x in r),
                  "certitude": "sûr" if any(x["confidence"] == "sûr" for x in r) else "probable",
                  "premiere": r[0], "derniere": r[-1], "n_balades": len({x["balade"] for x in r}), "rencontres": r})
        especes.append(s)
    rang = {g: i for i, g in enumerate(GROUPES)}
    especes.sort(key=lambda s: (rang.get(s["group"], len(GROUPES)), s["fr"].lower()))
    premieres = {}
    for s in especes:
        premieres[s["premiere"]["balade"]] = premieres.get(s["premiere"]["balade"], 0) + 1
    vues = {s["sci"] for s in especes}
    return {
        "balades": [{"id": b["id"], "date": date_fr(b["id"]), "titre": b["titre"], "lieu": b["lieu"], "km": b["km"],
                     "duree": b["duree"], "carnet": b["carnet"],
                     "especes": len({o["sci"] for o in b["obs"] if o["confidence"] in SURES}),
                     "nouvelles": premieres.get(b["id"], 0)} for b in reversed(balades)],
        "especes": especes,
        "a_confirmer": sorted((s["fr"] for s in esp.values() if s["a_confirmer"] and s["sci"] not in vues), key=str.lower),
        "totaux": {"especes": len(especes), "balades": len(balades), "vues": sum(s["vu"] for s in especes),
                   "entendues": sum(s["entendu"] for s in especes), "chants": sum(bool(s["chant"]) for s in especes),
                   "km": round(sum(b["km"] for b in balades), 1),
                   "depuis": date_fr(balades[0]["id"]) if balades else ""},
    }


def page(dossier=None, out_html="ma-collection.html", liens: dict | None = None) -> str:
    """Écrit la page « Ma collection ». liens : {"AAAA-MM-JJ": chemin du carnet vu depuis la page},
    pour une page publiée ailleurs que là où les carnets ont été écrits."""
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from .render import datauri
    out = pathlib.Path(out_html)
    r = resume(dossier)
    for b in r["balades"]:
        lien = (liens or {}).get(b["id"][:10], "")
        if not lien:  # ponytail: pas de test d'existence, le carnet de la balade du jour s'écrit juste après cette page
            try:
                lien = pathlib.Path(os.path.relpath(b["carnet"], out.resolve().parent)).as_posix()
            except ValueError:  # Windows : carnet sur un autre disque
                lien = pathlib.Path(b["carnet"]).as_uri()
        b["lien"] = lien
    groupes: dict[str, list] = {}
    for s in r["especes"]:
        s["image_uri"] = datauri(s["vignette"]) if s["vignette"] and pathlib.Path(s["vignette"]).exists() else ""
        s["chant_uri"] = datauri(s["chant"]) if s["chant"] else ""  # dans la page : elle reste un seul fichier
        groupes.setdefault(PLURIEL.get(s["group"], s["group"] + "s"), []).append(s)
    fonts = {k: datauri(HERE / "static" / "fonts" / f) for k, f in
             (("caveat", "caveat.woff2"), ("fell", "fell.woff2"), ("fell_italic", "fell-italic.woff2"))}
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html", "j2"]))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(env.get_template("collection.html.j2").render(r=r, groupes=groupes, fonts=fonts), encoding="utf-8")
    return str(out)


def main():
    ap = argparse.ArgumentParser(prog="carnet.collection", description="Écrit la page « Ma collection » : toutes les espèces de tes balades.")
    ap.add_argument("--collection", default=None, metavar="DOSSIER", help=f"dossier de la collection (défaut : {DEFAUT})")
    ap.add_argument("--sortie", default="ma-collection.html", help="page à écrire (défaut : ma-collection.html)")
    ap.add_argument("--lien", action="append", default=[], metavar="AAAA-MM-JJ=CARNET",
                    help="carnet de la balade de cette date, vu depuis la page (si les carnets ont été déplacés)")
    a = ap.parse_args()
    print("Collection écrite :", page(a.collection, a.sortie, dict(x.split("=", 1) for x in a.lien)))


if __name__ == "__main__":
    main()
