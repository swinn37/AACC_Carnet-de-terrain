"""Mise en page du carnet sur des données figées : page HTML autonome, version à imprimer, PDF A4."""
import re
import shutil

import numpy as np
import pytest
from bs4 import BeautifulSoup
from PIL import Image

from carnet import render
from carnet.ingest import Media
from conftest import FONTAINEBLEAU

CHANT = FONTAINEBLEAU / "sons" / "REC_20230518_103112.mp3"


def _planche(path, colour):
    a = np.zeros((60, 80, 4), np.uint8)
    a[..., :3] = colour
    a[10:50, 10:70, 3] = 255
    Image.fromarray(a, "RGBA").save(path)
    return str(path)


@pytest.fixture
def carnet(tmp_path):
    chant = shutil.copy(CHANT, tmp_path / "chant_02.mp3")
    sono = tmp_path / "sonogramme_02.png"
    Image.new("RGBA", (90, 20), (52, 38, 30, 120)).save(sono)
    bird = {"detections": [{"media": Media("son", CHANT, None), "start": 7.5, "end": 10.5, "conf": 0.9}]}
    entries = [
        {"n": 1, "time": "10 h 24", "near": "Mare aux Fées", "fr": "Sceau-de-Salomon odorant", "sci": "Polygonatum odoratum",
         "rank": "espèce", "kind": "photo", "group": "Plante", "confidence": "sûr", "how": "BioCLIP 2, score 0,91",
         "note": "Ses fleurs pendent <b>sous</b> la tige.", "image": _planche(tmp_path / "planche_01.webp", (90, 140, 60))},
        {"n": 2, "time": "10 h 31", "near": None, "fr": "Huppe fasciée", "sci": "Upupa epops", "rank": "espèce",
         "kind": "photo+son", "group": "Oiseau", "confidence": "probable", "how": "BioCLIP 2 ; BirdNET, confiance 90 %",
         "note": "Elle dresse sa crête.", "image": _planche(tmp_path / "planche_02.webp", (180, 120, 60)),
         "audio": str(chant), "sonogram": str(sono), "bird": bird},
        {"n": 3, "time": "11 h 05", "near": "Rocher Canon", "fr": "Alouette lulu", "sci": "Lullula arborea", "rank": "espèce",
         "kind": "son", "group": "Oiseau", "confidence": "à confirmer", "how": "BirdNET, confiance 31 %",
         "note": "Entendue, son chant a été enregistré à 11 h 05.", "doute": "À confirmer : BirdNET n'en est sûr qu'à 31 %.",
         "audio": str(chant), "sonogram": str(sono), "bird": bird,
         "image": _planche(tmp_path / "portrait_03.webp", (120, 100, 80)), "image_credit": "Portrait d'après (c) quelqu'un, CC BY"},
        {"n": 4, "time": "12 h 14", "near": None, "fr": "Viola", "sci": "Viola", "rank": "genre", "kind": "photo",
         "group": "Plante", "confidence": "à confirmer", "how": "BioCLIP 2, score 0,41", "note": "Vue et photographiée à 12 h 14.",
         "doute": "À confirmer : ce pourrait aussi être violette des chiens ou violette de Rivinius.",
         "image": _planche(tmp_path / "planche_04.webp", (120, 80, 160))},
    ]
    svg = ('<svg class="carte" viewBox="0 0 1100 733" xmlns="http://www.w3.org/2000/svg">'
           '<rect width="1100" height="733" fill="#cfe0b0"/><path d="M100,600 L900,120" stroke="#a3333d" stroke-width="6"/></svg>')
    return {"titre": "Matin <des> huppes", "recit": "J'ai entendu une huppe à 10 h 31.", "mot": "Défi : retrouve l'alouette.",
            "lieu": "Forêt de Fontainebleau", "date": "jeudi 18 mai 2023", "debut": "10 h 24", "fin": "12 h 14",
            "duree": "1 h 50", "km": 3.24, "n_photo": 3, "n_son": 2, "entries": entries,
            "carte": {"svg": svg, "km": 3.24, "width": 1100, "height": 733},
            "journal": [{"title": "Je lis ta balade", "detail": "4 photos", "tool": "EXIF", "seconds": 0.4},
                        {"title": "Je me relis", "detail": "1 phrase retirée", "tool": "garde-fou anti-invention", "seconds": 0.0}],
            "modeles": {"oiseaux": "BirdNET 2.4", "photos": "BioCLIP 2", "texte": "ministral-3:8b"}}


