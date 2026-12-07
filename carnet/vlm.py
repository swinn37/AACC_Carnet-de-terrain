"""Second opinion from a local vision-language model (Ministral 3 with its vision encoder).

The VLM can say *what kind* of thing is on a photo (a plant, an insect...), not always
rightly, and it invents species names. So it only gives a second opinion: when BioCLIP's
choice is doubtful AND the VLM disagrees on the kingdom, the agent searches BioCLIP's
candidates again in that kingdom and offers the best one as the first alternative.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import pathlib
import re
import urllib.request

from PIL import Image

def with_article(sujet: str) -> str:
    return ("une " if sujet.startswith("plante") else "un ") + sujet


KINGDOM = {"plante": "Plantae", "arbre": "Plantae", "fleur": "Plantae", "fougère": "Plantae", "champignon": "Fungi",
           "lichen": "Fungi", "insecte": "Animalia", "papillon": "Animalia", "oiseau": "Animalia", "crustacé": "Animalia",
           "animal": "Animalia", "araignée": "Animalia"}  # « autre » tout court : pas d'avis, l'agent garde BioCLIP


PROMPT = ("Quel est le sujet principal de cette photo de nature ? Réponds seulement en JSON : "
          "{\"sujet\": \"plante|champignon|lichen|insecte|papillon|oiseau|crustacé|autre animal\"}")


class VisionChecker:
    """spec: "ollama:<modèle>" (Ministral 3 sees images in Ollama) or "gguf:<modèle>.gguf,<mmproj>.gguf" (llama.cpp)."""

    def __init__(self, spec: str, cache_dir=None):
        self.spec = spec
        self.kind, _, self.target = spec.partition(":")
        self.name = f"{self.target} vision (Ollama)" if self.kind == "ollama" else "Ministral 3 vision (llama.cpp)"
        self.llm = None
        self.cache = pathlib.Path(cache_dir) / "vision" if cache_dir else None
        if self.cache:
            self.cache.mkdir(parents=True, exist_ok=True)

    def subject(self, path) -> dict:
        key = hashlib.sha1((self.spec + PROMPT).encode() + pathlib.Path(path).read_bytes()).hexdigest()[:20]  # un verdict par modèle
        hit = self.cache / f"{key}.json" if self.cache else None
        if hit and hit.exists():
            return json.loads(hit.read_text(encoding="utf-8"))
        res = self._subject(path)
        if hit:
            hit.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        return res

    def _subject(self, path) -> dict:
        im = Image.open(path).convert("RGB")
        im.thumbnail((512, 512))
        b = io.BytesIO(); im.save(b, "JPEG", quality=88)
        b64 = base64.b64encode(b.getvalue()).decode()
        if self.kind == "ollama":
            host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
            if not host.startswith("http"):
                host = "http://" + host
            body = json.dumps({"model": self.target, "stream": False, "format": "json",
                               "messages": [{"role": "user", "content": PROMPT, "images": [b64]}],
                               "options": {"num_predict": 40, "temperature": 0.0}}).encode()
            req = urllib.request.Request(host + "/api/chat", body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                txt = json.loads(r.read())["message"]["content"]
        else:
            if self.llm is None:
                from llama_cpp import Llama
                from llama_cpp.llama_chat_format import MTMDChatHandler
                model, mmproj = self.target.split(",")
                self.llm = Llama(model_path=model, chat_handler=MTMDChatHandler(clip_model_path=mmproj, verbose=False),
                                 n_ctx=4096, n_gpu_layers=-1, verbose=False)
            out = self.llm.create_chat_completion(messages=[{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}},
                {"type": "text", "text": PROMPT}]}], max_tokens=24, temperature=0.0)
            txt = out["choices"][0]["message"]["content"]
        m = re.search(r"\{.*?\}", txt, re.S)
        try:
            sujet = json.loads(m.group(0))["sujet"].lower() if m else txt.lower()
        except (ValueError, KeyError):
            sujet = txt.lower()
        return {"sujet": sujet, "kingdom": next((v for k, v in KINGDOM.items() if k in sujet), None)}

    def check_all(self, seen: list[dict], checklist, identifier=None) -> str:
        notes = []
        for d in seen:
            if d["confidence"] == "sûr":  # tout ce que la règle n'affirme pas avec assurance
                continue
            try:
                s = self.subject(d["media"].path)
            except Exception as err:  # the model cannot see images, or Ollama is not running
                notes.append(f"relecture impossible ({type(err).__name__})")
                break
            if s["kingdom"] is None:
                notes.append(f"{d['media'].path.name} : je ne sais pas dire, je garde l'avis de BioCLIP")
                continue
            if s["kingdom"] == d.get("group"):
                notes.append(f"{d['media'].path.name} : d'accord, c'est bien {with_article(s['sujet'])}")
                continue
            if identifier is None:
                continue
            alt = identifier.best_in_kingdom(d["media"].path, s["kingdom"], checklist, *d.get("place", ()))
            if alt:
                # mesuré sur 200 photos jamais vues : remplacer BioCLIP par cette piste ne corrigeait rien et cassait
                # une à trois bonnes réponses (un lichen vu comme « autre animal »). La piste devient donc l'alternative
                # proposée en premier, et la question posée au promeneur.
                notes.append(f"{d['media'].path.name} : BioCLIP propose {d['sci']}, mais j'y vois {with_article(s['sujet'])} ; "
                             f"je note {alt['sci']} comme autre piste")
                d["alternatives"] = [alt["sci"]] + [a for a in d["alternatives"] if a != alt["sci"]][:1]
                d["vlm"] = s["sujet"]
        return " ; ".join(notes) or "aucune photo douteuse"
