"""Le téléphone compagnon : l'envoi par le Wi-Fi (clé, origine, fichiers permis), le rangement en dossier de balade
(EXIF, trace GPX, vidéos), la copie .zip, la réception dans l'appli du PC, la carte qui suit la trace GPS,
et l'appli du téléphone elle-même (fichiers gardés hors réseau, manifeste)."""
import datetime as dt
import json
import pathlib
import re
import subprocess
import threading
import types
import urllib.error
import urllib.request
import wave
import zipfile

import numpy as np
import pytest

from carnet import agent, appli, evenements, ingest, mapping, render, telephone, voix
from conftest import ROOT, write_photo

CLE = "ABCD2345"
PAGES = "https://swinn37.github.io"
PARIS = dt.timezone(dt.timedelta(hours=2))
T0 = int(dt.datetime(2026, 5, 24, 9, 0, tzinfo=PARIS).timestamp() * 1000)  # départ : 9 h 00 à Paris
TZ = -120  # getTimezoneOffset() du téléphone, à l'heure d'été


def req(url, data=None, method=None, headers=None):
    corps = json.dumps(data).encode() if isinstance(data, (dict, list)) else data
    r = urllib.request.Request(url, corps, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=20) as f:
            return f.status, f.read(), dict(f.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def un_wav(path, secondes=1.0, sr=32000):
    t = np.arange(int(secondes * sr)) / sr
    y = (np.sin(2 * np.pi * 3000 * t) * 12000).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes(y.tobytes())
    return path


def une_video(path):
    from carnet.birds import ffmpeg_exe
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                    "-f", "lavfi", "-i", "sine=frequency=2500:sample_rate=48000:duration=2", "-c:v", "mpeg4", "-c:a", "aac",
                    "-shortest", str(path)], check=True)
    return path


def trace_rectiligne(n=40):
    """Vers le nord-est, un point toutes les 30 s et ~25 m, de 9 h 00 à 9 h 20."""
    return [[T0 + i * 30_000, 48.40 + i * 0.0002, 2.60 + i * 0.0002, 5, 80 + i] for i in range(n)]


def fiche(medias, trace=None):
    return {"version": 1, "id": "20260524-090000", "nom": "Bois de la Commanderie", "debut": T0, "fin": T0 + 1_200_000,
            "tz": TZ, "trace": trace if trace is not None else trace_rectiligne(), "medias": medias}


MEDIAS = [
    {"fichier": "photos/20260524_090500.jpg", "type": "photo", "origine": "appareil", "t": T0 + 300_000, "tz": TZ,
     "lat": 48.402, "lon": 2.602, "acc": 5},
    {"fichier": "sons/20260524_091000.wav", "type": "son", "origine": "micro", "t": T0 + 600_000, "tz": TZ,
     "lat": 48.404, "lon": 2.604, "acc": 6},
    {"fichier": "videos/20260524_091500.mp4", "type": "video", "origine": "appareil", "t": T0 + 900_000, "tz": TZ,
     "lat": 48.406, "lon": 2.606, "acc": 4},
]


@pytest.fixture
def recepteur(tmp_path):
    rec = telephone.Reception(tmp_path / "_envois", CLE, port=0, hote="127.0.0.1").demarrer()
    yield rec, f"http://127.0.0.1:{rec.port}/telephone"
    rec.arreter()


def envoyer_tout(base, tmp_path, medias=MEDIAS, cle=CLE):
    h = {"X-Cle": cle, "Origin": PAGES}
    assert req(f"{base}/envoi/20260524-090000/balade.json", fiche(medias), "PUT", h)[0] == 200
    fichiers = {"photos/20260524_090500.jpg": write_photo(tmp_path / "p.jpg", "2026:05:24 09:05:00", None),
                "sons/20260524_091000.wav": un_wav(tmp_path / "s.wav"),
                "videos/20260524_091500.mp4": une_video(tmp_path / "v.mp4")}
    for rel, src in fichiers.items():
        assert req(f"{base}/envoi/20260524-090000/{rel}", src.read_bytes(), "PUT", h)[0] == 200
    return h


