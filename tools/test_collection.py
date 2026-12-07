"""Vérifie la collection entre les balades : premières fois, retrouvailles, balade relancée, page, sans aucun modèle.

    python tools/test_collection.py
"""
import datetime as dt
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carnet import collection  # noqa: E402

tmp = pathlib.Path(tempfile.mkdtemp())
from PIL import Image  # noqa: E402

AQUARELLE, SONOGRAMME = tmp / "aquarelle.webp", tmp / "sonogramme.png"
Image.new("RGBA", (800, 600), (120, 160, 90, 255)).save(AQUARELLE)
Image.new("RGB", (1200, 300), (40, 40, 40)).save(SONOGRAMME)


def entree(sci, fr, kind, conf="sûr", rank="espèce", group="Plante"):
    e = {"sci": sci, "fr": fr, "kind": kind, "confidence": conf, "rank": rank, "group": group, "time": "10 h 31", "near": "Mont Ussy"}
    if "photo" in kind:
        e["image"] = str(AQUARELLE)
    if "son" in kind:
        e["sonogram"] = str(SONOGRAMME)
    return e


def balade(debut, lieu, *entries):
    c = {"titre": f"Balade à {lieu}", "lieu": lieu, "km": 6.04, "duree": "3 h 05", "entries": [dict(e) for e in entries]}
    detail = collection.noter(c, debut, sortie / "carnet.html", dossier)
    return c, {e["sci"]: e for e in c["entries"]}, detail


dossier, sortie = tmp / "collection", tmp / "sortie"
sortie.mkdir()
(sortie / "carnet.html").write_text("carnet", encoding="utf-8")
F = dt.datetime(2023, 5, 18, 10, 24)
C = dt.datetime(2026, 5, 24, 13, 50)

# premier carnet : pas de « première fois » sur chaque planche, une seule phrase pour le dire
c, e, detail = balade(F, "Forêt de Fontainebleau",
                      entree("Luscinia megarhynchos", "Rossignol philomèle", "son", group="Oiseau"),
                      entree("Polygonatum odoratum", "Sceau-de-Salomon odorant", "photo", conf="probable"),
                      entree("Viola canina", "Violette des chiens", "photo", conf="à confirmer"),
                      entree("Chirocephalidae", "Branchipe", "photo", rank="famille", group="Crustacé"))
assert not any("premiere" in x or "deja" in x for x in e.values()), e
assert c["collection"] == {"chiffre": 2, "texte": "espèces ouvrent ta collection", "page": "ma-collection.html"}, c["collection"]
assert detail == "premier carnet de ta collection : 2 espèces pour commencer (1 à confirmer, pas encore comptée)", detail
assert (sortie / "ma-collection.html").exists()

# deuxième balade : nouvelle espèce, ancien nom de BirdNET ramené au nom actuel, première photo d'un oiseau déjà entendu,
# espèce « à confirmer » la première fois puis sûre : elle compte enfin comme première fois
camargue = (entree("Luscinia megarhynchos", "Rossignol philomèle", "photo+son", group="Oiseau"),
            entree("Sylvia melanocephala", "Fauvette mélanocéphale", "son", group="Oiseau"),
            entree("Viola canina", "Violette des chiens", "photo"),
            entree("Cuculus canorus", "Coucou gris", "son", conf="à confirmer", group="Oiseau"))
c, e, detail = balade(C, "Camargue", *camargue)
assert e["Luscinia megarhynchos"]["premiere"] == "Première photo", e
assert e["Luscinia megarhynchos"]["deja"] == "Dans ta collection depuis le 18 mai 2023 (Forêt de Fontainebleau) · 2e rencontre"
assert e["Sylvia melanocephala"]["premiere"] == "Première fois !" and "deja" not in e["Sylvia melanocephala"]
assert e["Viola canina"]["premiere"] == "Première fois !"
assert "premiere" not in e["Cuculus canorus"], "une observation à confirmer n'est pas une première fois"
assert c["collection"]["chiffre"] == 3 and c["collection"]["texte"] == "premières fois", c["collection"]
assert detail.startswith("2 espèces jamais rencontrées avant : Fauvette mélanocéphale, Violette des chiens ; "
                         "première photo pour Rossignol philomèle ; 1 retrouvaille : Rossignol philomèle"), detail
assert detail.endswith("ta collection compte maintenant 4 espèces en 2 balades"), detail

# même balade relancée : elle remplace la précédente, rien n'est compté deux fois
c2, e2, detail2 = balade(C, "Camargue", *camargue)
assert detail2 == detail and c2["collection"] == c["collection"]
r = collection.resume(dossier)
assert r["totaux"] == {"especes": 4, "balades": 2, "vues": 3, "entendues": 2, "km": 12.0, "depuis": "18 mai 2023"}, r["totaux"]
assert [b["lieu"] for b in r["balades"]] == ["Camargue", "Forêt de Fontainebleau"]
assert [b["nouvelles"] for b in r["balades"]] == [2, 2]
assert r["a_confirmer"] == ["Coucou gris"], r["a_confirmer"]
sp = {s["sci"]: s for s in r["especes"]}
assert set(sp) == {"Luscinia megarhynchos", "Curruca melanocephala", "Viola canina", "Polygonatum odoratum"}
rossignol = sp["Luscinia megarhynchos"]
assert rossignol["n_balades"] == 2 and rossignol["vu"] and rossignol["entendu"] and rossignol["aquarelle"]
assert rossignol["premiere"]["date"] == "18 mai 2023" and rossignol["derniere"]["lieu"] == "Camargue"
assert sp["Polygonatum odoratum"]["certitude"] == "probable"
assert [s["group"] for s in r["especes"]][:2] == ["Oiseau", "Oiseau"], "les oiseaux d'abord"
json.dumps(r)  # prêt pour une autre interface

# une balade plus ancienne ajoutée après coup : les premières fois suivent les dates, pas l'ordre des lancements
balade(dt.datetime(2020, 4, 1, 9, 0), "Marais", entree("Luscinia megarhynchos", "Rossignol philomèle", "son", group="Oiseau"))
r = collection.resume(dossier)
assert {s["sci"]: s for s in r["especes"]}["Luscinia megarhynchos"]["premiere"]["date"] == "1er avril 2020"
assert r["totaux"]["depuis"] == "1er avril 2020"

# la page : une seule page HTML, vignettes comprises, avec un lien vers chaque carnet
html = (sortie / "ma-collection.html").read_text(encoding="utf-8")
assert "Ma collection" in html and "Fauvette mélanocéphale" in html and 'href="carnet.html"' in html, html[:200]
assert html.count("data:image/webp;base64,") == 4 and "Coucou gris" in html
out = collection.page(dossier, tmp / "publie" / "ma-collection.html", {"2023-05-18": "fontainebleau.html"})
assert 'href="fontainebleau.html"' in pathlib.Path(out).read_text(encoding="utf-8")
assert "encore vide" in pathlib.Path(collection.page(tmp / "vide", tmp / "vide.html")).read_text(encoding="utf-8")

print("collection : premières fois, retrouvailles, balade relancée, ordre des dates et page vérifiés")
