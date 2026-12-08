"""Le bilan de la balade, lu à voix haute à la fin : les moments forts que l'agent choisit (le faux Ministral appelle ses
outils comme prévu), ce que les garde-fous refusent, les phrases écrites d'après les faits, la page et la voix."""
import copy
import shutil
import urllib.error

import pytest
from bs4 import BeautifulSoup

from carnet import agent, anglais, bilan, partage, render, voix
from test_rendu import CHANT, carnet  # noqa: F401  (même carnet figé que pour la mise en page)


@pytest.fixture
def riche(carnet):  # noqa: F811
    """Le carnet figé, au retour d'une balade préparée, dans une collection qui a déjà une autre balade."""
    c = copy.deepcopy(carnet)
    sceau, huppe = c["entries"][0], c["entries"][1]
    sceau.update(premiere="Première fois !", annoncee="Surprise")
    huppe.update(annoncee="Pari tenu")
    huppe["bird"]["best"] = 0.97
    c["entries"].append({"n": 5, "time": "12 h 40", "near": "Gorges d'Apremont", "fr": "Lézard des murailles",
                         "sci": "Podarcis muralis", "rank": "espèce", "kind": "photo", "group": "Être vivant", "confidence": "sûr",
                         "how": "BioCLIP 2, score 0,93", "note": "Il aime les murs.", "image": sceau["image"],
                         "meme_endroit": "Au même endroit le 7 octobre 2023 : Amanite tue-mouches, à 80 m d'ici"})
    c["attendu"] = {"surprises": [{"n": 1, "fr": "Sceau-de-Salomon odorant", "rarete":
                                   "seulement 3 observations à moins de 5 km à cette saison", "rare": True}]}
    c["collection"] = {"chiffre": 1, "texte": "première fois", "page": "ma-collection.html", "total": 31}
    c["saisons"] = {"chiffre": "3,2 km", "texte": "déjà parcourus le 7 octobre 2023", "page": "saisons.html"}
    return c


def test_ce_qui_rend_chaque_rencontre_marquante(riche):
    cands = bilan.candidats(riche)
    # l'alouette (à confirmer) et la violette (arrêtée au genre) ne sont pas des moments forts
    assert set(cands) == {1, 2, 5}
    assert set(cands[1]) == {"premiere", "surprise"} and cands[1]["surprise"]["observations"] == 3
    assert set(cands[2]) == {"pari", "vue_et_entendue", "chant"} and cands[2]["chant"] == {"pour_cent": 97}
    assert cands[5] == {"saison": {"texte": "Au même endroit le 7 octobre 2023 : Amanite tue-mouches"}}


def test_la_regle_et_les_phrases(riche):
    b = bilan.choisir(riche)  # sans modèle : la règle fixe
    assert b["par"] == "règle" and b["choix"] == "Choisis par ma règle fixe parmi 3 rencontres qui comptent."
    # la plus forte raison de chaque rencontre, sans en prendre deux fois la même ; dans l'ordre de la balade
    assert [(m["n"], m["raison"]) for m in b["moments"]] == [(1, "premiere"), (2, "pari"), (5, "saison")]
    assert [m["etiquette"] for m in b["moments"]] == ["Première fois !", "Pari tenu", "Même endroit"]
    assert b["resume"] == "5 espèces en 1 h 50, sur 3,2 km."
    assert b["texte"] == (
        "Le bilan de ta balade : 5 espèces en 1 h 50, sur 3,2 km. Mes trois moments forts. "
        "D'abord, à 10 h 24, Mare aux Fées : Sceau-de-Salomon odorant. Une espèce que tu n'avais jamais rencontrée. "
        "Ensuite, à 10 h 31 : Huppe fasciée. Un de mes paris d'avant la balade, tenu. "
        "Enfin, à 12 h 40, Gorges d'Apremont : Lézard des murailles. Au même endroit le 7 octobre 2023 : Amanite tue-mouches. "
        "Ta collection compte maintenant 31 espèces. À la prochaine balade !")
    # la voix lit tout en toutes lettres
    assert not any(ch.isdigit() for ch in voix.dit(b["texte"]))