def test_preflight_cle_et_origine(recepteur):
    rec, base = recepteur
    # Chrome demande d'abord la permission (CORS) : seule l'appli du téléphone publiée avec le dépôt l'obtient
    code, _, entetes = req(f"{base}/envoi/x/balade.json", method="OPTIONS",
                           headers={"Origin": PAGES, "Access-Control-Request-Method": "PUT"})
    assert code == 204 and entetes["Access-Control-Allow-Origin"] == PAGES
    assert "X-Cle" in entetes["Access-Control-Allow-Headers"] and "PUT" in entetes["Access-Control-Allow-Methods"]
    code, _, entetes = req(f"{base}/bonjour", method="OPTIONS", headers={"Origin": "https://exemple.org"})
    assert code == 403 and "Access-Control-Allow-Origin" not in entetes
    # sans la clé du QR code, ou depuis un autre site, rien ne passe
    assert req(f"{base}/bonjour")[0] == 403
    assert req(f"{base}/bonjour", headers={"X-Cle": "MAUVAISE"})[0] == 403
    assert req(f"{base}/bonjour", headers={"X-Cle": CLE, "Origin": "https://exemple.org"})[0] == 403
    code, corps, entetes = req(f"{base}/bonjour", headers={"X-Cle": CLE, "Origin": PAGES})
    assert code == 200 and json.loads(corps)["ok"] and entetes["Access-Control-Allow-Origin"] == PAGES
    assert rec.etat()["contact"] > 0  # la page du PC sait que le téléphone est relié


def test_seuls_photos_sons_videos_et_fiche(recepteur, tmp_path):
    rec, base = recepteur
    h = {"X-Cle": CLE}
    for rel in ("..%2F..%2Fx.jpg", "photos/x.exe", "autre/x.jpg", "photos/.cache.jpg", "photos/a/b.jpg", "sons/x.jpg"):
        assert req(f"{base}/envoi/b/{rel}", b"x", "PUT", h)[0] == 400, rel
    assert req(f"{base}/envoi/b/balade.json", b"pas du json", "PUT", h)[0] == 400
    assert req(f"{base}/../api/lancer", b"{}", "POST", h)[0] == 404
    assert not any((tmp_path / "_envois").rglob("*.jpg")) and not any((tmp_path / "_envois").rglob("*.exe"))
    # rien n'est rangé tant que la fiche manque
    assert req(f"{base}/fin/b", method="POST", headers=h)[0] == 400


def test_une_balade_envoyee_devient_un_dossier_de_balade(recepteur, tmp_path):
    rec, base = recepteur
    h = envoyer_tout(base, tmp_path)
    b = rec.etat()["balades"][0]
    assert (b["id"], b["total"], b["recus"], b["fini"], b["nom"]) == ("telephone-20260524-090000", 3, 3, False, "Bois de la Commanderie")
    code, corps, _ = req(f"{base}/fin/20260524-090000", method="POST", headers=h)
    r = json.loads(corps)
    assert code == 200, r
    # la vidéo donne en plus une image (photos) et son son (sons) ; la trace devient un GPX
    assert (r["photos"], r["sons"], r["videos"], r["points"]) == (2, 2, 1, 40)
    assert rec.etat()["balades"][0]["fini"]
    d = tmp_path / "_envois" / "telephone-20260524-090000"
    assert sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file() and not p.name.startswith(".")) == [
        "balade.json", "photos/20260524_090500.jpg", "photos/20260524_091500-video.jpg", "sons/20260524_091000.wav",
        "sons/20260524_091500-video.wav", "trace.gpx", "videos/20260524_091500.mp4"]

    w = ingest.scan(d)  # l'agent lit ce dossier comme n'importe quelle balade
    photo, image = w.photos
    assert (photo.lat, photo.lon) == (pytest.approx(48.402, abs=1e-6), pytest.approx(2.602, abs=1e-6))
    assert photo.time == dt.datetime(2026, 5, 24, 9, 5, tzinfo=PARIS)  # l'heure de l'appareil, et le fuseau du téléphone
    assert (image.lat, image.time) == (pytest.approx(48.406, abs=1e-6), dt.datetime(2026, 5, 24, 9, 15, tzinfo=PARIS))
    assert [s.time for s in w.sounds] == [dt.datetime(2026, 5, 24, 9, 10, tzinfo=PARIS), dt.datetime(2026, 5, 24, 9, 15, tzinfo=PARIS)]
    assert w.sounds[0].lat == pytest.approx(48.404, abs=2e-4)  # placé grâce à la trace
    with wave.open(str(d / "sons" / "20260524_091500-video.wav")) as son:
        assert son.getframerate() == 48000 and son.getnframes() > 48000
    assert len(w.track) == 40 and w.track[0][0] == dt.datetime(2026, 5, 24, 7, 0, tzinfo=dt.timezone.utc)
    # la balade commence au premier point GPS, avant la première photo, et se dit à l'heure du téléphone
    assert w.start == dt.datetime(2026, 5, 24, 9, 0, tzinfo=PARIS) and w.start.utcoffset() == dt.timedelta(hours=2)
    assert w.end == dt.datetime(2026, 5, 24, 9, 19, 30, tzinfo=PARIS)


