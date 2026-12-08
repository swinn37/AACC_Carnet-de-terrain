"""L'agent de bout en bout sur une vraie mini-balade, hors connexion, avec de faux BioCLIP et BirdNET et sans
modèle d'écriture : ce que l'agent décide lui-même (fiches, numéros, doutes, carte, journal) jusqu'au carnet HTML."""
import json
import subprocess
import sys

import pytest
from bs4 import BeautifulSoup

from carnet import agent, birds, render, vision
from conftest import ROOT, copie_mini_balade

PHOTOS = {  # fichier -> ce que le faux BioCLIP « voit » : ce qu'il affirme, et l'espèce qu'il préfère
    "IMG_20230518_102414.jpg": ("Polygonatum odoratum", "espèce", "sûr", ["Polygonatum multiflorum"], "Polygonatum odoratum"),
    "IMG_20230518_111051.jpg": ("Fringilla coelebs", "espèce", "probable", ["Fringilla montifringilla"], "Fringilla coelebs"),
    # l'espèce n'atteint pas 70 % : le carnet n'affirme que le genre et garde l'ancolie commune comme piste
    "IMG_20230518_122126.jpg": ("Aquilegia", "genre", "sûr", ["Aquilegia vulgaris", "Aquilegia atrata", "Viola canina"],
                                "Aquilegia vulgaris"),
}
TAXO = {"Polygonatum odoratum": ("Plantae", "Liliopsida", "Asparagales"), "Fringilla coelebs": ("Animalia", "Aves", "Passeriformes"),
        "Aquilegia": ("Plantae", "Magnoliopsida", "Ranunculales")}


class FauxBioclip:
    renamed = {}
    device = "CPU"

    def identify(self, path, cl, lat, lon, date):
        sci, rank, conf, alts, piste = PHOTOS[path.name]
        k, c, o = TAXO[sci]
        return {"sci": sci, "rank": rank, "confidence": conf, "score": 0.5, "alternatives": alts, "group": k, "class": c,
                "order": o, "raw_top": [{"sci": piste}], "rejected_out_of_range": [], "regional_top": [], "piste": piste}


class FauxBirdnet:
    def listen(self, sounds, lat, lon, date, min_conf=0.25):
        s0, s1 = sounds
        det = lambda m, conf: {"media": m, "start": 1.0, "end": 4.0, "conf": conf}  # noqa: E731
        return [
            {"sci": "Fringilla coelebs", "en": "Common Chaffinch", "best": 0.92, "confidence": "sûr", "time": s0.time,
             "media": s0, "detections": [det(s0, 0.92)]},
            {"sci": "Lullula arborea", "en": "Woodlark", "best": 0.31, "confidence": "à confirmer", "time": s1.time,
             "media": s1, "detections": [det(s1, 0.31)]},
        ]


