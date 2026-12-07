"""Ta collection d'une balade à l'autre : premières fois, retrouvailles, balade relancée, ordre des dates, page."""
import datetime as dt
import json
import pathlib

import pytest
from PIL import Image

from carnet import collection

F = dt.datetime(2023, 5, 18, 10, 24)
C = dt.datetime(2026, 5, 24, 13, 50)


class Collection:
    """Une collection neuve, et de quoi y ranger des balades comme le fait l'agent."""

    def __init__(self, tmp: pathlib.Path):
        self.tmp, self.dossier, self.sortie = tmp, tmp / "collection", tmp / "sortie"
        self.sortie.mkdir()
        (self.sortie / "carnet.html").write_text("carnet", encoding="utf-8")
        self.aquarelle, self.sonogramme = tmp / "aquarelle.webp", tmp / "sonogramme.png"
        Image.new("RGBA", (800, 600), (120, 160, 90, 255)).save(self.aquarelle)
        Image.new("RGB", (1200, 300), (40, 40, 40)).save(self.sonogramme)

    def entree(self, sci, fr, kind, conf="sûr", rank="espèce", group="Plante"):
        e = {"sci": sci, "fr": fr, "kind": kind, "confidence": conf, "rank": rank, "group": group, "time": "10 h 31",
             "near": "Mont Ussy"}
        if "photo" in kind:
            e["image"] = str(self.aquarelle)
        if "son" in kind:
            e["sonogram"] = str(self.sonogramme)
        return e

    def balade(self, debut, lieu, *entries):
        c = {"titre": f"Balade à {lieu}", "lieu": lieu, "km": 6.04, "duree": "3 h 05", "entries": [dict(e) for e in entries]}
        detail = collection.noter(c, debut, self.sortie / "carnet.html", self.dossier)
        return c, {e["sci"]: e for e in c["entries"]}, detail

    def fontainebleau(self):
        return self.balade(F, "Forêt de Fontainebleau",
                           self.entree("Luscinia megarhynchos", "Rossignol philomèle", "son", group="Oiseau"),
                           self.entree("Polygonatum odoratum", "Sceau-de-Salomon odorant", "photo", conf="probable"),
                           self.entree("Viola canina", "Violette des chiens", "photo", conf="à confirmer"),
                           self.entree("Chirocephalidae", "Branchipe", "photo", rank="famille", group="Crustacé"))

    def camargue(self):
        return self.balade(C, "Camargue",
                           self.entree("Luscinia megarhynchos", "Rossignol philomèle", "photo+son", group="Oiseau"),
                           self.entree("Sylvia melanocephala", "Fauvette mélanocéphale", "son", group="Oiseau"),
                           self.entree("Viola canina", "Violette des chiens", "photo"),
                           self.entree("Cuculus canorus", "Coucou gris", "son", conf="à confirmer", group="Oiseau"))


@pytest.fixture
def col(tmp_path):
    return Collection(tmp_path)


def test_premier_carnet(col):
    c, e, detail = col.fontainebleau()
    # tout serait « première fois » : on le dit une seule fois, sur la couverture, pas sur chaque planche
    assert not any("premiere" in x or "deja" in x for x in e.values())
    assert c["collection"] == {"chiffre": 2, "texte": "espèces ouvrent ta collection", "page": "ma-collection.html"}
    # une famille n'est pas une espèce ; une observation à confirmer attend
    assert detail == "premier carnet de ta collection : 2 espèces pour commencer (1 à confirmer, pas encore comptée)"
    assert (col.sortie / "ma-collection.html").exists()


