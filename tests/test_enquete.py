"""L'enquête de l'agent avec un faux Ministral qui appelle des outils écrits d'avance : ce que le modèle peut
décider (ses outils, le rang où s'arrêter), ce que les garde-fous lui refusent, et le repli sur la règle fixe."""
import datetime as dt
import urllib.error

import pytest

from carnet import enquete, vision
from carnet.ingest import Media
from conftest import FONTAINEBLEAU

T = dt.datetime(2023, 5, 18, 13, 52)


class FauxMinistral:
    """Rejoue des tours écrits d'avance : une liste d'appels d'outils, ou une exception (Ollama arrêté...)."""
    name, tokens = "faux-ministral", 0

    def __init__(self, *tours):
        self.tours, self.recus = list(tours), []

    def outils(self, messages, tools):
        self.recus.append(messages[-1])
        if not self.tours:
            return {"role": "assistant", "content": "Je pense que c'est une violette."}  # répond sans outil
        t = self.tours.pop(0)
        if isinstance(t, Exception):
            raise t
        return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": n, "arguments": a}} for n, a in t]}


class Journal:
    def __init__(self):
        self.steps = []

    def log(self, title, detail, tool="", **extra):
        self.steps.append({"title": title, "detail": detail, "tool": tool, **extra})


class FauxBioclip:
    def _probs(self, path):
        return None

    def _regional(self, probs, cl, lat, lon, date):
        return []


class FauxBirdnet:
    def detections(self, m, lat, lon, date, floor=0.15, **reglages):
        return []  # la réécoute n'entend plus rien


def violette():
    d = {"piste": "Viola canina", "score": 0.1, "alternatives": ["Viola riviniana"], "group": "Plantae",
         "chaine": [["espèce", "Viola canina", 0.49], ["genre", "Viola", 0.95], ["famille", "Violaceae", 0.97],
                    ["ordre", "Malpighiales", 0.97], ["classe", "Magnoliopsida", 0.99], ["règne", "Plantae", 1.0]],
         "regional_top": [{"sci": "Viola canina", "post": 0.49}, {"sci": "Viola riviniana", "post": 0.4}],
         "media": Media("photo", FONTAINEBLEAU / "photos" / "IMG_20230518_135201.jpg", T), "place": (48.4, 2.7, T.date())}
    vision.trancher(d)
    return d


def alouette():
    return {"sci": "Lullula arborea", "best": 0.31, "confidence": "à confirmer", "time": T, "detections": [{}],
            "media": Media("son", FONTAINEBLEAU / "sons" / "REC_20230518_121405.mp3", T)}


def enquete_sur(llm, cl, poser=False):
    J = Journal()
    return enquete.Enquete(llm, cl, FauxBioclip(), FauxBirdnet(), None, J, poser), J


def test_le_modele_choisit_ses_outils_mais_ne_peut_pas_affirmer_plus_que_les_mesures(cl):
    llm = FauxMinistral([("lieu_et_saison", {"nom": "Viola canina"})],
                        [("conclure", {"rang": "espèce", "raison": "c'est la violette des chiens"})],
                        [("conclure", {"rang": "genre", "raison": "deux violettes restent proches"})])
    E, J = enquete_sur(llm, cl)
    d = violette()
    assert (d["rank"], d["sci"]) == ("genre", "Viola")  # la règle : l'espèce n'atteint pas 70 %
    E.photo(d)
    assert "observations en France" in llm.recus[1]["content"]  # le fait vient de la liste, pas du modèle
    assert llm.recus[2]["content"].startswith("Refusé : les mesures ne permettent pas d'affirmer l'espèce ; au mieux genre Viola")
    assert (d["rank"], d["sci"], d["piste"], d["enquete"]) == ("genre", "Viola", "Viola canina", "conclue")
    assert d["demander"] is False  # il n'a pas jugé utile de te demander
    assert [s["tool"] for s in J.steps] == ["lieu_et_saison", "conclure", "conclure"]
    assert all(s["niveau"] == 2 and s["title"].startswith("Violette des chiens ? (13 h 52) · ") for s in J.steps)
    assert J.steps[-1]["detail"].endswith("Pourquoi : « deux violettes restent proches »")  # la raison du modèle, au journal
    # de quoi refaire le dossier de l'enquête dans le carnet et dans l'appli (carnet/decisions.py)
    obs = J.steps[0]["obs"]
    assert (obs["fichier"], obs["genre"], obs["heure"], obs["nom"], obs["sci"]) == \
        ("IMG_20230518_135201.jpg", "photo", "13 h 52", "Violette des chiens", "Viola canina")
    assert obs["depart"] == "BioCLIP : 49 % seulement pour l'espèce ; les mesures permettent au mieux le genre Viola (95 %)"
    assert all(s["obs"] is obs for s in J.steps)
    assert J.steps[0]["bref"].startswith("Violette des chiens : ") and not J.steps[0]["refuse"]
    assert J.steps[1]["refuse"] and J.steps[1]["bref"] == "veut affirmer l'espèce : refusé, les mesures ne vont pas jusque-là"
    assert "verdict" not in J.steps[1]  # un refus ne conclut rien
    fin = J.steps[2]
    assert (fin["verdict"], fin["issue"], fin["taxon"], fin["rang"], fin["raison"]) == \
        ("arret", "arrêt au genre", "Viola", "genre", "deux violettes restent proches")


