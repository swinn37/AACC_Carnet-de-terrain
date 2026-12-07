"""La version anglaise du carnet : lexique, noms anglais des espèces, traduction relue (chiffres et noms latins),
une seule page avec les deux langues, le PDF et la copie à envoyer en anglais. Sans modèle : un faux traducteur."""
import copy
import re
import shutil

import pytest
from bs4 import BeautifulSoup

from carnet import agent, anglais, birds, decisions, partage, render, vision
from conftest import ROOT, copie_mini_balade
from test_agent import FauxBioclip, FauxBirdnet


class FauxModele:
    """Un modèle local qui « traduit » : il préfixe le texte, ou se trompe exprès (chiffre changé, nom latin inventé)."""
    kind, name = "ollama", "faux-traducteur"

    def __init__(self, reponses=None):
        self.reponses = reponses or {}
        self.demandes = []

    def chat(self, system, user, max_tokens=0, temperature=0):
        texte = user.split("\n\n", 1)[1].split("\n\n(")[0]
        self.demandes.append(texte)
        return self.reponses.get(texte, "EN " + anglais.RESTE_FR.sub("x", texte))  # plus un mot de français


def test_lexique():
    assert anglais.date("dimanche 18 mai 2023") == "Sunday 18 May 2023"
    assert anglais.date("1er août 2026") == "1 August 2026"
    assert anglais.heure("0 h 40") == "0:40" and anglais.duree("3 h 05") == "3 h 05 min"
    assert anglais.nom("Podarcis muralis") == "Common Wall Lizard"
    assert anglais.nom("Fringilla coelebs") == "Common Chaffinch"
    assert anglais.nom("Aceria hulli") == "Aceria hulli"  # pas de nom anglais : le nom latin
    assert len(anglais.noms_anglais()) > 15000
    assert anglais.carte('<text class="depart" x="1">départ 9 h 05 · retour 12 h 10</text>') == \
        '<text class="depart" x="1">start 9:05 · back 12:10</text>'
    assert anglais.carte('<text class="depart arrivee" x="1">arrivée 12 h 21</text>') == \
        '<text class="depart arrivee" x="1">finish 12:21</text>'


def test_noms_et_chiffres_avant_le_modele(cl):
    T = anglais.Traducteur(cl=cl)
    t = T.prepare("Sans doute lézard des murailles (Podarcis muralis), peut-être Aceria hulli à 27 % ; 30 121 espèces, 7,0 km")
    assert t == "Sans doute Common Wall Lizard (Podarcis muralis), peut-être Aceria hulli à 27%; 30,121 espèces, 7.0 km"
    assert T.noms == {"lézard des murailles": "Common Wall Lizard"}
    assert T.prepare("Je garde Lézard des murailles, « à confirmer ».") == "Je garde Common Wall Lizard, “to be confirmed”."


def test_traduction_relue(cl):
    bon = "I stop at species: Common Wall Lizard (Podarcis muralis), 89%."
    faux = FauxModele({
        "Je m'arrête à l'espèce: Common Wall Lizard (Podarcis muralis), 89%.": bon,
        "Vue à 12:12.": "Seen at 12:15.",  # l'heure a changé : refusé
        "Ce pourrait aussi être lézard catalan.": "It could also be Podarcis lilfordi.",  # nom latin inventé : refusé
        "Une plante à fleurs.": "Une plante à fleurs.",  # pas traduit : refusé
    })
    T = anglais.Traducteur(faux, cl=cl)
    assert T.texte("Je m'arrête à l'espèce : Lézard des murailles (Podarcis muralis), 89 %.") == bon
    assert T.texte("Vue à 12 h 12.") == "Vue à 12 h 12."  # reste en français, tel quel
    assert T.texte("Ce pourrait aussi être lézard catalan.") == "Ce pourrait aussi être lézard catalan."
    assert T.texte("Une plante à fleurs.") == "Une plante à fleurs."
    assert (T.traduits, T.gardes) == (1, 3)
    assert len(faux.demandes) == 7  # un deuxième essai pour chaque refus
    assert T.titre("Je lis ta balade") == "I read your walk"
    assert T.titre("Lézard des murailles ? (12 h 12) · je conclus") == "Common Wall Lizard? (12:12) · I conclude"
    assert T.issue("arrêt à la famille") == "stopped at family" and T.issue("remonté au genre") == "moved up to genus"
    assert T.texte("personne pour répondre", court=True) == "nobody to answer"  # lexique, sans le modèle


