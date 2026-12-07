"""Ce que l'agent écrit lui-même et ce qu'il vérifie dans les textes du modèle : garde-fou des chiffres,
nettoyage, heures et dates en français, étiquette de chaque planche."""
import datetime as dt

import pytest

from carnet import agent

FAITS = ("Observation n°3 : Huppe fasciée (Upupa epops), oiseau, entendue à 10 h 31.\n"
         "Fiche encyclopédique : « La huppe mesure 25 à 29 cm et pèse de 47 à 89 g ; envergure 1,2 fois sa longueur. »")


def test_garde_fou_garde_les_chiffres_des_faits():
    texte = "La huppe mesure de 25 à 29 cm. Elle pèse au plus 89 g."
    assert agent.guard(texte, FAITS) == (texte, 0)


def test_garde_fou_retire_une_phrase_au_chiffre_invente():
    texte = "La huppe mesure de 25 à 29 cm. Elle vit 12 ans ! Son envergure fait 1,2 fois sa longueur."
    propre, retirees = agent.guard(texte, FAITS)
    assert retirees == 1
    assert propre == "La huppe mesure de 25 à 29 cm. Son envergure fait 1,2 fois sa longueur."


def test_garde_fou_un_seul_chiffre_faux_suffit():
    # 25 est dans les faits, 30 non : toute la phrase part
    assert agent.guard("Elle mesure entre 25 et 30 cm.", FAITS) == ("", 1)


def test_garde_fou_texte_sans_chiffre_ou_vide():
    assert agent.guard("Son cri est un « oup-oup-oup » sourd.", FAITS) == ("Son cri est un « oup-oup-oup » sourd.", 0)
    assert agent.guard("", FAITS) == ("", 0)


def test_garde_fou_plusieurs_lignes():
    propre, retirees = agent.guard("Vue à 10 h 31.\nElle a 6 petits.\nRetour au nid.", FAITS)
    assert (propre, retirees) == ("Vue à 10 h 31. Retour au nid.", 1)


@pytest.mark.parametrize("brut, propre", [
    ("**La huppe** porte une _crête_ érectile.", "La huppe porte une crête érectile."),
    ("Note : la huppe porte une crête.", "la huppe porte une crête."),
    ("« La huppe porte une crête. »", "La huppe porte une crête."),
    ("Premier paragraphe.\n\nSecond paragraphe.", "Premier paragraphe. Second paragraphe."),
    ("# Observation - la huppe", "la huppe"),
])
def test_nettoyage_des_textes_du_modele(brut, propre):
    assert agent.clean(brut) == propre


@pytest.mark.parametrize("h, m, attendu", [(10, 31, "10 h 31"), (9, 5, "9 h 05"), (0, 40, "0 h 40"), (23, 0, "23 h 00")])
def test_heure_en_francais(h, m, attendu):
    assert agent.hhmm(dt.datetime(2026, 5, 24, h, m)) == attendu


def test_date_en_francais():
    assert agent.date_fr(dt.datetime(2023, 5, 18)) == "jeudi 18 mai 2023"
    assert agent.date_fr(dt.datetime(2026, 12, 6)) == "dimanche 6 décembre 2026"


@pytest.mark.parametrize("taxo, attendu", [
    ({"group": "Animalia", "class": "Aves", "order": "Bucerotiformes"}, "Oiseau"),
    ({"group": "Animalia", "class": "Insecta", "order": "Lepidoptera"}, "Papillon"),
    ({"group": "Animalia", "class": "Insecta", "order": "Coleoptera"}, "Coléoptère"),
    ({"group": "Animalia", "class": "Insecta", "order": "Odonata"}, "Insecte"),
    ({"group": "Animalia", "class": "Arachnida", "order": "Araneae"}, "Araignée"),
    ({"group": "Animalia", "class": "Malacostraca", "order": "Decapoda"}, "Crustacé"),
    ({"group": "Fungi", "class": "Agaricomycetes", "order": "Agaricales"}, "Champignon"),
    ({"group": "Plantae", "class": "Pinopsida", "order": "Pinales"}, "Conifère"),
    ({"group": "Plantae", "class": "Polypodiopsida", "order": "Polypodiales"}, "Fougère"),
    ({"group": "Plantae", "class": "Magnoliopsida", "order": "Ranunculales"}, "Plante"),
    ({"group": "Animalia", "class": "Mammalia", "order": "Rodentia"}, "Être vivant"),
    ({}, "Être vivant"),
])
def test_etiquette_de_la_planche(taxo, attendu):
    assert agent.group_label(taxo) == attendu


def test_journal_de_l_agent(capsys):
    j = agent.Journal()
    j.log("J'écoute les enregistrements", "2 espèces", "BirdNET 2.4")
    j.log("Je me relis", "0 phrase retirée")
    assert [s["title"] for s in j.steps] == ["J'écoute les enregistrements", "Je me relis"]
    assert j.steps[0]["tool"] == "BirdNET 2.4" and j.steps[1]["tool"] == ""
    assert all(s["seconds"] >= 0 for s in j.steps)
    assert "[BirdNET 2.4]" in capsys.readouterr().out
