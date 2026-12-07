"""Le tableau de bord de l'agent : ses décisions, refaites à partir du journal de l'enquête (faux Ministral), puis
mises en page dans le carnet, à l'écran et à imprimer, reliées à leurs planches."""
import pytest
from bs4 import BeautifulSoup

from carnet import decisions, render
from carnet.ingest import Media
from conftest import FONTAINEBLEAU
from test_enquete import T, FauxMinistral, alouette, enquete_sur, violette
from test_rendu import carnet  # noqa: F401  (le carnet figé de test_rendu.py)

VIOLETTE = FONTAINEBLEAU / "photos" / "IMG_20230518_135201.jpg"


@pytest.fixture
def journal(cl):
    """Une photo arrêtée au genre après un refus, un chant écarté après réécoute : le journal de l'enquête."""
    llm = FauxMinistral([("lieu_et_saison", {"nom": "Viola canina"})],
                        [("conclure", {"rang": "espèce", "raison": "c'est la violette des chiens"})],
                        [("conclure", {"rang": "genre", "raison": "deux violettes proches à 12 %"})],  # 12 % : inventé
                        [("reecouter", {"reglage": "plus sensible"})],
                        [("conclure", {"decision": "écarter", "raison": "la réécoute ne l'entend plus"})])
    E, J = enquete_sur(llm, cl)
    E.photo(violette())
    E.son(alouette(), 48.4, 2.7, T)
    return [{"title": "J'enquête sur mes doutes", "detail": "1 photo(s) et 1 chant(s) pas sûrs", "tool": "ministral-3:8b",
             "seconds": 0.0, "doutes": 2}] + [dict(s, seconds=0.4) for s in J.steps]


def chiffres(**plus):
    return {"doutes": 2, "enquete": "modèle", "hors_france": 3, "phrases_retirees": 1, "textes": 4, "voix_relues": 2,
            "questions": {"poser": False, "posees": [], "gardees": 1}, **plus}


def test_un_dossier_par_enquete_relie_a_sa_planche(journal):
    entries = [{"n": 4, "rank": "genre", "media": [Media("photo", VIOLETTE, T)]}]
    v, a = decisions.dossiers(journal, entries)
    assert (v["i"], v["nom"], v["genre"], v["heure"], v["n"]) == (1, "Violette des chiens", "photo", "13 h 52", 4)
    assert (v["verdict"], v["issue"], v["taxon"]) == ("arret", "arrêt au genre", "Viola")
    # la conclusion acceptée devient le tampon du dossier ; le refus reste, barré
    assert [(p["nom"], p["refuse"]) for p in v["etapes"]] == [("lieu et saison", False), ("conclure", True)]
    assert v["verifications"] == 1
    assert v["raison"] == ""  # sa raison citait un chiffre absent des outils : pas gardée
    assert v["depart"].startswith("BioCLIP : 49 % seulement pour l'espèce")
    assert (a["i"], a["nom"], a["genre"], a["n"], a["verdict"]) == (2, "Alouette lulu", "son", None, "ecarte")  # écartée : pas de planche
    assert a["raison"] == "la réécoute ne l'entend plus" and a["etapes"][0]["bref"] == "plus sensible : ne l'entend plus"


def test_quatre_comportements_en_chiffres(journal):
    entries = [{"n": 1, "rank": "espèce", "ratees": 0}, {"n": 4, "rank": "genre", "ratees": 1, "media": [Media("photo", VIOLETTE, T)]}]
    tb = decisions.tableau({"entries": entries, "journal": journal, "modeles": {"texte": "ministral-3:8b"}, "decisions": chiffres()})
    t = {x["titre"]: x for x in tb["tuiles"]}
    assert list(t) == ["J'enquête sur mes doutes", "Je n'affirme que ce que je mesure", "Je garde mes doutes", "Je me relis"]
    enq = t["J'enquête sur mes doutes"]
    assert (enq["chiffre"], enq["unite"]) == (2, "doutes examinés")
    assert enq["lignes"] == ["Ministral 3 8B a choisi seul 2 vérifications, une à la fois, avant de conclure"]
    mesure = t["Je n'affirme que ce que je mesure"]
    assert (mesure["chiffre"], mesure["unite"]) == (1, "planche arrêtée avant l'espèce")
    assert mesure["lignes"] == ["une espèce n'est nommée que si elle atteint 70 %",
                                "1 demande de Ministral 3 8B refusée par mes garde-fous",
                                "3 propositions écartées : absentes de France"]
    assert t["Je garde mes doutes"]["chiffre"] == 1 and "je n'ai rien demandé" in t["Je garde mes doutes"]["lignes"][0]
    relu = t["Je me relis"]
    assert (relu["chiffre"], relu["unite"]) == (4, "corrections")  # 1 aquarelle refaite, 1 phrase retirée, 2 phrases de la voix
    assert relu["lignes"] == ["2 aquarelles relues par BioCLIP : 1 refaite", "4 textes vérifiés contre les faits : 1 phrase retirée",
                              "ma voix réécoutée par Whisper : 2 phrases relues"]
    assert tb["outils"] == [("lieu et saison", 1), ("réécouter le chant", 1)] and tb["max"] == 1
    assert [d["i"] for d in tb["par_planche"][4]] == [1]


