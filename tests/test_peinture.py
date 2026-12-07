"""Planches et chants : aquarelle au filtre classique, recalage des couleurs de l'IA, repli sans carte graphique,
sonogramme à l'encre, extrait du chant."""
import types
import wave

import numpy as np
import pytest
from PIL import Image

from carnet import birds, paint, sonogram
from carnet.ingest import Media
from conftest import FONTAINEBLEAU

ANCOLIE = FONTAINEBLEAU / "photos" / "IMG_20230518_122126.jpg"


def test_recalage_des_couleurs():
    # une fleur violette peinte en rose pâle redevient violette, le papier blanc reste blanc
    photo = np.zeros((120, 160, 3), np.uint8)
    photo[:] = (40, 140, 40)
    photo[30:90, 50:110] = (110, 70, 200)
    peint = np.full_like(photo, 252)
    peint[30:90, 50:110] = (225, 160, 190)
    out = paint.recolor(photo, peint)
    r, g, b = out[60, 80].astype(int)
    assert b > r and b > g
    assert out[5, 5].min() >= 245


def test_aquarelle_au_filtre_classique(tmp_path):
    out = paint.watercolor(str(ANCOLIE), str(tmp_path / "a.webp"), seed=3)
    im = Image.open(out)
    assert im.mode == "RGBA" and max(im.size) == 880
    a = np.asarray(im)[..., 3]
    assert a[0, :].max() == 0 and a[:, 0].max() == 0  # le cadre de la photo ne se voit jamais : il se fond dans le papier
    assert a[a.shape[0] // 2, a.shape[1] // 2] > 200  # le sujet, lui, est peint
    # même graine, même planche
    again = paint.watercolor(str(ANCOLIE), str(tmp_path / "b.webp"), seed=3)
    assert np.array_equal(np.asarray(Image.open(again)), np.asarray(im))


def test_peintre_sans_ia(tmp_path):
    p = paint.Painter("opencv")
    assert p.pipe is None and p.name == "OpenCV" and p.why == ""
    assert Image.open(p.paint(str(ANCOLIE), str(tmp_path / "a.webp"))).mode == "RGBA"
    p.close()


def _sans_carte_nvidia():
    try:
        import torch
        return not torch.cuda.is_available()
    except ImportError:
        return True


@pytest.mark.skipif(not _sans_carte_nvidia(), reason="ce PC a une carte NVIDIA")
def test_peintre_auto_sans_carte_graphique_se_rabat_sur_le_filtre():
    p = paint.Painter("auto")
    assert p.pipe is None and p.name == "OpenCV" and p.why  # la raison est écrite dans le journal de l'agent
    with pytest.raises(Exception):
        paint.Painter("ia")  # demandée explicitement : une erreur plutôt qu'un repli silencieux


@pytest.mark.skipif(_sans_carte_nvidia(), reason="il faut une carte NVIDIA (le modèle, lui, est remplacé par un faux)")
def test_aquarelle_ia_refusee_par_bioclip_puis_filtre(tmp_path):
    p = paint.Painter("opencv")
    p.pipe = lambda image, **kw: types.SimpleNamespace(images=[image])
    p.emb = None
    calls = []
    p.paint(str(ANCOLIE), str(tmp_path / "b.webp"), check=lambda im: calls.append(im) or False)
    assert len(calls) == 2  # repeinte une fois, puis le filtre classique
    calls.clear()
    p.paint(str(ANCOLIE), str(tmp_path / "c.webp"), check=lambda im: calls.append(im) or True)
    assert len(calls) == 1 and Image.open(tmp_path / "c.webp").size == (880, 660)


def _ton(path, hz: float, seconds: float = 1.5, sr: int = 32000):
    t = np.arange(int(seconds * sr)) / sr
    y = (0.5 * np.sin(2 * np.pi * hz * t) * np.minimum(1, 4 * np.sin(np.pi * t / seconds))).astype(np.float32)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((y * 32767).astype(np.int16).tobytes())
    return path


@pytest.mark.parametrize("hz", [2000, 5000])
def test_sonogramme_dessine_la_note_a_la_bonne_hauteur(tmp_path, hz):
    png = sonogram.sonogram(str(_ton(tmp_path / "ton.wav", hz)), str(tmp_path / "s.png"))
    im = np.asarray(Image.open(png))
    assert im.shape == (200, 900, 4)
    encre = im[..., 3].astype(float).mean(axis=1)
    attendu = 200 - (hz - 500) / (9000 - 500) * 200  # 500 Hz en bas, 9 kHz en haut
    assert abs(int(encre.argmax()) - attendu) <= 6
    assert encre[:20].mean() < 0.1 * encre.max() and encre[-20:].mean() < 0.1 * encre.max()  # le reste reste blanc


def _detection(media, start, end, conf):
    return {"media": media, "start": start, "end": end, "conf": conf}


def test_meilleur_passage_d_un_chant():
    a, b = Media("son", FONTAINEBLEAU / "sons" / "a.mp3", None), Media("son", FONTAINEBLEAU / "sons" / "b.mp3", None)
    sp = {"detections": [_detection(a, 6, 9, 0.9), _detection(a, 3, 6, 0.6), _detection(a, 9, 12, 0.5),
                         _detection(a, 30, 33, 0.8), _detection(b, 0, 3, 0.85)]}
    media, s, e = birds.best_window(sp)
    assert media is a and (s, e) == (3, 12)  # les détections voisines du même fichier, pas celle de 30 s ni l'autre fichier
    media, s, e = birds.best_window(sp, longest=6)
    assert e - s <= 6


def test_extrait_du_chant(tmp_path):
    src = FONTAINEBLEAU / "sons" / "REC_20230518_164120.mp3"
    clip = birds.extract_clip(src, 3.0, 6.0, tmp_path / "chant.mp3")
    import librosa
    y, sr = librosa.load(clip, sr=None, mono=False)
    assert y.ndim == 1  # mono
    assert 3.0 + 2 * 0.6 - 0.2 < len(y) / sr < 3.0 + 2 * 0.6 + 0.2  # le passage, plus une marge de chaque côté
    long = birds.extract_clip(src, 0.0, 30.0, tmp_path / "long.mp3")
    assert librosa.get_duration(path=long) < 9.3  # jamais plus de 9 s dans le carnet