def test_nombres_en_lettres(cl):
    faux = FauxModele({"À midi treize, un criquet.": "At 12:13, a grasshopper.",
                       "Vu à 12:12, un criquet.": "Seen at 12:12 and 14:00, a grasshopper."})
    T = anglais.Traducteur(faux, cl=cl)
    assert T.texte("À midi treize, un criquet.") == "At 12:13, a grasshopper."  # des chiffres pour des mots : accepté
    assert T.texte("Vu à 12 h 12, un criquet.") == "Vu à 12 h 12, un criquet."  # une heure inventée : refusé
    faux.reponses["3 photos de criquet."] = "Three grasshopper photos."
    assert T.texte("3 photos de criquet.") == "Three grasshopper photos."  # « three » vaut 3


def test_journal_phrases_types(cl):
    T = anglais.Traducteur(None, cl=cl)
    T.ajoute("Pinson des arbres", "Fringilla coelebs")
    assert T.detail("3 photos, 2 enregistrements, de 10 h 24 à 12 h 21, position GPS lue dans les photos") == \
        "3 photos, 2 recordings, from 10:24 to 12:21, GPS position read from the photos"
    assert T.detail("2 photo(s) nommée(s) à l'espèce ; pour les 1 autre(s), l'espèce n'atteint pas 70 % : je m'arrête au "
                    "genre, à la famille ou plus haut, et je garde l'espèce comme piste").startswith(
        "2 photos named to species; for the other one, the species does not reach 70%")
    assert T.detail("6 textes rédigés à partir des seuls faits, 158 jetons générés en 43 s (5 jetons/s en génération pure)") == \
        "6 texts written from the facts alone, 158 tokens generated in 43 s (5 tokens/s of pure generation)"
    assert T.detail("2 espèces jamais rencontrées avant : Pinson des arbres, Aceria hulli ; 1 retrouvaille : Pinson des "
                    "arbres (1 à confirmer, pas encore comptée) ; ta collection compte maintenant 40 espèces en 3 balades") == (
        "2 species never met before: Common Chaffinch, Aceria hulli; 1 met again: Common Chaffinch (1 to be confirmed, "
        "not counted yet); your collection now holds 40 species from 3 walks")
    assert T.gardes == 0  # rien n'est passé par le modèle
    assert T.detail("Une phrase libre de l'agent.") == "Une phrase libre de l'agent."  # pas un modèle connu : au modèle


