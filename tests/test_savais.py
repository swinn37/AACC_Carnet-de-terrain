"""« Le savais-tu ? » : l'article de l'espèce découpé en phrases, le choix du modèle, la double vérification (le code mot à
mot, puis la relecture du modèle), la phrase de l'article citée quand la reformulation est refusée, rien plutôt qu'une
anecdote douteuse ; le cache hors ligne, le carnet en français et en anglais. Sans réseau ni vrai modèle."""
import copy
import json

import pytest
import requests
from bs4 import BeautifulSoup

from carnet import agent, anglais, birds, render, savais, vision
from conftest import copie_mini_balade
from test_agent import FauxBioclip, FauxBirdnet

URL = "https://fr.wikipedia.org/wiki/Erithacus_rubecula"
PAGE = """<html><body><h1 id="firstHeading">Rouge-gorge familier</h1>
<div class="mw-parser-output">
<div class="bandeau-container metadata"><p>Cet article est une ébauche concernant les oiseaux, à compléter un jour.</p></div>
<section><p>Le <b>Rouge-gorge familier</b> (<i>Erithacus rubecula</i>) est une espèce de passereaux de la famille des
Muscicapidae<sup class="reference">[1]</sup>.</p></section>
<section><div class="mw-heading mw-heading2"><h2 id="Comportement">Comportement</h2></div>
<p>Le rouge-gorge chante toute l'année sauf en été. Il chante aussi la nuit près des lampadaires des villes.
Il l'émet surtout depuis un perchoir bien dégagé au bord du jardin.</p></section>
<section><div class="mw-heading mw-heading2"><h2 id="Alimentation">Alimentation</h2></div>
<p>Il suit souvent le jardinier qui bêche pour attraper les vers remontés à la surface.</p></section>
<section><div class="mw-heading mw-heading2"><h2 id="Taxonomie">Taxonomie</h2></div>
<section><div class="mw-heading mw-heading3"><h3 id="Systématique">Systématique</h3></div>
<p>L'espèce a été décrite par le naturaliste suédois Carl von Linné en 1758, sous le nom de Motacilla rubecula.</p></section>
<section><div class="mw-heading mw-heading3"><h3 id="Ornithonymie">Ornithonymie</h3></div>
<p>Au XIX<sup>e</sup> siècle, on l'appelait encore « rouge-bourse » dans certaines campagnes de l'ouest de la France.</p>
</section></section>
<section><div class="mw-heading mw-heading2"><h2 id="Culture">Culture</h2></div>
<p>Le poète René Char a plusieurs fois évoqué le rouge-gorge, le gentil luthier des campagnes.</p></section>
<section><div class="mw-heading mw-heading2"><h2 id="Références">Notes et références</h2></div>
<p>Une référence bibliographique assez longue pour être un paragraphe de cette page.</p></section>
</div></body></html>"""
FICHE = {"title": "Rouge-gorge familier", "url": URL,
         "extract": "Le Rouge-gorge familier (Erithacus rubecula) est une espèce de passereaux de la famille des Muscicapidae."}
NOTE = "Ce passereau a été placé dans la famille des Muscicapidae."


def planche(**kw):
    return {"n": 1, "sci": "Erithacus rubecula", "fr": "Rougegorge familier", "rank": "espèce", "fiche": FICHE,
            "note": NOTE, **kw}


class FauxModele:
    """Ministral pour de faux : choisit une phrase (CHOIX/ANECDOTE), puis relit (VERDICT), selon ce qu'on lui dicte."""
    kind, name = "ollama", "faux-ministral"

    def __init__(self, choix="", verdict="rien\nVERDICT: FIDÈLE"):
        self.choix, self.verdict, self.demandes = choix, verdict, []

    def chat(self, system, user, max_tokens=0, temperature=0):
        self.demandes.append(user)
        return self.verdict if "VERDICT" in user else self.choix


class Articles:
    def get(self, url):
        return savais.paragraphes(PAGE) if url == URL else []


def candidates():
    return savais.candidates(savais.paragraphes(PAGE), FICHE["extract"], NOTE,
                             ["Rougegorge familier", "Erithacus rubecula", "Rouge-gorge familier"])


