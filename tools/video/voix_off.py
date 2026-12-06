"""Voix off française, générée en local sur le CPU avec Pocket TTS de Kyutai (voix « Estelle »).

    uv run --python 3.12 --with pocket-tts --with faster-whisper python tools/video/voix_off.py textes.json dossier/

textes.json : {"nom": "texte à dire", ...}  ->  dossier/nom.wav (24 kHz, mono)
Modèle : kyutai/pocket-tts, variante française 24 couches (CC-BY 4.0). Le GPU reste libre.
Chaque phrase est générée jusqu'à VOIX_ESSAIS fois (3 par défaut) et réécoutée par Whisper, en local aussi :
on garde l'essai dont la transcription colle le mieux au texte (pas de mot avalé, pas de bafouillage).
"""
import difflib
import json
import os
import pathlib
import re
import sys
import unicodedata
import wave

import numpy as np
from pocket_tts import TTSModel

# termes que le modèle lit mal tels quels, écrits comme ils se prononcent
LEXIQUE = {"Bird Net": "Beurd-Nète", "BirdNET": "Beurd-Nète", "Bio Clip 2": "Bio Clip deux", "Ministral 3": "Ministral trois", "Ollama": "O lama"}


def dit(t: str) -> str:
    for a, b in LEXIQUE.items():
        t = t.replace(a, b)
    return t


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


textes = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
essais = int(os.environ.get("VOIX_ESSAIS", "3"))
tts = TTSModel.load_model(language="french_24l")
voix = tts.get_state_for_audio_prompt(os.environ.get("VOIX_OFF", "estelle"))  # ou hf://kyutai/tts-voices/<fichier>.wav
asr = None
if essais > 1:
    from faster_whisper import WhisperModel
    asr = WhisperModel(os.environ.get("VOIX_WHISPER", "small"), device="cpu", compute_type="int8")
for nom, texte in textes.items():
    best = (-1.0, None)
    for k in range(essais):
        audio = tts.generate_audio(voix, dit(texte)).clamp(-1, 1).numpy()
        if asr is None:
            best = (1.0, audio); break
        x = np.interp(np.arange(0, len(audio), tts.sample_rate / 16000), np.arange(len(audio)), audio).astype(np.float32)
        lu = " ".join(s.text for s in asr.transcribe(x, language="fr")[0])
        score = difflib.SequenceMatcher(None, norm(texte), norm(lu)).ratio()
        if score > best[0]:
            best = (score, audio)
        if score >= 0.97:
            break
    pcm = (best[1] * 32767).astype(np.int16).tobytes()
    with wave.open(str(out / f"{nom}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(tts.sample_rate); w.writeframes(pcm)
    print(nom, f"{len(pcm) / 2 / tts.sample_rate:.1f} s, {k + 1} essai(s), fidélité {best[0]:.2f}", flush=True)