def _page(path):
    return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")


def test_page_html(carnet, tmp_path):
    out = tmp_path / "carnet.html"
    render.render(carnet, str(out), credits_html="Photos : <a href='https://www.inaturalist.org'>iNaturalist</a>")
    page = _page(out)
    assert page.title.string == "Carnet de terrain · jeudi 18 mai 2023"
    assert page.h1.get_text() == "Matin <des> huppes"  # échappé, pas une balise
    assert "Jeudi 18 mai 2023 · Forêt de Fontainebleau" in page.select_one(".sub").get_text()
    assert "3,2 km" in page.select_one(".stats").get_text()
    plates = page.select("article.plate")
    assert len(plates) == 4 and len(page.select("article.plate.son")) == 1  # 3 vus, 1 seulement entendu
    assert [p.select_one(".num").get_text() for p in plates] == ["1", "2", "4", "3"]
    assert [p.select_one(".conf")["class"][1] for p in plates] == ["sur", "probable", "aconfirmer", "aconfirmer"]
    assert plates[0].select_one(".note").get_text() == "Ses fleurs pendent <b>sous</b> la tige."  # texte du modèle échappé
    assert "(genre)" in plates[2].select_one(".latin").get_text()
    assert page.select_one(".plate.son .doute").get_text().startswith("À confirmer : BirdNET")
    assert page.select_one(".plate.son .credit").get_text().startswith("Portrait d'après")
    songs = page.select(".song")
    assert len(songs) == 2 and all(s["data-src"].startswith("data:audio/mpeg;base64,") for s in songs)
    assert page.select_one(".plate img")["src"].startswith("data:image/webp;base64,")
    assert page.select_one(".map-frame svg.carte") is not None
    assert page.select_one(".revivre") is None  # une carte d'avant le film : pas de bouton
    assert [li.select_one(".t").get_text() for li in page.select(".journal li")] == ["Je lis ta balade", "Je me relis"]
    assert page.select_one("#decisions") is None and page.select_one(".stat.agent") is None  # carnet d'avant le tableau de bord
    assert page.select_one(".credits a")["href"] == "https://www.inaturalist.org"
    assert "Défi : retrouve l'alouette." in page.get_text()
    # une seule page, sans rien à charger ailleurs : elle se lit hors connexion et s'envoie telle quelle
    html = out.read_text(encoding="utf-8")
    assert not re.search(r'(src|href)="https?:', html.replace('href="https://www.inaturalist.org"', ""))
    assert not re.search(r"url\(['\"]?https?:", html)
    assert "<link" not in html


def test_version_a_imprimer(carnet, tmp_path):
    out = tmp_path / "imprimer.html"
    render.render(carnet, str(out), pdf=True, url_sons="https://exemple.org/sons/", carte_img="data:image/jpeg;base64,AAAA")
    page = _page(out)
    # images en JPEG fondues sur la couleur du papier : Chrome les recopie telles quelles dans le PDF
    assert all(img["src"].startswith("data:image/jpeg;base64,") for img in page.select(".plate img:not([alt^=Sonogramme])"))
    assert len(page.select(".vignettes img")) == 3  # couverture illustrée
    rows = page.select("table tbody tr")
    assert [r.select("td")[3].get_text() for r in rows] == ["vu", "vu et entendu", "entendu", "vu"]
    assert page.select_one("img.carte-img")["src"] == "data:image/jpeg;base64,AAAA"
    qrs = page.select(".qr svg")
    assert len(qrs) == 2  # un QR code par chant
    assert "QR code" in page.select_one(".plate.son").find_parent("section").h2.get_text()


