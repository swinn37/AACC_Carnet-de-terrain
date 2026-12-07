"""Lecture d'une balade : heure et position GPS des photos (EXIF), heure des enregistrements, trace GPX."""
import datetime as dt
import os

import pytest

from carnet import ingest
from conftest import FONTAINEBLEAU, write_photo

PARIS_ETE = dt.timezone(dt.timedelta(hours=2))


def test_photo_heure_et_gps(tmp_path):
    m = ingest.read_photo(write_photo(tmp_path / "a.jpg", "2024:06:01 08:15:30", "+02:00", lat=43.5, lon=4.6))
    assert m.kind == "photo"
    assert m.time == dt.datetime(2024, 6, 1, 8, 15, 30, tzinfo=PARIS_ETE)
    assert m.lat == pytest.approx(43.5, abs=1e-5) and m.lon == pytest.approx(4.6, abs=1e-5)


def test_photo_hemispheres_sud_et_ouest(tmp_path):
    m = ingest.read_photo(write_photo(tmp_path / "b.jpg", lat=-17.535, lon=-149.5696))  # Papeete
    assert m.lat == pytest.approx(-17.535, abs=1e-5) and m.lon == pytest.approx(-149.5696, abs=1e-5)


def test_photo_sans_decalage_horaire_prend_le_fuseau_local(tmp_path):
    m = ingest.read_photo(write_photo(tmp_path / "c.jpg", "2024:06:01 08:15:30", offset=None))
    assert m.time.tzinfo is not None
    assert (m.time.hour, m.time.minute) == (8, 15)
    assert m.lat is None and m.lon is None


def test_photo_sans_exif_prend_la_date_du_fichier(tmp_path):
    p = write_photo(tmp_path / "d.jpg", when=None, offset=None)
    t = dt.datetime(2023, 5, 18, 9, 30, tzinfo=dt.timezone.utc)
    os.utime(p, (t.timestamp(), t.timestamp()))
    assert ingest.read_photo(p).time == t


@pytest.mark.parametrize("nom, attendu", [
    ("REC_20230518_103112.mp3", (2023, 5, 18, 10, 31, 12)),
    ("2026-05-24 13-50-20.m4a", (2026, 5, 24, 13, 50, 20)),
    ("Enregistrement 20260524T075901.wav", (2026, 5, 24, 7, 59, 1)),
])
def test_heure_d_un_enregistrement_lue_dans_son_nom(tmp_path, nom, attendu):
    p = tmp_path / nom
    p.write_bytes(b"")
    assert ingest.read_sound(p, PARIS_ETE).time == dt.datetime(*attendu, tzinfo=PARIS_ETE)


def test_enregistrement_sans_heure_dans_le_nom(tmp_path):
    p = tmp_path / "chant.mp3"
    p.write_bytes(b"")
    t = dt.datetime(2023, 5, 18, 7, 0, tzinfo=PARIS_ETE)
    os.utime(p, (t.timestamp(), t.timestamp()))
    assert ingest.read_sound(p, PARIS_ETE).time == t


def test_position_des_sons_interpolee_entre_les_photos(tmp_path):
    write_photo(tmp_path / "1.jpg", "2024:06:01 10:00:00", "+02:00", lat=48.0, lon=2.0)
    write_photo(tmp_path / "2.jpg", "2024:06:01 11:00:00", "+02:00", lat=48.1, lon=2.2)
    (tmp_path / "REC_20240601_103000.mp3").write_bytes(b"")  # à mi-chemin
    (tmp_path / "REC_20240601_120000.mp3").write_bytes(b"")  # après la dernière photo
    w = ingest.scan(tmp_path)
    assert len(w.photos) == 2 and len(w.sounds) == 2
    milieu, apres = w.sounds
    assert milieu.time.tzinfo == PARIS_ETE  # le fuseau des photos
    assert (milieu.lat, milieu.lon) == (pytest.approx(48.05, abs=1e-4), pytest.approx(2.1, abs=1e-4))
    assert (apres.lat, apres.lon) == (pytest.approx(48.1, abs=1e-4), pytest.approx(2.2, abs=1e-4))
    assert [m.kind for m in w.all] == ["photo", "son", "photo", "son"]


def test_trace_gpx_pour_une_photo_sans_gps(tmp_path):
    write_photo(tmp_path / "sans-gps.jpg", "2024:06:01 10:30:00", "+00:00")
    (tmp_path / "trace.gpx").write_text(
        '<?xml version="1.0"?><gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>'
        '<trkpt lat="45.0" lon="5.0"><time>2024-06-01T10:00:00Z</time></trkpt>'
        '<trkpt lat="45.2" lon="5.4"><time>2024-06-01T11:00:00Z</time></trkpt>'
        "</trkseg></trk></gpx>", encoding="utf-8")
    w = ingest.scan(tmp_path)
    assert len(w.track) == 2
    m = w.photos[0]
    assert (m.lat, m.lon) == (pytest.approx(45.1, abs=1e-4), pytest.approx(5.2, abs=1e-4))


def test_balade_de_demonstration():
    w = ingest.scan(FONTAINEBLEAU)
    assert len(w.photos) == 12 and len(w.sounds) == 6
    assert w.start == dt.datetime(2023, 5, 18, 10, 24, 14, tzinfo=PARIS_ETE)
    assert w.end == dt.datetime(2023, 5, 18, 17, 45, 54, tzinfo=PARIS_ETE)
    assert all(m.lat is not None for m in w.all)
    lat, lon = w.centre
    assert 48.3 < lat < 48.5 and 2.5 < lon < 2.8  # en forêt de Fontainebleau
    assert [m.time for m in w.all] == sorted(m.time for m in w.all)


def test_dossier_ignore_les_autres_fichiers(tmp_path):
    (tmp_path / "notes.txt").write_text("rien à voir")
    w = ingest.scan(tmp_path)
    assert w.photos == [] and w.sounds == []