def test_fichier_manquant_redemande(recepteur, tmp_path):
    rec, base = recepteur
    h = {"X-Cle": CLE}
    assert req(f"{base}/envoi/b/balade.json", fiche(MEDIAS[:2]), "PUT", h)[0] == 200
    assert req(f"{base}/envoi/b/photos/20260524_090500.jpg", write_photo(tmp_path / "p.jpg").read_bytes(), "PUT", h)[0] == 200
    code, corps, _ = req(f"{base}/fin/b", method="POST", headers=h)
    assert code == 409 and json.loads(corps)["manquants"] == ["sons/20260524_091000.wav"]
    assert not rec.etat()["balades"][0]["fini"]


def test_photo_de_la_galerie_garde_son_heure_et_prend_la_trace(tmp_path):
    d = tmp_path / "b"
    (d / "photos").mkdir(parents=True)
    write_photo(d / "photos" / "IMG_1.jpg", "2026:05:24 09:10:00", "+02:00")  # sans GPS, prise avec l'appareil habituel
    m = {"fichier": "photos/IMG_1.jpg", "type": "photo", "origine": "galerie", "t": T0 + 999_000, "tz": TZ, "lat": None, "lon": None}
    (d / "balade.json").write_text(json.dumps(fiche([m])), encoding="utf-8")
    telephone.ranger(d)
    p = ingest.scan(d).photos[0]
    assert p.time == dt.datetime(2026, 5, 24, 9, 10, tzinfo=PARIS)
    assert (p.lat, p.lon) == (pytest.approx(48.404, abs=1e-6), pytest.approx(2.604, abs=1e-6))  # le 21e point de la trace


def test_copie_zip_du_telephone(tmp_path):
    z = tmp_path / "envoi" / "balade-20260524-090000.zip"
    z.parent.mkdir()
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("balade.json", json.dumps(fiche(MEDIAS[:1])))
        f.write(write_photo(tmp_path / "p.jpg", "2026:05:24 09:05:00", None), "photos/20260524_090500.jpg")
        f.writestr("../../evade.jpg", b"x")
        f.writestr("photos/script.exe", b"x")
    appli.preparer(z.parent)
    d = z.parent
    assert not z.exists() and not (tmp_path / "evade.jpg").exists() and not list(d.rglob("*.exe"))
    assert (d / ".rangee").exists() and (d / "trace.gpx").exists()
    assert ingest.scan(d).photos[0].lat == pytest.approx(48.402, abs=1e-6)


def test_gpx_sans_fuseau_et_segments(tmp_path):
    trace = trace_rectiligne(4) + [[T0 + 900_000, 48.41, 2.61, 5, None]]  # 13 min sans point : nouveau segment
    assert telephone.ecrire_gpx(trace, tmp_path / "t.gpx", "Mare <aux> fées") == 5
    texte = (tmp_path / "t.gpx").read_text(encoding="utf-8")
    assert texte.count("<trkseg>") == 2 and "Mare &lt;aux> fées" in texte
    pts = ingest.read_gpx(tmp_path / "t.gpx")
    assert len(pts) == 5 and pts[0][0].tzinfo is not None
    (tmp_path / "naif.gpx").write_text(
        '<?xml version="1.0"?><gpx version="1.1" creator="x" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>'
        '<trkpt lat="45" lon="5"><time>2024-06-01T10:00:00</time></trkpt></trkseg></trk></gpx>', encoding="utf-8")
    assert ingest.read_gpx(tmp_path / "naif.gpx")[0][0] == dt.datetime(2024, 6, 1, 10, tzinfo=dt.timezone.utc)


