"""Draw a bird song as an ink sonogram on transparent paper."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw


def sonogram(audio_path: str, out_png: str, fmin=500, fmax=9000, width=900, height=200) -> str:
    import librosa
    y, sr = librosa.load(audio_path, sr=32000, mono=True)
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=96, window="hann")) ** 2
    freqs = librosa.fft_frequencies(sr=sr, n_fft=1024)
    band = (freqs >= fmin) & (freqs <= fmax)
    S = S[band]
    db = librosa.power_to_db(S, ref=np.max)
    # remove the steady background (wind, distant road) frequency by frequency
    from scipy.ndimage import median_filter
    floor = np.percentile(db, 75, axis=1, keepdims=True)
    v = np.clip((db - floor - 4) / 16.0, 0, 1) ** 1.5
    v = np.maximum(v, np.clip((db + 20) / 20.0, 0, 1) ** 1.3)  # the loudest notes always show
    v = median_filter(v, size=(3, 3))
    img = Image.fromarray((v[::-1] * 255).astype(np.uint8)).resize((width, height), Image.BICUBIC)
    a = np.asarray(img).astype(np.float32) / 255.0
    rgba = np.zeros((height, width, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = 52, 38, 30  # sepia ink
    rgba[..., 3] = (np.clip(a * 1.4, 0, 1) * 240).astype(np.uint8)
    out = Image.fromarray(rgba, "RGBA")
    d = ImageDraw.Draw(out)
    # light pencil guides every 2 kHz
    for khz in range(2, int(fmax / 1000) + 1, 2):
        yy = height - (khz * 1000 - fmin) / (fmax - fmin) * height
        d.line([(0, yy), (width, yy)], fill=(120, 100, 80, 50), width=1)
    out.save(out_png)
    return out_png
