"""Outils communs aux tests : photos de test avec EXIF, balade de démonstration, liste des espèces."""
from __future__ import annotations

import pathlib
import shutil

import numpy as np
import piexif
import pytest
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
FONTAINEBLEAU = ROOT / "demo" / "balade-fontainebleau"
CAMARGUE = ROOT / "demo" / "balade-camargue"


def _dms(v: float) -> tuple:
    v = abs(v)
    d = int(v)
    m = int((v - d) * 60)
    s = round(((v - d) * 60 - m) * 60 * 100)
    return ((d, 1), (m, 1), (s, 100))


def write_photo(path, when: str | None = "2024:06:01 08:15:30", offset: str | None = "+02:00",
                lat: float | None = None, lon: float | None = None, size=(64, 48), colour=(90, 140, 60)) -> pathlib.Path:
    """Un JPEG comme celui d'un téléphone : heure de prise de vue, décalage horaire et position GPS dans l'EXIF."""
    path = pathlib.Path(path)
    exif = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}}
    if when:
        exif["Exif"][piexif.ExifIFD.DateTimeOriginal] = when.encode()
    if offset:
        exif["Exif"][36881] = offset.encode()  # OffsetTimeOriginal
    if lat is not None:
        exif["GPS"] = {piexif.GPSIFD.GPSLatitudeRef: b"N" if lat >= 0 else b"S", piexif.GPSIFD.GPSLatitude: _dms(lat),
                       piexif.GPSIFD.GPSLongitudeRef: b"E" if lon >= 0 else b"W", piexif.GPSIFD.GPSLongitude: _dms(lon)}
    img = Image.fromarray(np.full((size[1], size[0], 3), colour, np.uint8))
    img.save(path, "JPEG", exif=piexif.dump(exif))
    return path


@pytest.fixture(scope="session")
def cl():
    from carnet import checklist
    return checklist.load()


def copie_mini_balade(d: pathlib.Path) -> pathlib.Path:
    """Trois photos et deux enregistrements de la vraie balade de Fontainebleau, copiés à part."""
    (d / "photos").mkdir(parents=True)
    (d / "sons").mkdir()
    for name in ("IMG_20230518_102414.jpg", "IMG_20230518_111051.jpg", "IMG_20230518_122126.jpg"):
        shutil.copy(FONTAINEBLEAU / "photos" / name, d / "photos" / name)
    for name in ("REC_20230518_103112.mp3", "REC_20230518_121405.mp3"):
        shutil.copy(FONTAINEBLEAU / "sons" / name, d / "sons" / name)
    return d
