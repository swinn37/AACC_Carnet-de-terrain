"""Find the birds in the walk's recordings with BirdNET (runs locally, CPU is enough)."""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import types


LOCAL = 1e-5  # at least 1 in 100 000 of the observations made around the walk, in this season


def plausible(cl, sci: str, lat: float, lon: float, date) -> bool:
    """A bird BirdNET's range map does not expect here: keep it if it is seen in France, around this place,
    in this season (measured on 72 recordings: keeps the bittern-like rarities, drops the vagrants)."""
    return cl.get(sci) is not None and cl.prior(sci, lat, lon, date.month) >= LOCAL


def _litert_shim():
    """birdnetlib expects tflite_runtime; the maintained wheel is now ai_edge_litert."""
    try:
        import tflite_runtime.interpreter  # noqa: F401
        return
    except Exception:
        pass
    try:
        import ai_edge_litert.interpreter as li
    except Exception:
        return  # birdnetlib will fall back to tensorflow.lite
    mod = types.ModuleType("tflite_runtime")
    mod.interpreter = li
    sys.modules["tflite_runtime"] = mod
    sys.modules["tflite_runtime.interpreter"] = li


class BirdListener:
    def __init__(self):
        _litert_shim()
        import warnings  # pydub (importé par birdnetlib) cherche ffmpeg dans le PATH ; il ne sert pas ici
        warnings.filterwarnings("ignore", message="Couldn't find ffmpeg", category=RuntimeWarning)
        # birdnetlib vide CUDA_VISIBLE_DEVICES à l'import (TensorFlow sur CPU) : ça cacherait le GPU à BioCLIP
        gpus = os.environ.get("CUDA_VISIBLE_DEVICES")
        from birdnetlib.analyzer import Analyzer
        if gpus is None:
            os.environ.pop("CUDA_VISIBLE_DEVICES", None)
        else:
            os.environ["CUDA_VISIBLE_DEVICES"] = gpus
        self.analyzer = Analyzer()

    def detections(self, s, lat: float, lon: float, date, floor: float = 0.15, **reglages) -> list[tuple[str, dict]]:
        """(current name, BirdNET detection) for one recording; reglages: sensitivity, overlap (birdnetlib)."""
        from birdnetlib import Recording
        from . import checklist
        cl = checklist.load()
        with tempfile.TemporaryDirectory() as tmp:
            # BirdNET attend du 48 kHz mono : ffmpeg convertit d'abord tout enregistrement de téléphone (m4a, wav 44,1 kHz...)
            wav = pathlib.Path(tmp) / "son.wav"
            subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(s.path), "-ac", "1", "-ar", "48000", str(wav)],
                           check=True)
            slat, slon = s.lat or lat, s.lon or lon
            rec = Recording(self.analyzer, str(wav), lat=slat, lon=slon, date=date, min_conf=floor,
                            return_all_detections=True, **reglages)
            rec.analyze()
        dets = []
        for d in rec.detections:
            # la carte de répartition de BirdNET écarte des oiseaux rares mais bien présents (un butor en Camargue) :
            # un oiseau qu'elle n'attend pas passe aussi s'il est observé en France, autour de ce lieu, à cette saison
            if not d["is_predicted_for_location_and_date"] and not plausible(cl, d["scientific_name"], slat, slon, date):
                continue
            ref = cl.get(d["scientific_name"])  # nom actuel de la liste (BirdNET dit encore Corvus monedula)
            dets.append((ref["sci"] if ref else d["scientific_name"], d))
        return dets

    def listen(self, sounds, lat: float, lon: float, date, min_conf: float = 0.25, floor: float = 0.15) -> list[dict]:
        species: dict[str, dict] = {}
        for s in sounds:
            dets = self.detections(s, lat, lon, date, floor)
            best: dict[str, float] = {}
            for sci, d in dets:
                best[sci] = max(best.get(sci, 0.0), float(d["confidence"]))
            # on enregistre pour un oiseau : si rien n'est net, sa meilleure piste reste, « à confirmer »
            keep = {k for k, v in best.items() if v >= min_conf} or set(sorted(best, key=best.get)[-1:])
            for sci, d in dets:
                if sci not in keep:
                    continue
                sp = species.setdefault(sci, {"sci": sci, "en": d["common_name"], "detections": [], "best": 0.0})
                sp["detections"].append({"media": s, "start": d["start_time"], "end": d["end_time"], "conf": float(d["confidence"])})
                sp["best"] = max(sp["best"], float(d["confidence"]))
        out = []
        for sp in species.values():
            sp["detections"].sort(key=lambda d: -d["conf"])
            b = sp["best"]
            sp["confidence"] = "sûr" if b >= 0.7 else "probable" if b >= 0.4 else "à confirmer"
            first = min(sp["detections"], key=lambda d: d["media"].time)
            sp["time"] = first["media"].time
            sp["media"] = sp["detections"][0]["media"]
            out.append(sp)
        return sorted(out, key=lambda s: s["time"])


def ffmpeg_exe() -> str:
    """ffmpeg from the PATH, or the one shipped with the imageio-ffmpeg wheel (Windows)."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise SystemExit("ffmpeg introuvable : installe-le, ou fais « pip install imageio-ffmpeg ».")


def extract_clip(src, start: float, end: float, dst, pad: float = 0.6, longest: float = 9.0) -> str:
    """Cut the best window of a recording (MP3) so the notebook can play it."""
    s = max(0.0, start - pad)
    dur = min(longest, end - start + 2 * pad)
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", f"{s:.2f}", "-t", f"{dur:.2f}", "-i", str(src),
                    "-af", "afade=t=in:d=0.15,afade=t=out:st=%.2f:d=0.3" % max(0, dur - 0.3),
                    "-ac", "1", "-b:a", "80k", str(dst)], check=True)
    return str(dst)


def best_window(sp: dict, longest: float = 9.0) -> tuple:
    """Merge the detections next to the best one, in the same file, into one clip window."""
    best = sp["detections"][0]
    same = sorted((d for d in sp["detections"] if d["media"] is best["media"]), key=lambda d: d["start"])
    s, e = best["start"], best["end"]
    for d in same:
        if d["start"] <= e + 0.1 and d["end"] - s <= longest:
            e = max(e, d["end"])
    for d in reversed(same):
        if d["end"] >= s - 0.1 and e - d["start"] <= longest:
            s = min(s, d["start"])
    return best["media"], s, e