def test_article_en_sections():
    p = savais.paragraphes(PAGE)
    assert [(x["h2"], x["h3"]) for x in p] == [("", ""), ("Comportement", ""), ("Alimentation", ""),
                                                ("Taxonomie", "Systématique"), ("Taxonomie", "Ornithonymie"),
                                                ("Culture", ""), ("Notes et références", "")]
    assert "ébauche" not in json.dumps(p)  # le bandeau de maintenance n'est pas l'article
    assert p[0]["texte"].endswith("de la famille des Muscicapidae.")  # renvoi [1] retiré
    assert "Au XIXe siècle" in p[4]["texte"] and p[4]["ancre"] == "Ornithonymie"  # l'exposant reste collé


def test_phrases_coupees_sans_couper_les_abreviations():
    assert savais.decouper("Décrit par C. von Linné en 1758. Connu depuis 300 av. J.-C. au moins. Fin.") == [
        "Décrit par C. von Linné en 1758.", "Connu depuis 300 av. J.-C. au moins.", "Fin."]


def test_phrases_candidates():
    c = candidates()
    textes = [x["texte"] for x in c]
    assert not any("Linné" in t for t in textes)  # Taxonomie / Systématique : écartée
    assert not any("Muscicapidae" in t for t in textes)  # l'introduction déjà dans la note
    assert not any("référence" in t for t in textes)  # Notes et références
    assert any("rouge-bourse" in t for t in textes)  # Taxonomie / Ornithonymie : gardée
    assert sum(x["section"] == "Comportement" for x in c) == 2  # deux phrases au plus par section
    assert c[0]["section"] == "Culture"  # un poète : la phrase la mieux notée
    seule = {x["texte"]: x["seule"] for x in c}
    assert seule["Le rouge-gorge chante toute l'année sauf en été."]
    # « Il » juste après une phrase sur le rouge-gorge : c'est lui
    assert seule["Il chante aussi la nuit près des lampadaires des villes."]


def test_phrase_qui_se_lit_seule():
    noms = savais.radicaux("Rougegorge familier Erithacus rubecula")
    assert savais.se_lit_seule("Le rouge-gorge chante toute l'année sauf en été.", noms)
    assert savais.sujet("Le rouge-gorge chante toute l'année.", noms) == "m"
    assert savais.se_lit_seule("Il chante aussi la nuit.", noms, avant="m")  # la phrase d'avant parlait de lui
    assert not savais.se_lit_seule("Il chante aussi la nuit.", noms)  # en tête de paragraphe : qui, « il » ?
    assert not savais.se_lit_seule("Il l'émet depuis un perchoir.", noms, avant="m")  # « l' » : le chant, dit plus haut
    # « Le pic noir a une calotte rouge. Elle est plus grande chez le mâle. » : « Elle », c'est la calotte
    pic = savais.radicaux("Pic noir Dryocopus martius")
    assert savais.sujet("Le pic noir a une calotte rouge.", pic) == "m"
    assert not savais.se_lit_seule("Elle est plus grande chez le mâle.", pic, avant="m")
    assert savais.se_lit_seule("Elle niche dans les haies.", noms, avant="?")  # « L'espèce... » : l'un ou l'autre
    assert not savais.se_lit_seule("Ce dernier niche dans les haies.", noms)
    assert savais.se_lit_seule("Cette espèce niche dans les haies.", noms)
    assert savais.se_lit_seule("En hiver, le rouge-gorge chante la nuit.", noms)
    assert savais.se_lit_seule("Son chant porte loin.", noms, avant="f")
    assert not savais.se_lit_seule("Son chant porte loin.", noms)
    assert not savais.se_lit_seule("Le plus célèbre est le lululu qui donne son nom à l'espèce.", noms)
    assert not savais.se_lit_seule("Selon les auteurs, elle serait plus fréquente au nord.", noms)
    assert not savais.se_lit_seule("Le rouge-gorge " + "chante très souvent " * 12 + ".", noms)  # trop longue


