"""Voix off française, générée en local sur le CPU avec Pocket TTS de Kyutai (voix « Estelle »).

    uv run --with pocket-tts python tools/video/voix_off.py textes.json dossier/

textes.json : {"nom": "texte à dire", ...}  ->  dossier/nom.wav (24 kHz, mono)
Modèle : kyutai/pocket-tts, variante française 24 couches (CC-BY 4.0). Le GPU reste libre.
"""
import json
import os
import pathlib
import sys
import wave

from pocket_tts import TTSModel

textes = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
tts = TTSModel.load_model(language="french_24l")
voix = tts.get_state_for_audio_prompt(os.environ.get("VOIX_OFF", "estelle"))  # ou hf://kyutai/tts-voices/<fichier>.wav
for nom, texte in textes.items():
    audio = tts.generate_audio(voix, texte)
    pcm = (audio.clamp(-1, 1) * 32767).short().numpy().tobytes()
    with wave.open(str(out / f"{nom}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(tts.sample_rate); w.writeframes(pcm)
    print(nom, f"{len(pcm) / 2 / tts.sample_rate:.1f} s", flush=True)