def test_moins_de_trois_rencontres(carnet):  # noqa: F811
    b = bilan.choisir(carnet)
    # rien de marquant : les deux rencontres affirmées, la première de la balade et celle vue et entendue
    assert [(m["n"], m["raison"], m["pourquoi"]) for m in b["moments"]] == [
        (1, "rencontre", "Ta première rencontre de la balade."), (2, "vue_et_entendue", "Sur ta photo et dans ton enregistrement à la fois.")]
    assert "Mes deux moments forts. D'abord, à 10 h 24, Mare aux Fées" in b["texte"]
    assert b["texte"].endswith(". À la prochaine balade !")
    sans = dict(carnet, entries=[e for e in carnet["entries"] if e["confidence"] == "à confirmer"])
    assert bilan.choisir(sans) is None  # rien d'affirmé : pas de bilan


class FauxMinistral:
    """Ministral qui appelle ses outils comme prévu ; chaque tour reçoit les résultats du précédent."""
    kind, name, target, panne = "ollama", "ministral-3:8b", "ministral-3:8b", ""

    def __init__(self, appels):
        self.appels, self.vus = list(appels), []

    def outils(self, messages, tools, max_tokens=200):
        self.vus.append(messages[-1])
        if not self.appels:
            return {"role": "assistant", "content": "fini"}
        nom, args = self.appels.pop(0)
        return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": nom, "arguments": args}}]}


def test_ministral_choisit_les_moments_forts(riche):
    faux = FauxMinistral([
        ("rencontres", {}),
        ("planche", {"n": 2}),
        ("retenir", {"n": 2, "raison": "chant"}),
        ("retenir", {"n": 3, "raison": "rare"}),  # l'alouette, à confirmer : pas une rencontre qui compte
        ("retenir", {"n": "n° 5", "raison": "rare"}),  # rien ne dit qu'elle est rare : raison refusée, la vraie gardée
        ("retenir", {"n": 1, "raison": "premiere"}),
        ("conclure", {}),
    ])
    J = agent.Journal()
    b = bilan.choisir(riche, faux, J)
    assert b["par"] == "modèle" and b["refus"] == 2 and b["outils"][0] == "rencontres"
    assert [(m["n"], m["raison"]) for m in b["moments"]] == [(1, "premiere"), (2, "chant"), (5, "saison")]
    assert b["moments"][1]["pourquoi"] == "Un chant si net que BirdNET en est sûr à 97\u202f%."
    assert b["choix"] == "Choisis par Ministral 3 8B parmi 3 rencontres qui comptent ; 2 choix refusés par mes garde-fous."
    # ce que le modèle a lu : les rencontres et leurs raisons, puis le détail d'une planche
    assert "n° 2 · 10 h 31 · Huppe fasciée (Upupa epops), oiseau, vue et entendue · raisons : pari, vue_et_entendue, chant" \
        in faux.vus[1]["content"]
    assert faux.vus[2]["content"].startswith("Planche n° 2 : Huppe fasciée (Upupa epops), oiseau, « probable »")
    assert "Refusé" in faux.vus[4]["content"] and "Raison « rare » refusée" in faux.vus[5]["content"]
    # au journal : l'étape, un sous-pas par outil (les refus marqués), puis le bilan ; chacun porte son anglais
    titres = [(s["title"], s.get("niveau", 1), bool(s.get("refuse"))) for s in J.steps]
    assert titres == [("Je choisis les moments forts", 1, False), ("je passe en revue les rencontres", 2, False),
                      ("Huppe fasciée · je relis la planche", 2, False), ("Huppe fasciée · je retiens", 2, False),
                      ("je retiens une rencontre", 2, True), ("Lézard des murailles · je retiens", 2, True),
                      ("Sceau-de-Salomon odorant · je retiens", 2, False), ("je conclus", 2, False),
                      ("J'écris le bilan de la balade", 1, False)]
    assert J.steps[-1]["detail"] == ("10 h 24 Sceau-de-Salomon odorant (première fois), 10 h 31 Huppe fasciée (chant très net), "
                                     "12 h 40 Lézard des murailles (même endroit) ; 2 choix refusés par mes garde-fous")
    assert J.steps[-1]["en"]["detail"].startswith("10:24 Scented Solomon's-seal (first time), 10:31 Common Hoopoe (very clear song)")
    assert J.steps[3]["en"] == {"title": "Common Hoopoe · I keep it", "detail": "highlight 1 of 3: very clear song", "tool": "keep"}


