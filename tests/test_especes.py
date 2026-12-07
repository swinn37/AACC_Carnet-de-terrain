"""Données hors-ligne de la reconnaissance : liste des espèces de France, anciens noms, filtres lieu et saison."""
import datetime as dt

import pytest

from carnet import birds, checklist

CAMARGUE, LORRAINE, ALSACE, FONTAINEBLEAU = (43.45, 4.58), (48.7, 6.2), (48.6, 7.7), (48.4, 2.7)


def test_liste_des_especes(cl):
    assert len(cl.species) > 25_000
    assert cl.get("Upupa epops")["fr"] == "Huppe fasciée"
    assert cl.get("upupa EPOPS")["sci"] == "Upupa epops"  # majuscules indifférentes
    assert cl.get("Upupa africana") is None and cl.french("Upupa africana") == ""  # pas en France
    assert cl.has_genus("Viola") and not cl.has_genus("Apteryx")  # pas de kiwi en France


def test_anciens_noms_menent_au_nom_actuel(cl):
    # BirdNET et BioCLIP emploient encore d'anciens noms
    assert cl.get("Corvus monedula")["sci"] == "Coloeus monedula"
    assert cl.get("Troglodytes troglodytes")["fr"] == cl.get("Nannus troglodytes")["fr"]
    assert cl.get("Sylvia conspicillata")["sci"] == "Curruca conspicillata"


def test_grille_autour_de_la_balade():
    cells = checklist.around(43.5, 4.6)
    assert len(set(cells)) == 9 and checklist.cell_of(43.5, 4.6) in cells
    assert checklist.cell_of(43.5, 4.6) == "43/3"
    assert checklist.cell_of(-0.5, -0.1) == "-1/-1"  # floor, pas troncature


def test_lieu_une_mouette_mediterraneenne(cl):
    # une mouette mélanocéphale en Camargue en mai, pas en Lorraine en janvier
    assert cl.prior("Ichthyaetus melanocephalus", *CAMARGUE, 5) > 10 * cl.prior("Ichthyaetus melanocephalus", *LORRAINE, 1)


def test_lieu_deux_hesperies_echangent_leur_place(cl):
    # l'hespérie du Sud et celle du Nord échangent leur place entre la Provence et l'Alsace
    sud = cl.prior("Pyrgus malvoides", *CAMARGUE, 6) / cl.prior("Pyrgus malvae", *CAMARGUE, 6)
    nord = cl.prior("Pyrgus malvoides", *ALSACE, 6) / cl.prior("Pyrgus malvae", *ALSACE, 6)
    assert sud > 1 > nord


def test_saison_l_aurore_vole_au_printemps(cl):
    assert cl.prior("Anthocharis cardamines", *FONTAINEBLEAU, 4) > 20 * cl.prior("Anthocharis cardamines", *FONTAINEBLEAU, 12)


def test_prior_sans_lieu_ni_saison(cl):
    p = cl.prior("Turdus merula")
    assert 0 < p < 1
    assert cl.prior("Turdus merula", month=5) != p  # la saison seule compte aussi


@pytest.mark.parametrize("sci, attendu", [
    ("Ichthyaetus melanocephalus", True),  # rare pour BirdNET, mais bien vue en Camargue en mai : gardée
    ("Upupa epops", True),
    ("Larus smithsonianus", False),  # goéland d'Amérique égaré : écarté
    ("Phylloscopus inornatus", False),  # de passage en automne, pas en mai
    ("Setophaga petechia", False),  # absente de la liste de France
])
def test_chant_plausible_en_camargue_en_mai(cl, sci, attendu):
    assert birds.plausible(cl, sci, *CAMARGUE, dt.date(2026, 5, 24)) is attendu