def test_la_carte_suit_la_trace(tmp_path):
    from test_carte import latlon, pose_tuile, points
    # un sentier au nord, mais la trace GPS file tout droit (à travers champ) : la carte croit le GPS
    pose_tuile(tmp_path, {"transportation": [
        {"geometry": "LINESTRING (1200 2000, 1200 1700, 2700 1700, 2700 2000)", "properties": {"class": "path"}}]})
    pts = points((1200, 2000), (2700, 2000))
    mpu = mapping.metres_per_unit(pts[0]["lat"])
    trace = [latlon(1200 + i * 15, 2000 + (3 if i % 2 else -3)) for i in range(101)]  # ~ tous les 15 m, avec du tremblé
    carte = mapping.build_map(pts, tmp_path, online=False, trace=trace, heures=("9 h 02", "11 h 40"))
    assert carte["km"] == pytest.approx(1500 * mpu / 1000, rel=0.05)
    assert "départ 9 h 02" in carte["svg"] and "arrivée 11 h 40" in carte["svg"]
    # un vrai trou dans la trace (écran éteint) : celui-là est refait par le sentier
    trou = [latlon(1200, 2000), latlon(1200, 1990), latlon(2700, 1990), latlon(2700, 2000)]
    carte = mapping.build_map(pts, tmp_path, online=False, trace=trou)
    assert carte["km"] == pytest.approx(2100 * mpu / 1000, rel=0.03)
    # un seul point GPS (le téléphone l'a perdu tout de suite) : les observations font le chemin
    carte = mapping.build_map(pts, tmp_path, online=False, trace=[latlon(1200, 2000)])
    assert carte["km"] == pytest.approx(2100 * mpu / 1000, rel=0.03)
    assert mapping.build_map(pts[:1], tmp_path, online=False)["km"] == 0  # une seule observation


@pytest.fixture
def pc(tmp_path, monkeypatch):
    """L'appli du PC avec un faux agent, qui note le dossier et le lieu qu'on lui donne."""
    vu = {}

    def faux_run(folder, out_dir, **kw):
        vu.update(folder=pathlib.Path(folder), lieu=kw["lieu"], photos=len(ingest.scan(folder).photos))
        pathlib.Path(out_dir).mkdir(parents=True, exist_ok=True)
        return {"titre": "t", "date": "d", "lieu": kw["lieu"], "entries": []}

    monkeypatch.setattr(appli, "SORTIE", tmp_path / "sortie")
    monkeypatch.setattr(appli, "ENVOIS", tmp_path / "sortie" / "_envois")
    monkeypatch.setattr(agent, "run", faux_run)
    monkeypatch.setattr(render, "render", lambda c, out, credits="": open(out, "w", encoding="utf-8").write("<p>carnet</p>"))
    monkeypatch.setattr(render, "to_pdf", lambda c, pdf, credits="": None)
    monkeypatch.setattr(voix, "lire_carnet", lambda c, dossier: False)
    monkeypatch.setattr(telephone, "adresse_locale", lambda: "192.168.1.20")
    srv, atelier = appli.serveur(types.SimpleNamespace(port=0, llm="none", peinture="opencv", cache=str(tmp_path / "cache"),
                                                       port_telephone=0))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", atelier, vu
    srv.shutdown()
    if atelier.telephone:
        atelier.telephone.arreter()
    evenements.abonnes.clear()
    evenements.repondre = None


