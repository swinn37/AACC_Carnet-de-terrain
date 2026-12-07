"""La copie à envoyer : un seul fichier, sans rien qui ne marche que chez son auteur, allégé s'il le faut."""
import base64
import io
import re
import shutil

import pytest
from bs4 import BeautifulSoup
from PIL import Image

from carnet import partage, render
from conftest import FONTAINEBLEAU
from test_rendu import carnet  # noqa: F401  (la même balade figée que pour la mise en page)

CHANT = FONTAINEBLEAU / "sons" / "REC_20230518_103112.mp3"


@pytest.fixture
def ecrit(carnet, tmp_path):  # noqa: F811
    """Un carnet comme l'agent l'écrit : avec sa collection et sa lecture à voix haute."""
    voix = shutil.copy(CHANT, tmp_path / "voix.mp3")  # ici, n'importe quel mp3 fait l'affaire
    carnet["collection"] = {"chiffre": 12, "texte": "espèces dans ta collection", "page": "ma-collection.html"}
    carnet["voix"] = {"couverture": voix, "mot": voix}
    carnet["voix_min"] = 4
    for e in carnet["entries"]:
        e["voix"] = voix
    out = tmp_path / "carnet.html"
    render.render(carnet, str(out))
    return out


def _page(path):
    return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")


def test_copie_prete_a_envoyer(ecrit):
    r = partage.partager(ecrit)
    assert r["nom"] == "Carnet de terrain - Forêt de Fontainebleau - 18 mai 2023.html"
    copie = ecrit.parent / r["nom"]
    page = _page(copie)
    # le lien vers « ma collection » n'existe que chez l'auteur : le compte reste, le lien part
    assert page.select_one("a.stat.col") is None
    assert " ".join(page.select_one("span.stat.col").get_text().split()) == "12 espèces dans sa collection"
    assert page.title.string == "Carnet de terrain · Forêt de Fontainebleau · jeudi 18 mai 2023"
    assert partage.infos(copie.read_text(encoding="utf-8")) == \
        {"titre": "Matin <des> huppes", "date": "Jeudi 18 mai 2023", "lieu": "Forêt de Fontainebleau"}
    # le carnet parle de son auteur à la troisième personne
    assert page.select_one(".local").get_text().startswith("Les photos et les enregistrements n'ont jamais quitté")
    assert "lu sur l'ordinateur du promeneur" in page.select_one(".ecouter").get_text()
    assert page.select_one("footer .envoi") is not None
    # tout est toujours dedans : aquarelles, chants, sonogrammes, voix, carte, polices
    avant = _page(ecrit)
    for quoi in (".plate img", ".song", "[data-voix]"):
        assert len(page.select(quoi)) == len(avant.select(quoi)) > 0
    assert page.select_one(".map-frame svg.carte") is not None
    html = copie.read_text(encoding="utf-8")
    assert not re.search(r'(src|href)="https?:', html) and "<link" not in html
    assert abs(r["octets"] - r["avant"]) < 2000  # la copie pèse le même poids : rien n'a été réencodé


def test_le_dossier_du_carnet_suffit(ecrit):
    assert partage.partager(ecrit.parent)["nom"].startswith("Carnet de terrain - ")
    with pytest.raises(SystemExit):
        partage.partager(ecrit.parent / "vide")


def test_sortie_choisie(ecrit, tmp_path):
    r = partage.partager(ecrit, tmp_path / "pour-lea.html")
    assert r["nom"] == "pour-lea.html" and (tmp_path / "pour-lea.html").is_file()
    dossier = tmp_path / "envois"
    dossier.mkdir()
    assert partage.partager(ecrit, dossier)["chemin"].startswith(str(dossier))


def test_sans_la_voix(ecrit):
    r = partage.partager(ecrit, avec_voix=False)
    page = _page(ecrit.parent / r["nom"])
    assert not page.select("[data-voix]") and not page.select(".ecouter") and not page.select(".lecteur")
    assert len(page.select(".song")) == 2  # les chants enregistrés, eux, restent intacts
    assert r["octets"] < r["avant"] * 0.75
    assert any("voix haute retiré" in n for n in r["notes"])


def test_allege_jusqua_la_taille_demandee(ecrit):
    plein = partage.partager(ecrit)["octets"]
    r = partage.partager(ecrit, ecrit.parent / "leger.html", max_mo=plein * 0.55 / 1e6)
    assert r["octets"] <= plein * 0.55
    assert r["notes"] and any("aquarelle" in n or "voix" in n for n in r["notes"])
    page = _page(ecrit.parent / "leger.html")
    assert len(page.select(".song")) == 2  # jamais les chants : ce sont les pièces du relevé
    img = page.select_one(".plate img")["src"]
    im = Image.open(io.BytesIO(base64.b64decode(img.split(",", 1)[1])))
    assert im.format == "WEBP" and im.mode == "RGBA" and max(im.size) <= 780  # toujours une aquarelle lisible


def test_taille_impossible_mais_fichier_quand_meme(ecrit):
    r = partage.partager(ecrit, ecrit.parent / "minuscule.html", max_mo=0.05)
    assert (ecrit.parent / "minuscule.html").is_file()
    assert any("pas pu descendre" in n for n in r["notes"])
    assert len(_page(ecrit.parent / "minuscule.html").select(".song")) == 2


def test_sans_ffmpeg(ecrit, monkeypatch):
    monkeypatch.setattr(partage, "_ffmpeg", lambda data, kbps: None)
    assert partage.voix_plus_sourde(ecrit.read_text(encoding="utf-8"), 32) == {}
    # sans ffmpeg, la voix ne s'allège pas : le dernier recours reste de ne pas l'envoyer
    r = partage.partager(ecrit, ecrit.parent / "sans-ffmpeg.html", max_mo=0.05)
    assert (ecrit.parent / "sans-ffmpeg.html").is_file()
    assert any("voix haute retiré" in n for n in r["notes"])
    # et quand la voix reste dans le carnet, il le dit
    monkeypatch.setattr(partage, "PALIERS", [(32, None)])
    r = partage.partager(ecrit, ecrit.parent / "sans-ffmpeg-2.html", max_mo=0.05)
    assert any("ffmpeg introuvable" in n for n in r["notes"])


def test_une_page_qui_nest_pas_un_carnet(tmp_path):
    (tmp_path / "carnet.html").write_text("<p>bonjour</p>", encoding="utf-8")
    r = partage.partager(tmp_path / "carnet.html")
    assert r["nom"] == "Carnet de terrain.html" and r["notes"] == []
    assert (tmp_path / r["nom"]).read_text(encoding="utf-8") == "<p>bonjour</p>"


def test_nom_de_fichier_lisible_partout():
    assert partage.nom_fichier({"lieu": "Saint-Jean/Mont", "date": "dimanche 1er juin 2025"}) == \
        "Carnet de terrain - Saint-Jean Mont - 1er juin 2025.html"
    assert partage.nom_fichier({"lieu": "", "date": ""}) == "Carnet de terrain.html"
    assert partage.mo(4_912_345) == "4,9 Mo" and partage.mo(31_400) == "31 ko"