def test_remonter_plus_haut_que_les_mesures_demande_une_raison_donnee_par_un_outil(cl, monkeypatch):
    llm = FauxMinistral([("conclure", {"rang": "famille", "raison": "prudence"})],
                        [("lieu_et_saison", {"nom": "Violette des chiens"})],  # un nom français est compris
                        [("conclure", {"rang": "famille", "raison": "rare ici"})])
    E, J = enquete_sur(llm, cl)
    monkeypatch.setattr(enquete, "RARE", 10 ** 9)  # la violette devient « rarement vue près d'ici »
    d = violette()
    E.photo(d)
    assert J.steps[0]["detail"].startswith("Refusé : aucun outil n'a donné de raison de remonter plus haut que genre Viola")
    assert "Donc : rarement vue près d'ici" in J.steps[1]["detail"]
    assert (d["rank"], d["sci"]) == ("famille", "Violaceae")
    assert J.steps[0]["bref"] == "veut remonter à la famille : refusé, aucun outil ne le justifie" and J.steps[0]["refuse"]
    assert J.steps[1]["bref"] == "Violette des chiens : rarement vue près d'ici"
    assert (J.steps[2]["verdict"], J.steps[2]["issue"], J.steps[2]["taxon"]) == ("remonte", "remonté à la famille", "Violaceae")
    assert J.steps[2]["raison"] == "rare ici"


def test_un_nom_que_les_outils_n_ont_pas_cite_est_refuse(cl):
    llm = FauxMinistral([("comparer", {"autre": "Quercus robur"}), ("outil_imaginaire", {})],
                        [("conclure", {"rang": "genre", "raison": "ok"})])
    E, J = enquete_sur(llm, cl)
    d = violette()
    E.photo(d)
    assert "n'a été cité par aucun outil" in J.steps[0]["detail"]
    assert J.steps[1]["detail"].startswith("Outil inconnu")
    assert J.steps[0]["refuse"] and J.steps[0]["bref"] == "« Quercus robur », jamais cité : refusé"
    assert J.steps[1]["refuse"] and J.steps[1]["bref"] == "outil inconnu : refusé"
    assert (d["rank"], d["sci"]) == ("genre", "Viola")


def test_budget_epuise_la_regle_decide(cl):
    llm = FauxMinistral(*[[("lieu_et_saison", {"nom": "Viola canina"})]] * 10)
    E, J = enquete_sur(llm, cl)
    d = violette()
    E.photo(d)
    assert sum(s["tool"] == "lieu_et_saison" for s in J.steps) == enquete.PAR_OBSERVATION
    assert J.steps[-1]["title"].endswith("je m'en tiens à ma règle") and d["enquete"] == "règle"
    assert (J.steps[-1]["verdict"], J.steps[-1]["issue"], J.steps[-1]["taxon"]) == ("regle", "règle fixe", "au genre : Viola")
    assert (d["rank"], d["sci"]) == ("genre", "Viola")