def test_balade_rejouee_sur_la_carte(carnet, tmp_path):
    # une carte qui sait se rejouer (data-film, écrit par mapping.py) : un bouton sous la carte, l'heure et la
    # dernière observation par-dessus pendant le film ; le script tient dans la page, rien à charger
    carnet["carte"]["svg"] = carnet["carte"]["svg"].replace(
        '<svg class="carte"', '<svg class="carte" data-film="[[0,0,37440],[1,1,44040]]"').replace(
        '<path d="M100', '<g class="trajet"><path d="M100').replace("</svg>", "</g></svg>")
    out = tmp_path / "carnet.html"
    render.render(carnet, str(out))
    page = _page(out)
    assert page.select_one(".legend button.revivre").get_text() == "▶ Revivre la balade"
    assert page.select_one(".map-frame .pile svg.carte[data-film]") is not None
    assert page.select_one(".map-frame .direct")["aria-live"] == "polite" and page.select_one(".direct").has_attr("hidden")
    assert any("svg.carte[data-film]" in (s.string or "") for s in page.select("script"))
    # à l'impression, la carte reste la carte du carnet
    imprime = tmp_path / "imprimer.html"
    render.render(carnet, str(imprime), pdf=True, carte_img="data:image/jpeg;base64,AAAA")
    html = imprime.read_text(encoding="utf-8")
    assert "revivre" not in html.split("</style>")[-1] and 'class="direct"' not in html and "data-film" not in html


def test_qr_code_vers_le_bon_passage(carnet, tmp_path, monkeypatch):
    urls = []
    monkeypatch.setattr(render, "qr_svg", lambda url: urls.append(url) or "<svg></svg>")
    render.render(carnet, str(tmp_path / "p.html"), pdf=True, url_sons="https://exemple.org/mes sons/")
    assert urls[0] == "https://exemple.org/mes sons/REC_20230518_103112.mp3#t=6"  # une seconde avant le chant
    render.render(carnet, str(tmp_path / "q.html"), pdf=True)  # sans adresse en ligne : pas de QR code
    assert len(urls) == 2


def test_types_des_fichiers_embarques(tmp_path, monkeypatch):
    # sous Windows, mimetypes lit le registre : il peut répondre audio/mp3, ou rien pour .webp
    monkeypatch.setattr("mimetypes.guess_type", lambda name, strict=True: ("audio/mp3" if name.endswith(".mp3") else None, None))
    for name, mime in (("a.mp3", "audio/mpeg"), ("a.webp", "image/webp"), ("a.png", "image/png"), ("a.JPG", "image/jpeg"),
                       ("a.woff2", "font/woff2"), ("a.bin", "application/octet-stream")):
        (tmp_path / name).write_bytes(b"x")
        assert render.datauri(tmp_path / name).startswith(f"data:{mime};base64,")


def test_qr_code_lisible():
    svg = render.qr_svg("https://exemple.org/sons/a.mp3#t=6")
    assert svg.startswith("<svg") and "<path" in svg


def test_pdf_a4(carnet, tmp_path):
    if not render.chromium():
        pytest.skip("ni Edge, ni Chrome, ni Chromium sur cette machine")
    pdf = render.to_pdf(carnet, str(tmp_path / "carnet.pdf"))
    assert pdf and pdf.endswith("carnet.pdf")
    data = (tmp_path / "carnet.pdf").read_bytes()
    assert data.startswith(b"%PDF")
    pages = len(re.findall(rb"/Type\s*/Page[^s]", data))
    assert pages >= 4  # couverture, carte, relevé, planches, journal
    box = re.search(rb"/MediaBox\s*\[\s*0 0 ([\d.]+) ([\d.]+)\s*\]", data)
    assert box and abs(float(box[1]) - 595) < 2 and abs(float(box[2]) - 842) < 2  # A4 portrait (en points)


def test_pdf_sans_navigateur(carnet, tmp_path, monkeypatch):
    monkeypatch.setattr(render, "chromium", lambda: None)
    assert render.to_pdf(carnet, str(tmp_path / "carnet.pdf")) is None
