"""Le carnet lu à voix haute : ce que la voix dit (sans charger Pocket TTS ni Whisper) et le lecteur dans la page."""
import shutil
import sys

from bs4 import BeautifulSoup

from carnet import render, voix
from carnet.voix import dit, lettres, norm, phrases, proche
from test_rendu import CHANT, carnet  # noqa: F401  (même carnet figé que pour la mise en page)


def test_nombres_en_lettres():
    for n, attendu in ((0, "zéro"), (17, "dix-sept"), (21, "vingt et un"), (71, "soixante et onze"), (80, "quatre-vingts"),
                       (81, "quatre-vingt-un"), (99, "quatre-vingt-dix-neuf"), (100, "cent"), (200, "deux cents"),
                       (260, "deux cent soixante"), (2023, "deux mille vingt-trois"), (200000, "deux cent mille")):
        assert lettres(n) == attendu


def test_texte_dit_comme_il_se_prononce():
    # la voix lit mal les chiffres (« 18 mai 2023 » sort en bouillie) : tout est écrit en toutes lettres
    cas = {
        "Jeudi 18 mai 2023": "Jeudi dix-huit mai deux mille vingt-trois",
        "7 h 21 de balade, 18,8 km de sentiers": "sept heures vingt et un de balade, dix-huit virgule huit kilomètres de sentiers",
        "Numéro 3, 11 h 05, Mont Ussy": "Numéro trois, onze heures cinq, Mont-Ussy",  # graphie retenue à l'écoute
        "1 h 10 de balade, 21 espèces": "une heure dix de balade, vingt et une espèces",
        "à 15 h 00 près du phare": "à quinze heures près du phare",
        "BirdNET n'en est sûr qu'à 50 %.": "Beurd-Nète n'en est sûr qu'à cinquante pour cent.",
        "intervalles de 0,7 seconde, parmi 950 000 espèces": "intervalles de zéro virgule sept seconde, parmi neuf cent cinquante mille espèces",
        "des Scarabaeidae, des Pyrginae, des Geraniaceae": "des Scarabéidés, des Pyrginés, des Geraniacées",
        "« La Roche qui pleure »": "La Roche qui pleure",
    }
    for texte, attendu in cas.items():
        assert dit(texte) == attendu


def test_morceaux_et_comparaison():
    # une phrase trop courte, seule, est parfois avalée : elle part avec la suivante
    assert phrases("Ce que j'ai vu. Numéro 1, 10 h 24 : Aurore. Vue et photographiée.") == [
        "Ce que j'ai vu. Numéro 1, 10 h 24 : Aurore. Vue et photographiée."]
    assert norm("10 heures 24") == norm("10h24")  # Whisper écrit les heures en chiffres
    assert proche(norm("phare de la Gacholle"), norm("le phare de la Gachole, centaurée")) > 0.9
    assert proche(norm("Cochevis huppé"), norm("numéro dix, cochevis up")) < 0.85


def test_ce_que_dit_la_voix(carnet):  # noqa: F811
    p = voix.passages(carnet)
    assert list(p) == ["couverture", 1, 2, 4, 3, "mot"]  # l'ordre de la page : vus, puis seulement entendus
    texte, noms = p["couverture"]
    assert texte.startswith("Voici le carnet de terrain : Matin <des> huppes. Jeudi 18 mai 2023, Forêt de Fontainebleau.")
    assert "3,2 km de sentiers, 3 espèces vues et 2 entendues. J'ai entendu une huppe" in texte
    assert p[1][0].startswith("Ce que j'ai vu. Numéro 1, 10 h 24, Mare aux Fées : Sceau-de-Salomon odorant.")
    assert "Mare aux Fées" in p[1][1] and "Sceau-de-Salomon odorant" in p[1][1]
    assert p[2][0].endswith("Écoute son chant.") and not p[4][0].endswith("chant.")  # le vrai chant suit la voix
    assert p[3][0].startswith("Ce que j'ai entendu. Numéro 3, 11 h 05, Rocher Canon : Alouette lulu.")
    assert {"violette des chiens", "violette de Rivinius"} <= set(p[4][1])  # les autres espèces possibles, à bien dire aussi
    assert p["mot"][0] == "Le mot de ton carnet. Défi : retrouve l'alouette."


