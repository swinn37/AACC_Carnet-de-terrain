"""Vérifie que l'agent pose ses questions, applique les réponses et s'en souvient, sans aucun modèle.

    python tools/test_questions.py
"""
import builtins
import copy
import datetime as dt
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carnet import checklist, questions  # noqa: E402
from carnet.ingest import Media  # noqa: E402

B = ROOT / "demo" / "balade-fontainebleau"
T = dt.datetime(2023, 5, 18, 16, 30)
cl = checklist.load()


def photo(name, sci, alts, conf="à confirmer", rank="espèce"):
    return {"sci": sci, "rank": rank, "confidence": conf, "score": 0.2, "alternatives": alts, "group": "Plantae",
            "class": "Magnoliopsida", "order": "Santalales", "regional_top": [], "media": Media("photo", B / "photos" / name, T)}


SEEN = [photo("IMG_20230518_163036.jpg", "Arceuthobium oxycedri", ["Viscum album"]),
        photo("IMG_20230518_135201.jpg", "Viola canina", ["Viola riviniana"]),
        photo("IMG_20230518_102414.jpg", "Polygonatum odoratum", [], conf="sûr")]
HEARD = [{"sci": "Lullula arborea", "en": "Woodlark", "best": 0.3, "confidence": "à confirmer", "time": T,
          "media": Media("son", B / "sons" / "REC_20230518_121405.mp3", T)}]


def run(answers, poser, seen=SEEN, heard=HEARD):
    seen, heard = copy.deepcopy(seen), copy.deepcopy(heard)
    it = iter(answers)
    builtins.input = lambda prompt="": next(it)  # une question de trop → StopIteration
    titre, detail = questions.relire(seen, heard, cl, cache, poser)
    return seen, heard, titre, detail


with tempfile.TemporaryDirectory() as cache:
    assert questions.resoudre("genevrier", cl) == ("Juniperus communis", "espèce")
    assert questions.resoudre("Melolontha", cl) == ("Melolontha", "genre")
    assert questions.resoudre("blablabla", cl) is None

    # sans questions et sans mémoire : rien ne change, les doutes restent
    seen, heard, titre, detail = run([], poser=False)
    assert [d["confidence"] for d in seen] == ["à confirmer", "à confirmer", "sûr"] and len(heard) == 1, detail
    assert "3 doute(s) gardé(s)" in detail and "sans questions" in detail, detail

    # questions : un nom inconnu puis « genévrier » corrige ; « 1 » confirme ; « n » écarte le chant
    seen, heard, titre, detail = run(["xyz", "genévrier", "1", "n"], poser=True)
    assert titre == "Je te pose mes questions", titre
    g, v, _ = seen
    assert (g["sci"], g["confidence"], g["group"]) == ("Juniperus communis", "sûr", "Plantae"), g
    assert "corrigé par toi" in g["toi"] and (v["sci"], v["confidence"]) == ("Viola canina", "sûr"), v
    assert heard == [], heard

    # même balade relancée : tout vient de la mémoire, aucune question (input lèverait StopIteration)
    seen, heard, titre, detail = run([], poser=True)
    assert [d["sci"] for d in seen[:2]] == ["Juniperus communis", "Viola canina"] and heard == [], seen
    assert titre == "Je me souviens de tes réponses" and "3 réponse(s) reprise(s)" in detail, detail

    # autre photo, même proposition douteuse : la correction est réappliquée, mais reste « probable »
    autre = [photo("IMG_20230518_145936.jpg", "Arceuthobium oxycedri", [])]
    seen, _, titre, detail = run([], poser=False, seen=autre, heard=[])
    d = seen[0]
    assert (d["sci"], d["confidence"], d["alternatives"]) == ("Juniperus communis", "probable", ["Arceuthobium oxycedri"]), d
    assert titre == "Je me souviens de tes réponses" and "m'as appris" in detail, detail
print("ok")