def test_recevoir_du_telephone_dans_l_appli(pc, tmp_path):
    base, atelier, vu = pc
    assert json.loads(req(base + "/api/telephone")[1]) == {"actif": False, "recues": []}
    assert req(base + "/api/telephone", b"{}", "POST", {"Origin": "https://exemple.org"})[0] == 403
    code, corps, _ = req(base + "/api/telephone", b"{}", "POST", {"Content-Type": "application/json"})
    e = json.loads(corps)
    assert code == 200 and e["actif"] and e["qr"].startswith("<svg") and re.fullmatch(r"[A-Z2-9]{8}", e["cle"])
    port = atelier.telephone.port
    assert e["adresse"] == f"192.168.1.20:{port}"
    assert e["lien"] == f"{telephone.APPLI}#pc=192.168.1.20%3A{port}&cle={e['cle']}"
    # la clé reste la même d'un lancement à l'autre : le téléphone n'a pas à rescanner le code
    assert telephone.cle(tmp_path / "cache") == e["cle"]

    h = envoyer_tout(f"http://127.0.0.1:{port}/telephone", tmp_path, cle=e["cle"])
    assert req(f"http://127.0.0.1:{port}/telephone/fin/20260524-090000", method="POST", headers=h)[0] == 200
    e = json.loads(req(base + "/api/telephone")[1])
    assert e["balades"][0]["fini"] and e["recues"][0]["id"] == "telephone-20260524-090000"
    assert (e["recues"][0]["photos"], e["recues"][0]["carnet"]) == (2, "")

    # la page lance l'agent sur la balade reçue ; le lieu tapé sur le téléphone sert de titre
    assert req(base + "/api/lancer", {"envoi": "telephone-20260524-090000"}, "POST", {"Content-Type": "application/json"})[0] == 200
    atelier.fil.join(10)
    assert vu["lieu"] == "Bois de la Commanderie" and vu["photos"] == 2
    assert json.loads(req(base + "/api/telephone")[1])["recues"][0]["carnet"].endswith("/carnet.html")


def test_page_du_pc_propose_le_telephone(pc):
    page = req(pc[0] + "/")[1].decode()
    assert "Recevoir du téléphone" in page and 'id="tel-qr"' in page


def test_appli_du_telephone_complete():
    d = ROOT / "telephone"
    sw = (d / "sw.js").read_text(encoding="utf-8")
    garde = json.loads(re.search(r"const FICHIERS = (\[.*?\]);", sw, re.S)[1].replace("\n", ""))
    for f in garde:  # tout ce qu'il faut hors réseau existe bien
        assert (d / f).resolve().exists() if f != "./" else (d / "index.html").exists(), f
    page = (d / "index.html").read_text(encoding="utf-8")
    for f in re.findall(r'(?:src|href)="([^"#:]+)"', page) + re.findall(r"url\((\.\./[^)]+)\)", page):
        assert (d / f).resolve().exists(), f
        assert f in garde or f in ("icone-192.png",), f
    js = (d / "appli.js").read_text(encoding="utf-8")
    assert 'addModule("magneto.js")' in js and 'register("sw.js")' in js and 'targetAddressSpace: "local"' in js
    m = json.loads((d / "manifest.webmanifest").read_text(encoding="utf-8"))
    from PIL import Image
    for icone in m["icons"]:
        with Image.open(d / icone["src"]) as img:
            assert f"{img.width}x{img.height}" == icone["sizes"]
    assert m["start_url"] == "./" and m["display"] == "standalone"
    # le serveur du PC accepte bien l'adresse où l'appli est publiée
    assert telephone.origine_permise(PAGES) and not telephone.origine_permise("https://swinn37.github.io.exemple.org")
    assert telephone.APPLI.startswith(PAGES + "/") and telephone.APPLI.endswith("/telephone/")


def test_la_trace_ne_reprend_les_photos_que_dans_ses_trous():
    t = lambda m: dt.datetime(2026, 5, 24, 9, m, tzinfo=PARIS)  # noqa: E731
    walk = types.SimpleNamespace(
        track=[(t(0), 48.40, 2.60), (t(1), 48.401, 2.601), (t(10), 48.41, 2.61)],  # écran éteint de 9 h 01 à 9 h 10
        all=[types.SimpleNamespace(time=t(1), lat=48.4011, lon=2.6009),  # sur la trace : déjà dessinée
             types.SimpleNamespace(time=t(5), lat=48.402, lon=2.609),  # dans le trou : elle dit par où l'on est passé
             types.SimpleNamespace(time=t(6), lat=None, lon=None)])
    assert agent.trace_de(walk) == [(48.40, 2.60), (48.401, 2.601), (48.402, 2.609), (48.41, 2.61)]
    assert agent.trace_de(types.SimpleNamespace(track=[], all=walk.all)) is None