def test_tes_reponses(journal):
    posees = [{"fichier": VIOLETTE.name, "heure": "13 h 52", "genre": "photo", "propose": "Violette des chiens",
               "reponse": "Violette des chiens", "issue": "confirmé"},
              {"fichier": "IMG_autre.jpg", "heure": "14 h 00", "genre": "photo", "propose": "Gui", "reponse": "", "issue": "je ne sais pas"}]
    c = {"entries": [], "journal": journal, "modeles": {"texte": "ministral-3:8b"},
         "decisions": chiffres(questions={"poser": True, "posees": posees, "souvenues": 2})}
    tb = decisions.tableau(c)
    q = tb["tuiles"][2]
    assert (q["titre"], q["chiffre"], q["unite"]) == ("Je te demande", 2, "questions")
    assert "tes réponses : 1 confirmation, 1 « je ne sais pas »" in q["lignes"]
    assert "2 réponses reprises de ma mémoire, sans te reposer la question" in q["lignes"]
    assert tb["dossiers"][0]["reponse"] is posees[0]  # sur le dossier de sa photo
    assert tb["questions"] == [posees[1]]  # l'autre, posée sans enquête, dans la liste à part


def test_sans_modele_d_enquete_et_vieux_carnets():
    c = {"entries": [{"n": 1, "rank": "genre"}], "journal": [], "decisions": {"doutes": 3, "enquete": "règle"}}
    tb = decisions.tableau(c)
    assert tb["dossiers"] == [] and tb["outils"] == []
    assert (tb["tuiles"][0]["chiffre"], tb["tuiles"][0]["lignes"]) == (3, ["Sans modèle d'enquête, ma règle fixe les a tranchés"])
    c["decisions"]["enquete"] = "repli"
    assert decisions.tableau(c)["tuiles"][0]["lignes"] == ["Le modèle ne sait pas appeler d'outils : ma règle fixe les a tranchés"]
    assert decisions.tableau({"entries": [], "journal": []}) is None  # un carnet d'avant le tableau de bord
    assert decisions.nom_modele("ministral-3:14b") == "Ministral 3 14B" and decisions.nom_modele("qwen3:8b") == "qwen3:8b"


def _page(path):
    return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")


@pytest.fixture
def avec_decisions(carnet, journal):  # noqa: F811
    carnet["entries"][3]["media"] = [Media("photo", VIOLETTE, T)]  # la planche n° 4 (Viola) est la photo de l'enquête
    return dict(carnet, journal=carnet["journal"] + journal, decisions=chiffres())


def test_dans_le_carnet(avec_decisions, tmp_path):
    out = tmp_path / "carnet.html"
    render.render(avec_decisions, str(out))
    page = _page(out)
    tampon = page.select_one("a.stat.agent")  # la couverture mène aux décisions
    assert tampon["href"] == "#decisions" and tampon.get_text(" ", strip=True) == "2 doutes examinés"
    section = page.select_one("section#decisions")
    assert section.find_next_sibling("section")["class"] == ["journal"]  # juste avant le journal
    assert [t.select_one(".quoi").get_text() for t in section.select(".tuile")][0] == "J'enquête sur mes doutes"
    assert [li.select_one(".o").get_text() for li in section.select(".barres li")] == ["lieu et saison", "réécouter le chant"]
    v, a = section.select("article.dossier")
    assert v["id"] == "enquete-1" and "arret" in v["class"] and v.select_one(".qui").get_text() == "Violette des chiens ?"
    assert v.select_one('a[href="#planche-4"]') is not None and a.select_one(".haut").get_text().endswith("pas dans le carnet")
    assert v.select_one(".tampon").get_text() == "arrêt au genre" and v.select_one(".taxon").get_text() == "Viola"
    refus = v.select_one("li.refuse")
    assert refus["title"].startswith("Refusé : les mesures ne permettent pas") and "refusé" in refus.select_one(".r").get_text()
    assert a.select_one(".raison").get_text() == "Pourquoi : « la réécoute ne l'entend plus »"
    # la planche mène à son enquête
    lien = page.select_one("#planche-4 a.vers-enquete")
    assert lien["href"] == "#enquete-1" and lien.get_text() == "Enquête de l'agent : 1 vérification, arrêt au genre ↓"
    assert page.select("#planche-1 .vers-enquete") == []
    # le journal garde le détail, outil par outil, et renvoie aux dossiers
    assert len(page.select(".journal li.sous")) == 5
    assert page.select_one('.journal a[href="#decisions"]') is not None


def test_dans_le_carnet_a_imprimer(avec_decisions, tmp_path):
    out = tmp_path / "imprimer.html"
    render.render(avec_decisions, str(out), pdf=True)
    page = _page(out)
    assert page.select("a.stat.agent, a.vers-enquete, article.dossier a") == []  # rien à cliquer sur le papier
    assert page.select_one("span.stat.agent") is not None
    assert page.select_one("#planche-4 span.vers-enquete").get_text() == "Enquête de l'agent : 1 vérification, arrêt au genre"
    assert "planche n° 4" in page.select_one("article.dossier .haut").get_text()
    assert ".journal li.sous{display:none}" in out.read_text(encoding="utf-8")  # sur papier, les dossiers remplacent le détail
