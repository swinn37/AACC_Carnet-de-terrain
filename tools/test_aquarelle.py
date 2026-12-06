"""Vérifie le recalage des couleurs et le repli sur le filtre classique des aquarelles, sans télécharger de modèle.

    python tools/test_aquarelle.py
"""
import pathlib
import sys
import tempfile
import types

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carnet import paint  # noqa: E402

PHOTO = ROOT / "demo" / "balade-fontainebleau" / "photos" / "IMG_20230518_122126.jpg"  # l'ancolie

# 1. recalage : une fleur violette peinte en rose pâle redevient violette, le papier blanc reste blanc
photo = np.zeros((120, 160, 3), np.uint8); photo[:] = (40, 140, 40); photo[30:90, 50:110] = (110, 70, 200)
peint = np.full_like(photo, 252); peint[30:90, 50:110] = (225, 160, 190)
out = paint.recolor(photo, peint)
r, g, b = out[60, 80].astype(int)
assert b > r and b > g, f"la fleur devait redevenir violette : {out[60, 80]}"
assert out[5, 5].min() >= 245, f"le papier devait rester blanc : {out[5, 5]}"

with tempfile.TemporaryDirectory() as tmp:
    # 2. sans IA : le filtre classique
    p = paint.Painter("opencv")
    assert p.pipe is None and p.name == "OpenCV"
    assert Image.open(p.paint(str(PHOTO), f"{tmp}/a.webp")).mode == "RGBA"

    # 3. avec IA (un faux modèle, il faut seulement une carte NVIDIA) : une aquarelle refusée deux fois par BioCLIP
    #    est repeinte une fois puis remplacée par le filtre classique
    import torch
    if torch.cuda.is_available():
        p.pipe = lambda image, **kw: types.SimpleNamespace(images=[image])
        p.emb = None
        calls = []
        out = p.paint(str(PHOTO), f"{tmp}/b.webp", check=lambda im: calls.append(im) or False)
        assert len(calls) == 2, len(calls)
        calls.clear()
        p.paint(str(PHOTO), f"{tmp}/c.webp", check=lambda im: calls.append(im) or True)
        assert len(calls) == 1
        assert Image.open(f"{tmp}/c.webp").size == (880, 660)
print("ok")