@pytest.fixture(scope="module")
def carnet(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("agent")
    balade, out = copie_mini_balade(tmp / "balade"), tmp / "sortie"
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(vision, "PhotoIdentifier", FauxBioclip)
        mp.setattr(birds, "BirdListener", FauxBirdnet)
        c = agent.run(str(balade), str(out), llm_spec="none", cache_dir=str(tmp / "cache"), online=False,
                      poser=False, peinture="opencv")
    return c, out


def test_carnet_de_la_mini_balade(carnet):
    c, out = carnet
    e = c["entries"]
    # une fiche par espèce, dans l'ordre de la balade ; le pinson vu PUIS entendu n'a qu'une planche
    assert [x["sci"] for x in e] == ["Polygonatum odoratum", "Fringilla coelebs", "Lullula arborea", "Aquilegia"]
    assert [x["n"] for x in e] == [1, 2, 3, 4]
    assert [x["kind"] for x in e] == ["photo", "photo+son", "son", "photo"]
    assert [x["time"] for x in e] == ["10 h 24", "11 h 10", "12 h 14", "12 h 21"]
    assert e[1]["fr"] == "Pinson des arbres" and "BirdNET, confiance 92 %" in e[1]["how"]
    assert e[0]["group"] == "Plante" and e[1]["group"] == "Oiseau"
    assert (c["n_photo"], c["n_son"]) == (3, 2)
    # sans modèle d'écriture, la note dit seulement ce qui s'est passé : rien d'inventé
    assert e[0]["note"] == "Vue et photographiée à 10 h 24."
    assert e[2]["note"] == "Entendue, son chant a été enregistré à 12 h 14."
    # les doutes sont écrits par l'agent, avec les noms français des autres possibilités
    assert "doute" not in e[0]
    assert e[1]["doute"] == "Probable : ce pourrait aussi être pinson du Nord."
    assert e[2]["doute"] == "À confirmer : BirdNET n'en est sûr qu'à 31 %."
    # arrêté au genre : le nom français du genre, et la piste écrite sur la planche
    assert (e[3]["fr"], e[3]["rank"], e[3]["piste"]) == ("Ancolie", "genre", "Aquilegia vulgaris")
    assert e[3]["doute"].startswith("Je m'arrête au genre : l'espèce n'est pas sûre. Sans doute ancolie commune (Aquilegia vulgaris), "
                                    "peut-être ")
    assert c["mot"].startswith("Restent à confirmer : Pinson des arbres, Alouette lulu et Ancolie. La prochaine fois")
    # planches, chants et sonogrammes fabriqués
    assert all("image" in x for x in e if "photo" in x["kind"])
    assert all(x["audio"].endswith(".mp3") and x["sonogram"].endswith(".png") for x in e if "bird" in x)
    assert c["titre"] == "Balade du jeudi 18 mai 2023" and c["date"] == "jeudi 18 mai 2023"
    assert c["km"] > 0 and c["carte"]["svg"].startswith("<svg")


def test_journal_de_l_agent(carnet):
    c, _ = carnet
    titres = [s["title"] for s in c["journal"]]
    for etape in ("Je lis ta balade", "J'écoute les enregistrements", "Je regarde les photos", "Je n'affirme que ce que je mesure",
                  "Je garde mes doutes pour le carnet",
                  "Je dessine la carte", "Je peins les planches", "Je consulte l'encyclopédie", "J'écris le carnet", "Je me relis",
                  "Je range la balade dans ta collection", "Je choisis les moments forts", "J'écris le bilan de la balade"):
        assert etape in titres
    assert "Je relis les photos douteuses avec mes propres yeux" not in titres  # pas de modèle de vision demandé
    lu = c["journal"][0]["detail"]
    assert lu.startswith("3 photos, 2 enregistrements, de 10 h 24 à")
    # les espèces à protéger, d'après les textes officiels embarqués (carnet/statuts.py) : l'alouette lulu, en danger
    # en Île-de-France mais seulement « à confirmer » ; le pinson, protégé comme presque tous les oiseaux
    proteger = next(s for s in c["journal"] if s["title"] == "Je vérifie les espèces protégées")
    assert proteger["detail"] == ("1 à protéger : Alouette lulu (menacée dans la région, à confirmer) ; 1 autre protégée par "
                                  "la loi, comme presque toutes celles de leur groupe ; je floute la position de 1 espèce "
                                  "dans ce qui se partage")
    assert proteger["tool"] == "statuts officiels hors ligne (INPN, base Statuts v18)"
    assert (c["proteger"]["alertes"], c["proteger"]["info"], c["proteger"]["departement"]) == ([3], [2], "77")
    assert c["entries"][2]["statut"]["si"] and c["entries"][2]["statut"]["sensible"]


def test_decisions_de_l_agent(carnet):
    c, out = carnet
    # sans modèle : pas d'enquête, la règle tranche ; rien demandé ; une planche arrêtée au genre
    D = c["decisions"]
    assert (D["doutes"], D["enquete"], D["hors_france"], D["phrases_retirees"], D["textes"]) == (2, "règle", 0, 0, 0)
    assert (D["questions"]["poser"], D["questions"]["posees"], D["questions"]["gardees"]) == (False, [], 3)
    from carnet import decisions
    tb = decisions.tableau(c)
    assert tb["dossiers"] == [] and [t["chiffre"] for t in tb["tuiles"]] == [2, 1, 3, 0]
    page = out / "decisions.html"
    render.render(c, str(page))
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    assert len(soup.select("#decisions .tuile")) == 4 and soup.select(".stat.agent, .dossier") == []


def test_le_bilan_de_la_balade(carnet):
    c, _ = carnet
    # sans modèle, la règle fixe choisit parmi les rencontres affirmées : le sceau-de-Salomon (sûr) et le pinson (probable,
    # vu puis entendu) ; l'alouette est à confirmer, l'ancolie arrêtée au genre
    b = c["bilan"]
    assert b["par"] == "règle" and [(m["nom"], m["raison"]) for m in b["moments"]] == [
        ("Sceau-de-Salomon odorant", "rencontre"), ("Pinson des arbres", "vue_et_entendue")]
    assert b["texte"].startswith("Le bilan de ta balade : 4 espèces en ") and "Mes deux moments forts." in b["texte"]
    assert b["fin"] == "Ta collection compte maintenant 2 espèces. À la prochaine balade !"


def test_carnet_json_et_page(carnet):
    c, out = carnet
    rows = json.loads((out / "carnet.json").read_text(encoding="utf-8"))
    assert [r["n"] for r in rows] == [1, 2, 3, 4]
    assert rows[1]["files"] == ["IMG_20230518_111051.jpg", "REC_20230518_103112.mp3"]
    assert rows[2]["confidence"] == "à confirmer" and rows[2]["doute"]
    assert (rows[3]["sci"], rows[3]["rank"], rows[3]["piste"]) == ("Aquilegia", "genre", "Aquilegia vulgaris")
    assert [(r["statut"], r["sensible"]) for r in rows] == [("", False), ("info", False), ("alerte", True), ("", False)]
    page = out / "carnet.html"
    render.render(c, str(page))
    html = page.read_text(encoding="utf-8")
    assert len(BeautifulSoup(html, "html.parser").select("article.plate")) == 4 and "Pinson des arbres" in html
    # première balade de la collection (rangée dans le cache de l'essai) : la couverture le dit et mène à la page
    assert c["collection"]["texte"] == "espèces ouvrent ta collection" and (out / "ma-collection.html").exists()
    assert 'href="ma-collection.html"' in html


def test_balade_vide(tmp_path):
    with pytest.raises(SystemExit, match="Aucune photo"):
        agent.run(str(tmp_path), str(tmp_path / "sortie"), online=False, cache_dir=str(tmp_path / "cache"))


def test_aide_de_la_ligne_de_commande():
    r = subprocess.run([sys.executable, "-m", "carnet", "--help"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0
    for opt in ("--sortie", "--llm", "--pdf", "--sans-questions", "--hors-ligne", "--collection"):
        assert opt in r.stdout


def test_sans_ollama_le_dit_tout_de_suite(tmp_path):
    """Ollama pas lancé : un message clair en quelques secondes, pas une erreur Python après trois minutes de travail."""
    env = dict(__import__("os").environ, OLLAMA_HOST="http://127.0.0.1:9")  # personne n'écoute sur ce port
    r = subprocess.run([sys.executable, "-m", "carnet", str(ROOT / "demo" / "balade-fontainebleau"), "--sortie", str(tmp_path / "sortie")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60, env=env)
    assert r.returncode != 0 and "Traceback" not in r.stderr
    assert "Ollama ne répond pas" in r.stderr and "ollama pull ministral-3:8b" in r.stderr and "--llm none" in r.stderr
    assert not (tmp_path / "sortie").exists()