def test_un_modele_qui_ne_conclut_pas(riche):
    faux = FauxMinistral([("retenir", {"n": 5, "raison": "saison"})])  # puis il ne dit plus rien
    b = bilan.choisir(riche, faux)
    assert b["par"] == "modèle" and b["completes"] == 2 and b["choix"].endswith("; 2 complétés par ma règle.")
    assert [m["n"] for m in b["moments"]] == [1, 2, 5]


def test_conclure_trop_tot(riche):
    # « conclure » avant d'avoir retenu ses trois moments forts : refusé, tant qu'il reste du budget pour les retenir
    faux = FauxMinistral([("rencontres", {}), ("conclure", {}), ("retenir", {"n": 1, "raison": "surprise"}),
                          ("retenir", {"n": 2, "raison": "pari"}), ("retenir", {"n": 5, "raison": "saison"}), ("conclure", {})])
    b = bilan.choisir(riche, faux)
    assert "Refusé : tu as retenu 0 moment(s) fort(s) sur 3" in faux.vus[2]["content"]
    assert b["refus"] == 1 and b["completes"] == 0 and b["outils"] == ["rencontres", "conclure", "retenir", "retenir", "retenir",
                                                                         "conclure"]
    assert [m["raison"] for m in b["moments"]] == ["surprise", "pari", "saison"]
    # il répond par une phrase au lieu d'un outil : sa phrase ne va pas au carnet, on lui redemande ses outils
    bavard = FauxMinistral([])
    bavard.outils = lambda messages, tools, max_tokens=200: (bavard.vus.append(messages[-1]) or
                                                              {"role": "assistant", "content": "La huppe était superbe !"})
    b = bilan.choisir(riche, bavard)
    assert "N'écris pas de phrase" in bavard.vus[1]["content"] and len(bavard.vus) == 2
    assert b["completes"] == 3 and "superbe" not in str(b)


def test_repli_sur_la_regle(riche):
    class Panne(FauxMinistral):
        def outils(self, messages, tools, max_tokens=200):
            raise urllib.error.URLError("connexion refusée")
    J = agent.Journal()
    b = bilan.choisir(riche, Panne([]), J)
    assert b["par"] == "repli" and len(b["moments"]) == 3 and b["choix"].startswith("Choisis par ma règle fixe")
    assert [s["title"] for s in J.steps] == ["Je choisis les moments forts", "Je reviens à ma règle fixe",
                                            "J'écris le bilan de la balade"]


def test_la_voix_finit_par_le_bilan(riche):
    riche["bilan"] = bilan.choisir(riche)
    p = voix.passages(riche)
    assert list(p)[-2:] == ["mot", "bilan"]
    texte, noms = p["bilan"]
    assert texte.startswith("Le bilan de ta balade : 5 espèces")
    assert {"Sceau-de-Salomon odorant", "Huppe fasciée", "Lézard des murailles", "Mare aux Fées"} <= set(noms)