def test_doute_et_mot_phrases_types(cl):
    T = anglais.Traducteur(None, cl=cl)
    e = {"rank": "famille", "piste": "Oedipoda germanica", "alternatives": ["Oedipoda germanica", "Sphingonotus rubescens",
         "Oedipoda caerulescens"], "autre_regne": "un animal", "confidence": "probable",
         "doute": "Je m'arrête à la famille : l'espèce n'est pas sûre. Sans doute œdipode rouge (Oedipoda germanica)."}
    assert anglais.doute(e, cl, T) == (
        f"I stop at family level: the species is not certain. Most likely {anglais.nom('Oedipoda germanica', cl)} "
        f"(Oedipoda germanica), possibly {anglais.nom('Sphingonotus rubescens', cl)} (Sphingonotus rubescens) or "
        f"{anglais.nom('Oedipoda caerulescens', cl)} (Oedipoda caerulescens). A second opinion sees an animal instead.")
    e = {"rank": "espèce", "sci": "Podarcis muralis", "alternatives": ["Podarcis muralis", "Podarcis liolepis"],
         "confidence": "probable", "doute": "Probable : ce pourrait aussi être lézard catalan."}
    assert anglais.doute(e, cl, T) == f"Likely: it could also be {anglais.nom('Podarcis liolepis', cl)}."
    e = {"rank": "espèce", "sci": "Turdus merula", "alternatives": [], "bird": {"best": 0.42},
         "confidence": "à confirmer", "doute": "À confirmer : BirdNET n'en est sûr qu'à 42 %."}
    assert anglais.doute(e, cl, T) == "To be confirmed: BirdNET is only 42% sure."
    fr = ("Restent à confirmer : Lézard des murailles, Insecte et Merle noir. La prochaine fois, essaie une photo plus "
          "proche, sous un autre angle (feuilles, revers des ailes) et un enregistrement plus long, téléphone immobile.")
    assert anglais.mot(fr, ["Common Wall Lizard", "Insect", "Eurasian Blackbird"], T) == (
        "Still to be confirmed: Common Wall Lizard, Insect and Eurasian Blackbird. Next time, try a closer photo, from "
        "another angle (leaves, underside of the wings) and a longer recording, with the phone held still.")
    assert T.gardes == 0  # rien n'est passé par le modèle


def test_sans_modele_la_phrase_reste_en_francais(cl):
    T = anglais.Traducteur(None, cl=cl)
    assert T.texte("Vue et photographiée à 10 h 24.") == "Vue et photographiée à 10 h 24."
    assert T.gardes == 1


@pytest.fixture(scope="module")
def bilingue(tmp_path_factory):
    """La mini-balade de test_agent.py, faite par l'agent puis traduite par le faux modèle."""
    tmp = tmp_path_factory.mktemp("anglais")
    balade, out = copie_mini_balade(tmp / "balade"), tmp / "sortie"
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(vision, "PhotoIdentifier", FauxBioclip)
        mp.setattr(birds, "BirdListener", FauxBirdnet)
        c = agent.run(str(balade), str(out), llm_spec="none", cache_dir=str(tmp / "cache"), online=False,
                      poser=False, peinture="opencv")
        mp.setattr("carnet.llm.LLM", lambda spec, cache=None: FauxModele())
        c["en"] = anglais.traduire(c, "ollama:faux", tmp / "cache")
    anglais.manquants.clear()
    render.render(c, str(out / "carnet.html"))
    return c, out


def test_version_anglaise(bilingue):
    c, out = bilingue
    en = c["en"]
    assert en["date"] == "Thursday 18 May 2023" and en["titre"] == "Walk of Thursday 18 May 2023"
    assert re.fullmatch(r"\d+:\d\d", en["debut"]) and en["duree"].endswith(" min")
    noms = [e["fr"] for e in en["entries"]]
    assert noms == ["Scented Solomon's-seal", "Common Chaffinch", "Woodlark", "Columbine"]  # Aquilegia : arrêt au genre
    assert [e["group"] for e in en["entries"]] == ["Plant", "Bird", "Bird", "Plant"]
    assert all(e["note"].startswith("EN ") for e in en["entries"])
    assert "Common columbine (Aquilegia vulgaris)" in en["entries"][3]["doute"]  # le nom anglais posé avant le modèle
    assert [e["confidence"] for e in en["entries"]] == [e["confidence"] for e in c["entries"]]  # les classes restent
    assert "BirdNET, confidence 92%" in en["entries"][1]["how"]
    titres = [s["title"] for s in en["journal"]]
    assert titres[0] == "I read your walk" and titres[-1] == "I translate the notebook into English"
    assert c["journal"][-1]["title"] == "Je traduis le carnet en anglais"  # l'étape est aussi au journal français
    c2 = copy.deepcopy(c)
    anglais.traduire(c2)  # traduit une deuxième fois (l'appli retraduit après la voix) : l'étape n'est pas doublée
    assert [s["title"] for s in c2["journal"]].count("Je traduis le carnet en anglais") == 1
    assert "every number checked" in en["journal"][-1]["detail"]
    fr_details = {s["detail"] for s in c["journal"] if s.get("detail")}
    assert not any(s["detail"] in fr_details for s in en["journal"] if s.get("detail"))  # aucun détail resté en français
    assert en["journal"][0]["detail"].startswith("3 photos, 2 recordings, from ")  # phrase type, sans le modèle
    assert "voix" not in en and all("voix" not in e for e in en["entries"])  # la voix lit le français
    tb = decisions.tableau(en, "en")
    assert [t["titre"] for t in tb["tuiles"]] == ["I investigate my doubts", "I only claim what I measure",
                                                  "I keep my doubts", "I check what I wrote"]