def test_premieres_fois_et_retrouvailles(col):
    col.fontainebleau()
    c, e, detail = col.camargue()
    rossignol = e["Luscinia megarhynchos"]
    assert rossignol["premiere"] == "Première photo"  # déjà entendu à Fontainebleau, jamais photographié
    assert rossignol["deja"] == "Dans ta collection depuis le 18 mai 2023 (Forêt de Fontainebleau) · 2e rencontre"
    # l'ancien nom de BirdNET est ramené au nom actuel, et c'est une nouvelle espèce
    assert e["Sylvia melanocephala"]["premiere"] == "Première fois !" and "deja" not in e["Sylvia melanocephala"]
    # « à confirmer » la première fois, sûre cette fois : elle compte enfin
    assert e["Viola canina"]["premiere"] == "Première fois !"
    assert "premiere" not in e["Cuculus canorus"], "une observation à confirmer n'est pas une première fois"
    assert c["collection"]["chiffre"] == 3 and c["collection"]["texte"] == "premières fois"
    assert detail == ("2 espèces jamais rencontrées avant : Fauvette mélanocéphale, Violette des chiens ; "
                      "première photo pour Rossignol philomèle ; 1 retrouvaille : Rossignol philomèle "
                      "(1 à confirmer, pas encore comptée) ; ta collection compte maintenant 4 espèces en 2 balades")


def test_premier_chant(col):
    col.balade(F, "Forêt", col.entree("Oriolus oriolus", "Loriot d'Europe", "photo", group="Oiseau"))
    _, e, detail = col.balade(C, "Camargue", col.entree("Oriolus oriolus", "Loriot d'Europe", "son", group="Oiseau"))
    assert e["Oriolus oriolus"]["premiere"] == "Premier chant"
    assert detail.startswith("premier chant enregistré pour Loriot d'Europe ; 1 retrouvaille : Loriot d'Europe")


def test_balade_relancee_et_resume(col):
    col.fontainebleau()
    c, _, detail = col.camargue()
    c2, _, detail2 = col.camargue()  # même balade relancée : elle remplace la précédente
    assert detail2 == detail and c2["collection"] == c["collection"]
    r = collection.resume(col.dossier)
    assert r["totaux"] == {"especes": 4, "balades": 2, "vues": 3, "entendues": 2, "km": 12.0, "depuis": "18 mai 2023"}
    assert [b["lieu"] for b in r["balades"]] == ["Camargue", "Forêt de Fontainebleau"]  # la plus récente d'abord
    assert [b["nouvelles"] for b in r["balades"]] == [2, 2]
    assert r["a_confirmer"] == ["Coucou gris"]
    sp = {s["sci"]: s for s in r["especes"]}
    assert set(sp) == {"Luscinia megarhynchos", "Curruca melanocephala", "Viola canina", "Polygonatum odoratum"}
    rossignol = sp["Luscinia megarhynchos"]
    assert rossignol["n_balades"] == 2 and rossignol["vu"] and rossignol["entendu"] and rossignol["aquarelle"]
    assert rossignol["premiere"]["date"] == "18 mai 2023" and rossignol["derniere"]["lieu"] == "Camargue"
    assert sp["Polygonatum odoratum"]["certitude"] == "probable"
    assert [s["group"] for s in r["especes"]][:2] == ["Oiseau", "Oiseau"]  # les oiseaux d'abord
    json.dumps(r)  # prête pour une autre interface


def test_les_dates_comptent_pas_l_ordre_des_lancements(col):
    col.camargue()
    col.balade(dt.datetime(2020, 4, 1, 9, 0), "Marais", col.entree("Luscinia megarhynchos", "Rossignol philomèle", "son", group="Oiseau"))
    r = collection.resume(col.dossier)
    assert {s["sci"]: s for s in r["especes"]}["Luscinia megarhynchos"]["premiere"]["date"] == "1er avril 2020"
    assert r["totaux"]["depuis"] == "1er avril 2020"


def test_page(col):
    col.fontainebleau()
    col.camargue()
    html = (col.sortie / "ma-collection.html").read_text(encoding="utf-8")
    assert "Ma collection" in html and "Fauvette mélanocéphale" in html and 'href="carnet.html"' in html
    assert html.count("data:image/webp;base64,") == 4 and "Coucou gris" in html  # une seule page, vignettes comprises
    publie = collection.page(col.dossier, col.tmp / "publie" / "ma-collection.html", {"2023-05-18": "fontainebleau.html"})
    assert 'href="fontainebleau.html"' in pathlib.Path(publie).read_text(encoding="utf-8")
    vide = collection.page(col.tmp / "vide", col.tmp / "vide.html")
    assert "encore vide" in pathlib.Path(vide).read_text(encoding="utf-8")