def test_le_bilan_dans_la_page(riche, tmp_path):
    riche["bilan"] = bilan.choisir(riche)
    mp3 = lambda nom: str(shutil.copy(CHANT, tmp_path / nom))  # noqa: E731
    riche["voix"] = {"couverture": mp3("voix_couverture.mp3"), "mot": mp3("voix_mot.mp3"), "bilan": mp3("voix_bilan.mp3")}
    riche["voix_min"] = 3
    render.render(riche, str(tmp_path / "carnet.html"))
    page = BeautifulSoup((tmp_path / "carnet.html").read_text(encoding="utf-8"), "html.parser")
    s = page.select_one("section#bilan")
    assert s.h2.get_text(" ", strip=True).startswith("Le bilan de la balade")
    # le dernier passage lu par la voix ; un bouton pour l'écouter seul
    assert page.select("[data-voix]")[-1] is s and s["data-quoi"] == "Le bilan de la balade"
    assert s.select_one("button.ecouter-bilan")
    moments = s.select("a.moment")
    assert [a["href"] for a in moments] == ["#planche-1", "#planche-2", "#planche-5"]
    assert [a.select_one(".tampon").get_text() for a in moments] == ["Première fois !", "Pari tenu", "Même endroit"]
    # la vignette reprend l'aquarelle de la planche, déjà dans la page : rien de plus dans le fichier
    assert [im["data-copie"] for im in s.select("img")] == ["#planche-1 .art img", "#planche-2 .art img", "#planche-5 .art img"]
    assert s.select_one(".fin").get_text() == "Ta collection compte maintenant 31 espèces. À la prochaine balade !"
    # à imprimer : les vignettes dans la page, ni voix ni bouton
    render.render(riche, str(tmp_path / "imprimer.html"), pdf=True)
    imp = BeautifulSoup((tmp_path / "imprimer.html").read_text(encoding="utf-8"), "html.parser").select_one("section#bilan")
    assert not imp.has_attr("data-voix") and not imp.select("button, a")
    assert all(im["src"].startswith("data:image/jpeg;base64,") for im in imp.select("img"))
    # la copie à envoyer sans la voix : le bouton du bilan part avec elle
    sans, n = partage.retirer_voix((tmp_path / "carnet.html").read_text(encoding="utf-8"))
    assert n == 3 and not BeautifulSoup(sans, "html.parser").select("button.ecouter-bilan, [data-voix]")


def test_le_bilan_en_anglais(riche, tmp_path):
    riche["bilan"] = bilan.choisir(riche)
    riche["en"] = anglais.traduire(riche)
    b = riche["en"]["bilan"]
    assert [m["nom"] for m in b["moments"]] == ["Scented Solomon's-seal", "Common Hoopoe", "Common Wall Lizard"]
    assert [m["time"] for m in b["moments"]] == ["10:24", "10:31", "12:40"]
    assert [m["etiquette"] for m in b["moments"]] == ["First time!", "Bet won", "Same spot"]
    assert [m["pourquoi"] for m in b["moments"]] == ["A species you had never met before.",
                                                     "One of my bets from before the walk, won.",
                                                     "Same spot on 7 October 2023: Fly Agaric."]
    assert bilan.pourquoi_en("surprise", bilan.candidats(riche)[1]["surprise"]) == \
        "A surprise, missing from my outing sheet; only 3 observations within 5 km in this season."
    assert b["resume"] == "5 species in 1 h 50 min, over 3.2 km." and b["choix"] == "Chosen by my fixed rule among 3 encounters that count."
    assert b["fin"] == "Your collection now holds 31 species. See you on the next walk!" and "texte" not in b
    anglais.manquants.clear()
    render.render(riche, str(tmp_path / "carnet.html"))
    assert anglais.manquants == set()
    page = BeautifulSoup((tmp_path / "carnet.html").read_text(encoding="utf-8"), "html.parser")
    en = page.select_one("main[lang=en] section#en-bilan")
    assert en.h2.get_text(" ", strip=True).startswith("The summary of the walk")
    assert [a["href"] for a in en.select("a.moment")] == ["#en-planche-1", "#en-planche-2", "#en-planche-5"]
    assert en.select_one("img")["data-copie"] == "#planche-1 .art img"  # l'aquarelle de la page française