def test_une_page_deux_langues(bilingue):
    c, out = bilingue
    html = (out / "carnet.html").read_text(encoding="utf-8")
    page = BeautifulSoup(html, "html.parser")
    fr, en = page.select("main")
    assert (fr["lang"], en["lang"]) == ("fr", "en") and en.has_attr("hidden") and not fr.has_attr("hidden")
    assert en["data-titre"] == "Field notebook · Thursday 18 May 2023"
    assert [a["data-langue"] for a in fr.select(".langues a")] == ["fr", "en"]
    assert fr.select_one(".langues a[aria-current]")["data-langue"] == "fr"
    assert en.select_one(".langues a[aria-current]")["data-langue"] == "en"
    assert en.select_one("h2").get_text(" ", strip=True).startswith("The route")
    assert [h.get_text(" ", strip=True).split(" ")[0] for h in en.select("section > h2")][:3] == ["The", "What", "What"]
    assert anglais.manquants == set()  # chaque mot fixe de la page a sa traduction
    # les aquarelles, sonogrammes et chants ne sont qu'une fois dans le fichier : l'anglais les reprend au français
    assert html.count("data:image/webp") == len(fr.select(".art img")) + 0
    for el in en.select("[data-meme]"):
        de = page.select_one(el["data-meme"])
        assert de is not None and (de.get("src") or de.get("data-src", "")).startswith("data:"), el["data-meme"]
        assert de.find_parent("main")["lang"] == "fr"
    assert len(en.select("[data-meme]")) == len(fr.select(".art img")) + 2 * len(fr.select(".song"))
    assert en.select_one(".carte-ici") is not None and en.select_one("svg.carte") is None  # la carte passe d'une langue à l'autre
    ids = [x["id"] for x in page.select("[id]")]
    assert len(ids) == len(set(ids))  # les ancres de la version anglaise sont préfixées (en-planche-3)
    assert all(a["href"][1:] in ids for a in en.select('a[href^="#"]'))
    assert "Your photos and recordings never left your computer" in en.select_one(".local").get_text()


