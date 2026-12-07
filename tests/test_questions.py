"""Quand l'agent doute, il demande ; il applique la réponse et s'en souvient aux balades suivantes."""
import copy
import datetime as dt
import json

import pytest

from carnet import questions
from carnet.ingest import Media
from conftest import FONTAINEBLEAU

T = dt.datetime(2023, 5, 18, 16, 30)


def photo(name, sci, alts, conf="à confirmer", rank="espèce"):
    return {"sci": sci, "rank": rank, "confidence": conf, "score": 0.2, "alternatives": alts, "group": "Plantae",
            "class": "Magnoliopsida", "order": "Santalales", "regional_top": [],
            "media": Media("photo", FONTAINEBLEAU / "photos" / name, T)}


SEEN = [photo("IMG_20230518_163036.jpg", "Arceuthobium oxycedri", ["Viscum album"]),
        photo("IMG_20230518_135201.jpg", "Viola canina", ["Viola riviniana"]),
        photo("IMG_20230518_102414.jpg", "Polygonatum odoratum", [], conf="sûr")]
HEARD = [{"sci": "Lullula arborea", "en": "Woodlark", "best": 0.3, "confidence": "à confirmer", "time": T,
          "media": Media("son", FONTAINEBLEAU / "sons" / "REC_20230518_121405.mp3", T)}]


@pytest.fixture
def relire(cl, tmp_path, monkeypatch):
    """Relit une balade en répondant `answers` aux questions ; une question de trop fait échouer le test."""
    def run(answers, poser, seen=SEEN, heard=HEARD, bilan=None):
        seen, heard = copy.deepcopy(seen), copy.deepcopy(heard)
        it = iter(answers)
        monkeypatch.setattr("builtins.input", lambda prompt="": next(it))
        titre, detail = questions.relire(seen, heard, cl, tmp_path, poser, bilan)
        assert next(it, None) is None, "des réponses n'ont pas servi"
        return seen, heard, titre, detail
    return run


def test_nom_tape_par_la_personne(cl):
    assert questions.resoudre("genevrier", cl) == ("Juniperus communis", "espèce")  # sans accent, début du nom
    assert questions.resoudre("Huppe fasciée", cl) == ("Upupa epops", "espèce")
    assert questions.resoudre("upupa epops", cl) == ("Upupa epops", "espèce")
    assert questions.resoudre("Melolontha", cl) == ("Melolontha", "genre")
    assert questions.resoudre("blablabla", cl) is None
    assert questions.resoudre("   ", cl) is None


def test_sans_questions_les_doutes_restent(relire):
    seen, heard, titre, detail = relire([], poser=False)
    assert [d["confidence"] for d in seen] == ["à confirmer", "à confirmer", "sûr"] and len(heard) == 1
    assert titre == "Je garde mes doutes pour le carnet"
    assert "3 doute(s) gardé(s)" in detail and "sans questions" in detail


def test_questions_puis_memoire(relire, tmp_path):
    # un nom inconnu puis « genévrier » corrige ; « 1 » confirme ; « n » écarte le chant
    bilan = {}
    seen, heard, titre, detail = relire(["xyz", "genévrier", "1", "n"], poser=True, bilan=bilan)
    assert titre == "Je te pose mes questions"
    # pour le tableau de bord du carnet : chaque question, ce que l'agent proposait, ta réponse
    assert [(q["heure"], q["genre"], q["propose"], q["reponse"], q["issue"]) for q in bilan["posees"]] == [
        ("16 h 30", "photo", "Arceuthobe", "Genévrier commun", "corrigé"),
        ("16 h 30", "photo", "Violette des chiens", "Violette des chiens", "confirmé"),
        ("16 h 30", "son", "Alouette lulu", "non", "écarté")]
    assert (bilan["poser"], bilan["confirmees"], bilan["corrigees"], bilan["ecartees"], bilan["gardees"]) == (True, 1, 1, 1, 0)
    g, v, sur = seen
    assert (g["sci"], g["confidence"], g["group"]) == ("Juniperus communis", "sûr", "Plantae")
    assert "corrigé par toi" in g["toi"] and "Arceuthobium oxycedri" in g["toi"]
    assert (v["sci"], v["confidence"]) == ("Viola canina", "sûr") and "confirmé par toi" in v["toi"]
    assert sur["confidence"] == "sûr" and "toi" not in sur  # rien demandé quand l'agent est sûr
    assert heard == []
    mem = json.loads((tmp_path / "memoire.json").read_text(encoding="utf-8"))
    assert mem["corrections"]["Arceuthobium oxycedri"]["sci"] == "Juniperus communis"

    # même balade relancée : tout vient de la mémoire, aucune question
    bilan = {}
    seen, heard, titre, detail = relire([], poser=True, bilan=bilan)
    assert [d["sci"] for d in seen[:2]] == ["Juniperus communis", "Viola canina"] and heard == []
    assert bilan["posees"] == [] and bilan["souvenues"] == 3
    assert titre == "Je me souviens de tes réponses" and "3 réponse(s) reprise(s)" in detail

    # autre photo, même proposition douteuse : la correction est réappliquée, mais reste « probable »
    autre = [photo("IMG_20230518_145936.jpg", "Arceuthobium oxycedri", [])]
    seen, _, titre, detail = relire([], poser=False, seen=autre, heard=[])
    d = seen[0]
    assert (d["sci"], d["confidence"], d["alternatives"]) == ("Juniperus communis", "probable", ["Arceuthobium oxycedri"])
    assert titre == "Je me souviens de tes réponses" and "m'as appris" in detail


def test_entree_vide_veut_dire_je_ne_sais_pas(relire, tmp_path):
    seen, heard, titre, detail = relire(["", "", ""], poser=True)
    assert [d["confidence"] for d in seen] == ["à confirmer", "à confirmer", "sûr"] and len(heard) == 1
    assert "3 doute(s) gardé(s)" in detail
    assert not (tmp_path / "memoire.json").exists()  # rien appris, rien écrit


def test_chant_confirme(relire):
    seen, heard, _, detail = relire(["", "", "o"], poser=True)
    assert heard[0]["confidence"] == "sûr" and "confirmé par toi" in heard[0]["toi"]
    assert "1 identification(s) confirmée(s)" in detail


def test_rien_a_demander(relire):
    sur = [photo("IMG_20230518_102414.jpg", "Polygonatum odoratum", [], conf="sûr")]
    _, _, titre, detail = relire([], poser=True, seen=sur, heard=[])
    assert detail == "aucun doute : rien à te demander"