def test_planche_arretee_au_genre(carnet):  # noqa: F811
    e = carnet["entries"][3]  # Viola : l'agent s'arrête au genre et garde sa piste
    e.update(fr="Violette", piste="Viola canina", alternatives=["Viola canina", "Viola riviniana", "Viola pumila"],
             doute="Je m'arrête au genre : l'espèce n'est pas sûre. Sans doute violette des chiens (Viola canina), "
                   "peut-être violette de Rivinius (Viola riviniana) ou Viola pumila.")
    texte, noms = voix.passages(carnet)[4]
    # le latin entre parenthèses n'est pas lu ; celui qui reste seul est lu à la française
    assert texte.endswith("Sans doute violette des chiens, peut-être violette de Rivinius ou Viola pumila.")
    assert {"Violette", "violette des chiens", "violette de Rivinius", "Viola pumila"} <= set(noms)
    assert dit(texte, voix.latins(carnet)).endswith("ou Viola pumila.")
    assert voix.latin("Linum strictum") == "Linomme strictomme" and voix.latin("Dryocopus martius") == "Driocopusse martiusse"
    assert dit("le plus grand des pics, le Dryocopus martius.", {"Dryocopus martius"}) == "le plus grand des pics, le Driocopusse martiusse."


def test_comparaison_a_l_oreille():
    # Whisper écrit autrement un nom bien dit : ça ne compte pas comme une faute ; « huppé » lu « up », si
    assert voix.phon("Sceau-de-Salomon odorant") == voix.phon("saut de salomon au doran")
    assert proche(voix.phon("Pic épeiche"), voix.phon("numéro dix, pique et pêche")) >= 0.85
    assert proche(voix.phon("Cochevis huppé"), voix.phon("numéro dix, cochevis up")) < 0.85


def test_sans_pocket_tts(carnet, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setitem(sys.modules, "pocket_tts", None)
    assert voix.lire_carnet(carnet, tmp_path) is False
    assert "voix" not in carnet and len(carnet["journal"]) == 2


def test_lecteur_dans_la_page(carnet, tmp_path):  # noqa: F811
    mp3 = lambda nom: str(shutil.copy(CHANT, tmp_path / nom))
    carnet["voix"] = {"couverture": mp3("voix_couverture.mp3"), "mot": mp3("voix_mot.mp3")}
    carnet["voix_min"] = 2
    for e in carnet["entries"]:
        e["voix"] = mp3(f"voix_{e['n']}.mp3")
    render.render(carnet, str(tmp_path / "carnet.html"))
    page = BeautifulSoup((tmp_path / "carnet.html").read_text(encoding="utf-8"), "html.parser")
    assert "Écouter le carnet" in page.select_one("header.cover button.ecouter").get_text()
    lus = page.select("[data-voix]")
    assert [x.get("data-quoi") for x in lus] == ["Le récit de la balade", "1 · Sceau-de-Salomon odorant", "2 · Huppe fasciée",
                                                 "4 · Viola", "3 · Alouette lulu", "Le mot de ton carnet"]
    assert all(x["data-voix"].startswith("data:audio/mpeg;base64,") for x in lus)
    assert page.select_one(".lecteur").has_attr("hidden") and len(page.select(".lecteur button")) == 3
    assert len(page.select(".song")) == 2  # les vrais chants restent là
    # à imprimer : ni voix ni bouton
    render.render(carnet, str(tmp_path / "imprimer.html"), pdf=True)
    imp = BeautifulSoup((tmp_path / "imprimer.html").read_text(encoding="utf-8"), "html.parser")
    assert not imp.select("[data-voix]") and not imp.select(".ecouter, .lecteur")


def test_page_sans_voix(carnet, tmp_path):  # noqa: F811
    render.render(carnet, str(tmp_path / "carnet.html"))
    page = BeautifulSoup((tmp_path / "carnet.html").read_text(encoding="utf-8"), "html.parser")
    assert not page.select("[data-voix]") and not page.select(".ecouter, .lecteur")


def test_la_voix_tourne_dans_des_processus_neufs():
    """Sous Linux, un processus copié (fork) d'un parent qui a déjà fait tourner torch et Whisper peut rester bloqué
    pour toujours en chargeant Pocket TTS : la voix part dans des processus neufs (spawn), comme sous Windows."""
    lecteur = voix.Lecteur(essais=1)  # sans Whisper ; aucun processus n'est lancé avant la première phrase
    try:
        assert lecteur.pool._mp_context.get_start_method() == "spawn"
    finally:
        lecteur.pool.shutdown()