def test_verification_mot_a_mot():
    src = "Le rouge-gorge chante toute l'année sauf en été."
    noms = ["Rougegorge familier", "Erithacus rubecula"]
    assert savais.fidele("Le rouge-gorge chante toute l'année, sauf en été.", src, noms) == ""
    assert savais.fidele("Le rouge-gorge chante toute l'année.", src, noms).startswith("une réserve de la source a disparu")
    assert savais.fidele("Le rouge-gorge chante 365 jours par an sauf en été.", src, noms) == "un chiffre absent de la source"
    assert savais.fidele("Selon Buffon, le rouge-gorge chante toute l'année sauf en été.", src, noms) == \
        "un nom propre absent de la source"
    assert savais.fidele("Le rouge-gorge chante toute l'année sauf en été, pour séduire les femelles des jardins.", src,
                         noms).startswith("des mots absents de la source")
    assert savais.fidele("Le rouge-gorge chante trois mois sauf en été.", src, noms) == "un nombre absent de la source"
    # un seul mot changé suffit à refuser (« aussi bon que le type » devenu « aussi bon que le cèpe »)
    assert savais.fidele("Le rouge-gorge chante toute l'année sauf en hiver.", src, noms) == \
        "des mots absents de la source (hiver)"


def test_anecdote_redite_et_relue():
    llm = FauxModele("CHOIX: 1\nANECDOTE: Le poète René Char a plusieurs fois évoqué le rouge-gorge, le gentil luthier "
                     "des campagnes")
    s, comment = savais.anecdote(planche(), Articles(), llm)
    assert comment == "redite" and s["texte"].endswith("luthier des campagnes.")
    assert s["section"] == "Culture" and s["url"] == URL + "#Culture"
    assert len(llm.demandes) == 2 and "Phrase" not in llm.demandes[1] and "A, la source" in llm.demandes[1]


def proposees():
    """Les phrases montrées au modèle : seulement celles qui se lisent seules."""
    return [x["texte"] for x in candidates() if x["seule"]][:savais.N_CANDIDATES]


def test_le_modele_ne_choisit_que_des_phrases_qui_se_lisent_seules():
    llm = FauxModele("CHOIX: 0")
    savais.anecdote(planche(), Articles(), llm)
    assert "Il chante aussi la nuit" in llm.demandes[0]  # « Il » repris de la phrase d'avant : c'est le rouge-gorge
    assert "Il suit souvent le jardinier" not in llm.demandes[0] and "Il l'émet" not in llm.demandes[0]


def test_reformulation_refusee_la_phrase_citee():
    e = planche()
    k = proposees().index("Le rouge-gorge chante toute l'année sauf en été.") + 1
    # la recopie perd « sauf en été » : le code la refuse, le modèle n'est même pas consulté pour la relire
    llm = FauxModele(f"CHOIX: {k}\nANECDOTE: Le rouge-gorge chante toute l'année, même la nuit.")
    s, comment = savais.anecdote(e, Articles(), llm)
    assert comment == "refusee" and s["texte"] == "Le rouge-gorge chante toute l'année sauf en été."
    assert len(llm.demandes) == 1 and e["savais_refus"]["pourquoi"].startswith("une réserve de la source a disparu")
    assert s["refus"] == e["savais_refus"]["pourquoi"] and e["savais_refus"]["redite"].endswith("même la nuit.")
    # la recopie passe le code, mais la relecture du modèle y voit un ajout
    e = planche()
    llm = FauxModele(f"CHOIX: {k}\nANECDOTE: Le rouge-gorge chante toute l'année sauf en été.",
                     "**Ajout** : B affirme une certitude\nVERDICT: INFIDÈLE")
    s, comment = savais.anecdote(e, Articles(), llm)
    assert comment == "refusee" and e["savais_refus"]["pourquoi"] == "ma relecture y voit un ajout (B affirme une certitude)"
    # une recopie inventée n'entre jamais au carnet : la phrase de l'article à sa place
    e = planche()
    llm = FauxModele(f"CHOIX: {k}\nANECDOTE: Le rouge-gorge suit le jardinier comme un chien fidèle.")
    s, comment = savais.anecdote(e, Articles(), llm)
    assert comment == "refusee" and "chien" not in s["texte"] and e["savais_refus"]["pourquoi"]