def test_attendu_vu_en_anglais(bilingue, tmp_path, cl):
    """La partie « Attendu, vu » (fiche de sortie préparée avant la balade) dans les deux langues."""
    c, _ = bilingue
    c = copy.deepcopy(c)
    e1, e2 = c["entries"][0], c["entries"][1]
    e1["annoncee"], e2["annoncee"] = "Pari tenu", "Surprise"
    c["attendu"] = {"lieu": "Forêt de Fontainebleau", "date_fr": "jeudi 18 mai 2023", "creee_fr": "7 décembre 2026",
                    "source": "à moins de 5 km, d'avril à juin", "n_attendues": 40, "paris_tenus": 1,
                    "vues": [{"n": e1["n"], "fr": e1["fr"], "sci": e1["sci"], "pari": True}],
                    "paris": [{"sci": e1["sci"], "fr": e1["fr"], "n": 68, "vue": True},
                              {"sci": "Fringilla coelebs", "fr": "Pinson des arbres", "n": 50, "vue": False}],
                    "surprises": [{"n": e2["n"], "fr": e2["fr"], "sci": e2["sci"], "pari": False, "rare": True,
                                   "rarete": "seulement 3 observations à moins de 5 km à cette saison"}],
                    "manquees": [{"sci": "Turdus merula", "fr": "Merle noir"}]}
    c["en"] = anglais.traduire(c)
    a = c["en"]["attendu"]
    assert a["source"] == "within 5 km, from April to June"
    assert a["surprises"][0]["rarete"] == "only 3 observations within 5 km in this season"
    assert a["paris"][1]["fr"] == "Common Chaffinch" and a["manquees"][0]["fr"] == anglais.nom("Turdus merula", cl)
    assert a["vues"][0]["fr"] == c["en"]["entries"][0]["fr"]  # le nom de la planche
    anglais.manquants.clear()
    render.render(c, str(tmp_path / "carnet.html"))
    page = BeautifulSoup((tmp_path / "carnet.html").read_text(encoding="utf-8"), "html.parser")
    fr, en = page.select("main")
    assert fr.select_one("#attendu h2").get_text(" ", strip=True).startswith("Attendu, vu")
    assert en.select_one("#en-attendu h2").get_text(" ", strip=True).startswith("Expected, seen")
    assert "My outing sheet for" in en.select_one(".attendu .source").get_text()
    assert [x.get_text() for x in en.select(".annonce")] == ["Bet won", "Surprise"]
    assert all(x["href"].startswith("#en-planche-") for x in en.select(".attendu a"))
    assert anglais.manquants == set()
    assert sum(".attendu .scores{" in st.get_text() for st in page.select("style")) == 1  # son style, une seule fois


def test_pdf_en_anglais(bilingue, tmp_path):
    c, out = bilingue
    page = tmp_path / "en.html"
    render.render(c, str(page), pdf=True, langue="en")
    p = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    assert [m["lang"] for m in p.select("main")] == ["en"] and p.html["lang"] == "en"
    assert p.title.string.startswith("Field notebook")
    assert p.select_one(".releve th").get_text() == "no." and not p.select("[data-meme]")  # images dans la page
    assert p.select_one(".langues") is None
    if render.chromium():
        pdf = render.to_pdf(c, str(tmp_path / "carnet.en.pdf"), langue="en")
        assert pdf and open(pdf, "rb").read(5) == b"%PDF-"


def test_carnet_d_avant_et_francais_seul(bilingue, tmp_path):
    c, out = bilingue
    seul = {k: v for k, v in c.items() if k != "en"}
    render.render(seul, str(tmp_path / "fr.html"))
    p = BeautifulSoup((tmp_path / "fr.html").read_text(encoding="utf-8"), "html.parser")
    assert [m["lang"] for m in p.select("main")] == ["fr"] and p.select_one(".langues") is None
    assert "carte-ici" not in str(p) and "?lang=" not in str(p)


def test_copie_a_envoyer_bilingue(bilingue, tmp_path):
    c, out = bilingue
    src = tmp_path / "carnet"
    shutil.copytree(out, src, ignore=shutil.ignore_patterns("_atelier"))
    r = partage.partager(src / "carnet.html")
    p = BeautifulSoup((src / r["nom"]).read_text(encoding="utf-8"), "html.parser")
    fr, en = p.select("main")
    assert "promeneur" in fr.select_one(".local").get_text() and "walker" in en.select_one(".local").get_text()
    assert "This whole notebook fits in this single file" in en.select_one("footer").get_text()
    assert "Tout ce carnet tient dans ce seul fichier" in fr.select_one("footer").get_text()
    assert not p.select('a[href="ma-collection.html"]')


def test_ligne_de_commande():
    import subprocess
    import sys
    aide = subprocess.run([sys.executable, "-m", "carnet", "--help"], capture_output=True, text=True, cwd=ROOT).stdout
    assert "--anglais" in aide