def test_un_modele_muet_ne_bloque_pas(cl):
    E, J = enquete_sur(FauxMinistral(), cl)  # répond sans jamais appeler d'outil
    d = violette()
    E.photo(d)
    assert d["enquete"] == "règle" and (d["rank"], d["sci"]) == ("genre", "Viola")


def test_question_seulement_si_le_modele_la_juge_utile(cl):
    E, J = enquete_sur(FauxMinistral([("demander_au_promeneur", {}), ("conclure", {"rang": "genre", "raison": "ok"})]), cl, poser=True)
    d = violette()
    E.photo(d)
    assert d["demander"] is True and "je te poserai la question" in J.steps[0]["detail"]
    assert J.steps[0]["question"] is True and J.steps[0]["bref"] == "une question gardée pour toi"
    llm = FauxMinistral([("conclure", {"rang": "genre", "raison": "ok"})])
    E, J = enquete_sur(llm, cl)  # personne pour répondre : l'outil n'est même pas proposé
    E.photo(d := violette())
    assert d["demander"] is False


def test_un_chant_ne_s_ecarte_qu_apres_reecoute(cl):
    llm = FauxMinistral([("conclure", {"decision": "écarter", "raison": "rare"})],
                        [("reecouter", {"reglage": "plus sensible"})],
                        [("conclure", {"decision": "écarter", "raison": "plus entendu"})])
    E, J = enquete_sur(llm, cl)
    h = alouette()
    assert E.son(h, 48.4, 2.7, T) is False
    assert J.steps[0]["detail"].startswith("Refusé : on n'écarte un chant qu'après l'avoir réécouté")
    assert "n'entend plus" in J.steps[1]["detail"] and h["reecoute"] == 0
    assert J.steps[0]["refuse"] and J.steps[1]["bref"] == "plus sensible : ne l'entend plus"
    assert (J.steps[0]["obs"]["genre"], J.steps[0]["obs"]["depart"]) == ("son", "BirdNET : 31 % au mieux, « à confirmer »")
    assert (J.steps[2]["verdict"], J.steps[2]["issue"]) == ("ecarte", "chant écarté")


def test_repli_si_le_modele_ne_sait_pas_appeler_d_outils(cl):
    d, J = violette(), Journal()
    llm = FauxMinistral(urllib.error.HTTPError("http://ollama", 400, "does not support tools", {}, None))
    with pytest.raises(enquete.Repli):
        enquete.enqueter([dict(d, confidence="probable")], [], cl, FauxBioclip(), FauxBirdnet(), llm, J, False, None, (48.4, 2.7, T))
    # en cours de route : ce qui est fait reste, le reste suit la règle, et le journal le dit
    llm = FauxMinistral([("conclure", {"rang": "genre", "raison": "ok"})], urllib.error.URLError("Ollama arrêté"))
    seen = [dict(violette(), confidence="probable"), dict(violette(), confidence="probable",
                                                          media=Media("photo", FONTAINEBLEAU / "photos" / "IMG_20230518_145936.jpg", T))]
    titre, detail = enquete.enqueter(seen, [], cl, FauxBioclip(), FauxBirdnet(), llm, J, False, None, (48.4, 2.7, T))
    assert titre == "Je tranche" and "ne répond plus" in detail and "ma règle fixe pour le reste" in detail
    assert [s["doutes"] for s in J.steps if s["title"] == "J'enquête sur mes doutes"] == [1, 2]  # l'appli ouvre son tableau de bord


def test_un_appel_d_outil_illisible_ne_fait_pas_tout_tomber(cl):
    illisible = urllib.error.HTTPError("http://ollama", 500, "error parsing tool call", {}, None)
    llm = FauxMinistral(illisible, [("conclure", {"rang": "genre", "raison": "ok"})])
    E, J = enquete_sur(llm, cl)
    d = violette()
    E.photo(d)  # Ollama n'a pas su lire la réponse du modèle : on le lui dit, et l'enquête continue
    assert llm.recus[1]["content"].startswith("Ton dernier appel d'outil était illisible")
    assert d["enquete"] == "conclue"