def test_rien_plutot_qu_une_anecdote_douteuse():
    assert savais.anecdote(planche(), Articles(), FauxModele("CHOIX: 0\nANECDOTE: aucune")) == (None, "aucune")
    assert savais.anecdote(planche(), Articles(), FauxModele("Je choisis la plus belle !")) == (None, "aucune")
    assert savais.anecdote(planche(), Articles(), FauxModele("CHOIX: 42\nANECDOTE: ...")) == (None, "aucune")
    assert savais.anecdote(planche(fiche={}), Articles(), FauxModele()) == (None, "sans_article")

    class SansPhraseSeule:  # que des phrases qui renvoient plus haut : rien à proposer au modèle, rien sur la planche
        def get(self, url):
            return [{"h2": "Comportement", "h3": "", "h4": "", "ancre": "", "texte":
                     "Il l'émet surtout depuis un perchoir bien dégagé. Ce dernier est souvent au bord du jardin."}]
    llm = FauxModele("CHOIX: 1\nANECDOTE: Le rouge-gorge chante depuis un perchoir.")
    assert savais.anecdote(planche(), SansPhraseSeule(), llm) == (None, "aucune") and llm.demandes == []


def test_sans_modele_la_regle_cite_la_phrase():
    s, comment = savais.anecdote(planche(), Articles(), None)
    assert comment == "citee" and s["texte"].startswith("Le poète René Char")


def test_bilan_et_journal_en_anglais(cl):
    b = {"especes": 5, "redite": 2, "citee": 0, "refusee": 1, "aucune": 1, "sans_article": 1}
    fr = savais.resume(b, "ministral-3:8b")
    assert fr == ("3 anecdotes pour 5 espèces ; 2 redites par ministral-3:8b puis relues contre la source ; 1 reformulation "
                  "refusée : la phrase source citée telle quelle ; 1 sans anecdote sûre ; 1 sans article")
    T = anglais.Traducteur(None, cl=cl)
    assert T.detail(fr) == ("3 anecdotes for 5 species; 2 reworded by ministral-3:8b, then checked against the source; "
                            "1 rewording refused: the source sentence quoted as it is; 1 without a reliable anecdote; "
                            "1 without an article")
    assert T.detail("reformulation refusée : une réserve de la source a disparu (sauf) ; je cite la phrase de l'article "
                    "telle quelle") == "rewording refused: a reservation of the source was dropped (sauf); I quote the " \
                                      "article's sentence as it is"
    assert T.titre("Je cherche un « Le savais-tu ? » pour chaque espèce") == "I look for a “Did you know?” for each species"
    assert T.gardes == 0


def test_article_garde_en_cache(monkeypatch, tmp_path):
    appels = []

    class Reponse:
        status_code, ok, text = 200, True, PAGE

    monkeypatch.setattr(requests, "get", lambda url, **kw: appels.append(url) or Reponse())
    a = savais.Articles(tmp_path, online=True)
    assert len(a.get(URL)) == 7 and len(a.get(URL + "#Culture")) == 7 and len(appels) == 1
    assert len(savais.Articles(tmp_path, online=False).get(URL)) == 7  # ensuite, hors ligne
    assert savais.Articles(tmp_path, online=False).get("https://fr.wikipedia.org/wiki/Upupa_epops") == []


