"""Fiches de l'encyclopédie et portraits de référence : lecture d'une page Wikipédia (simulée, sans réseau),
homonymes écartés, cache hors-ligne."""
import json

import pytest
import requests

from carnet.fiches import Encyclopedia
from carnet.refs import Portraits

PAGE = """<html><body><h1 id="firstHeading">Huppe fasciée</h1>
<div class="mw-parser-output"><section>
<p class="noexcerpt">Pour les articles homonymes, voir Huppe.</p>
<p>Court.</p>
<p>La <b>Huppe fasciée</b> ( <i>Upupa epops</i> ) est une espèce d' oiseaux de la famille des Upupidae<sup>[1]</sup> ,
 reconnaissable à sa crête érectile<style>.x{}</style> .</p>
<p>Elle se nourrit surtout d' insectes qu'elle cherche au sol avec son long bec fin et arqué.</p>
</section><section><p>Section suivante, hors de l'introduction et assez longue pour compter.</p></section></div>
</body></html>"""


class Reponse:
    def __init__(self, status, text="", url=""):
        self.status_code, self.text, self.url = status, text, url
        self.ok = status < 400


@pytest.fixture
def wikipedia(monkeypatch):
    pages, calls = {}, []

    def get(url, headers=None, timeout=None, **kw):
        calls.append(url)
        title = url.rsplit("/", 1)[1]
        if title in pages:
            status, text = pages[title]
            return Reponse(status, text, url)
        return Reponse(404)
    monkeypatch.setattr(requests, "get", get)
    return pages, calls


def test_introduction_de_l_article(wikipedia, tmp_path):
    pages, calls = wikipedia
    pages["Upupa_epops"] = (200, PAGE)
    d = Encyclopedia(tmp_path).get("Upupa epops")
    assert d["title"] == "Huppe fasciée"
    assert d["url"] == "https://fr.wikipedia.org/wiki/Upupa_epops"
    assert d["extract"].startswith("La Huppe fasciée (Upupa epops) est une espèce d'oiseaux de la famille des Upupidae,")
    assert "[1]" not in d["extract"] and ".x{}" not in d["extract"]  # ni renvois ni style
    assert "homonymes" not in d["extract"] and "Court." not in d["extract"] and "Section suivante" not in d["extract"]
    assert "d'insectes" in d["extract"]
    # gardée sur le disque : la fois suivante, sans connexion
    assert json.loads((tmp_path / "fiches" / "Upupa_epops.json").read_text(encoding="utf-8"))["title"] == "Huppe fasciée"
    hors_ligne = Encyclopedia(tmp_path, online=False).get("Upupa epops")
    assert hors_ligne["extract"] == d["extract"] and len(calls) == 1


def test_page_absente_ou_serveur_en_panne(wikipedia, tmp_path):
    pages, calls = wikipedia
    pages["Viola_canina"] = (429, "")
    enc = Encyclopedia(tmp_path)
    assert enc.get("Espece inconnue")["extract"] == ""
    assert (tmp_path / "fiches" / "Espece_inconnue.json").exists()  # 404 : définitif, gardé en cache
    assert enc.get("Viola canina")["extract"] == ""
    assert not (tmp_path / "fiches" / "Viola_canina.json").exists()  # 429 : on réessaiera la prochaine fois


def test_sans_connexion(monkeypatch, tmp_path):
    def get(*a, **kw):
        raise requests.ConnectionError("pas de réseau")
    monkeypatch.setattr(requests, "get", get)
    assert Encyclopedia(tmp_path).get("Upupa epops") == {"title": "", "extract": "", "url": ""}
    assert Encyclopedia(tmp_path, online=False).get("Upupa epops")["extract"] == ""


def test_homonyme_ecarte(tmp_path):
    enc = Encyclopedia(tmp_path, online=False)
    for nom, extrait in (("Viola", "Viola est un instrument de musique à cordes frottées, plus grave que le violon."),
                         ("Viola (genre)", "Viola est un genre de plantes de la famille des Violacées, les violettes.")):
        (tmp_path / "fiches" / (nom.replace(" ", "_") + ".json")).write_text(
            json.dumps({"title": nom, "extract": extrait, "url": ""}), encoding="utf-8")
    assert enc.lookup(["Viola (plante)", "Viola", "Viola (genre)"])["title"] == "Viola (genre)"
    assert enc.lookup(["Viola"])["extract"] == ""


def test_apostrophes_reparees_dans_le_cache(tmp_path):
    enc = Encyclopedia(tmp_path, online=False)
    (tmp_path / "fiches" / "Upupa_epops.json").write_text(
        json.dumps({"title": "Huppe", "extract": "Une espèce d' oiseaux l’ espèce", "url": ""}), encoding="utf-8")
    assert enc.get("Upupa epops")["extract"] == "Une espèce d'oiseaux l’espèce"


def test_portraits_hors_ligne(tmp_path):
    p = Portraits(tmp_path, online=False)
    assert p.get("Upupa epops") is None
    (tmp_path / "portraits" / "Upupa_epops.json").write_text(
        json.dumps({"photo": "huppe.jpg", "credit": "(c) quelqu'un, CC BY", "license": "cc-by"}), encoding="utf-8")
    (tmp_path / "portraits" / "Lullula_arborea.json").write_text("{}", encoding="utf-8")  # cherché, rien de libre
    assert p.get("Upupa epops")["credit"] == "(c) quelqu'un, CC BY"
    assert p.get("Lullula arborea") is None