@pytest.fixture(scope="module")
def carnet(tmp_path_factory):
    """La mini-balade, hors connexion et sans modèle, avec la fiche et l'article du pinson déjà dans le cache."""
    tmp = tmp_path_factory.mktemp("savais")
    balade, out, cache = copie_mini_balade(tmp / "balade"), tmp / "sortie", tmp / "cache"
    url = "https://fr.wikipedia.org/wiki/Fringilla_coelebs"
    (cache / "fiches").mkdir(parents=True)
    (cache / "fiches" / "Fringilla_coelebs.json").write_text(json.dumps(
        {"title": "Pinson des arbres", "url": url, "extract": "Le Pinson des arbres est un passereau de la famille des "
         "Fringillidae, très commun en Europe."}), encoding="utf-8")
    (cache / "articles").mkdir()
    (cache / "articles" / "Fringilla_coelebs.json").write_text(json.dumps({"url": url, "paragraphes": [
        {"h2": "Le pinson et l'homme", "h3": "", "h4": "", "ancre": "Le_pinson_et_l'homme",
         "texte": "En Belgique, des concours de chant de pinsons réunissent chaque année des milliers d'amateurs passionnés."}]}),
        encoding="utf-8")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(vision, "PhotoIdentifier", FauxBioclip)
        mp.setattr(birds, "BirdListener", FauxBirdnet)
        c = agent.run(str(balade), str(out), llm_spec="none", cache_dir=str(cache), online=False, poser=False,
                      peinture="opencv")
    return c, out


def test_dans_le_carnet(carnet):
    c, out = carnet
    pinson = next(e for e in c["entries"] if e["sci"] == "Fringilla coelebs")
    assert pinson["savais"]["texte"].startswith("En Belgique, des concours de chant de pinsons")
    assert pinson["savais"]["url"] == "https://fr.wikipedia.org/wiki/Fringilla_coelebs#Le_pinson_et_l'homme"
    assert [e.get("savais") for e in c["entries"] if e["sci"] != "Fringilla coelebs"] == [None, None, None]  # pas d'article
    etape = next(s for s in c["journal"] if s["title"] == "Je cherche un « Le savais-tu ? » pour chaque espèce")
    assert etape["detail"] == "1 anecdote pour 4 espèces ; 1 citée telle quelle, sans modèle ; 3 sans article"
    assert c["decisions"]["anecdotes"]["citee"] == 1
    rows = json.loads((out / "carnet.json").read_text(encoding="utf-8"))
    assert rows[1]["savais"].startswith("En Belgique") and rows[1]["savais_source"].endswith("#Le_pinson_et_l'homme")
    page = out / "carnet.html"
    render.render(c, str(page))
    p = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser").select("#planche-2 .savais")
    assert len(p) == 1 and p[0].b.text == "Le savais-tu ?" and "« En Belgique" in p[0].text
    assert p[0].a["href"].endswith("#Le_pinson_et_l'homme") and "Le pinson et l'homme" in p[0].text


def test_dans_le_carnet_anglais_et_le_pdf(carnet, tmp_path, monkeypatch):
    c = copy.deepcopy(carnet[0])
    anglais.manquants.clear()
    traduit = {"En Belgique, des concours de chant de pinsons réunissent chaque année des milliers d'amateurs passionnés.":
               "In Belgium, chaffinch singing contests bring together thousands of keen amateurs every year."}

    class Modele:
        kind, name = "ollama", "faux"

        def chat(self, system, user, max_tokens=0, temperature=0):
            return traduit.get(user.split("\n\n", 1)[1].split("\n\n(")[0], "")

    monkeypatch.setattr("carnet.llm.LLM", lambda spec, cache=None: Modele())
    c["en"] = anglais.traduire(c, "ollama:faux")
    x = next(e for e in c["en"]["entries"] if e["sci"] == "Fringilla coelebs")
    assert x["savais"]["texte"].startswith("In Belgium") and x["savais"]["url"].endswith("#Le_pinson_et_l'homme")
    page = tmp_path / "carnet.html"
    render.render(c, str(page))
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    en = soup.select('main[lang="en"] .savais')
    assert len(en) == 1 and en[0].b.text == "Did you know?" and "“In Belgium" in en[0].text and "French Wikipedia" in en[0].text
    assert anglais.manquants == set()
    pdf = tmp_path / "pdf.html"
    render.render(c, str(pdf), pdf=True)
    p = BeautifulSoup(pdf.read_text(encoding="utf-8"), "html.parser").select(".savais")
    assert len(p) == 1 and p[0].a is None and "Wikipédia" in p[0].text  # sur papier : la source, sans lien
