"""Local language model backends: llama.cpp (GGUF file), Ollama, or none.

  --llm gguf:models/Ministral-3-8B-Instruct-2512-Q4_K_M.gguf
  --llm ollama:ministral-3:8b
  --llm none            (template sentences, for a quick dry run)
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import time
import urllib.error
import urllib.request


PAUSE_AVANT_REESSAI = 5  # secondes


def verifier_ollama(spec: str, timeout: float = 3) -> str | None:
    """Avant de lancer l'agent : Ollama répond-il, et a-t-il le modèle ? None si oui, sinon ce qu'il faut faire."""
    modele = spec.partition(":")[2]
    host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
    try:
        with urllib.request.urlopen(host + "/api/tags", timeout=timeout) as r:
            noms = {m.get("name", "") for m in json.loads(r.read()).get("models", [])}
    except Exception:
        return (f"Ollama ne répond pas à {host}.\n"
                f"  Installe-le et lance-le (https://ollama.com), puis : ollama pull {modele}\n"
                "  Ou relance avec --llm none : un carnet sans l'enquête ni l'écriture du modèle (règle fixe, phrases types).")
    if modele not in noms and f"{modele}:latest" not in noms:
        return (f"Le modèle {modele} n'est pas encore dans Ollama : ollama pull {modele}, puis relance.\n"
                "  Ou relance avec --llm none : un carnet sans l'enquête ni l'écriture du modèle (règle fixe, phrases types).")
    return None


class LLM:
    def __init__(self, spec: str, cache_dir: str | os.PathLike | None = None):
        self.spec = spec
        self.cache = pathlib.Path(cache_dir) / "textes" if cache_dir else None
        if self.cache:
            self.cache.mkdir(parents=True, exist_ok=True)
        self.kind, _, self.target = spec.partition(":")
        self.tokens = 0
        self.seconds = 0.0
        self.gen_seconds = 0.0
        self.hits = 0
        self.model = None
        self.panne = ""  # Ollama a cessé de répondre en cours de route : la suite en phrases types
        if self.kind == "gguf":
            self.name = os.path.basename(self.target).replace(".gguf", "")
        elif self.kind == "ollama":
            self.host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
            self.name = self.target
        else:
            self.name = "aucun (phrases types)"

    def chat(self, system: str, user: str, max_tokens: int = 160, temperature: float = 0.6) -> str:
        key = hashlib.sha1(f"{self.spec}|{system}|{user}|{max_tokens}|{temperature}".encode()).hexdigest()[:20]
        hit = self.cache / f"{key}.txt" if self.cache else None
        if hit and hit.exists():
            self.hits += 1
            return hit.read_text(encoding="utf-8")
        text = self._chat(system, user, max_tokens, temperature)
        if hit and text:
            hit.write_text(text, encoding="utf-8")
        return text

    def outils(self, messages: list[dict], tools: list[dict], max_tokens: int = 200) -> dict:
        """One turn of tool calling (Ollama only): the model's message, with the tools it wants to call in
        "tool_calls". Cached like chat(), so a walk replays the same decisions."""
        if self.kind != "ollama":
            raise RuntimeError(f"{self.name} : pas d'appel d'outils hors d'Ollama")
        key = hashlib.sha1(json.dumps([self.spec, messages, tools, max_tokens], ensure_ascii=False).encode()).hexdigest()[:20]
        hit = self.cache / f"{key}.json" if self.cache else None
        if hit and hit.exists():
            self.hits += 1
            return json.loads(hit.read_text(encoding="utf-8"))
        t = time.time()
        body = json.dumps({"model": self.target, "stream": False, "messages": messages, "tools": tools,
                           "options": {"num_predict": max_tokens, "temperature": 0}}).encode()
        req = urllib.request.Request(self.host + "/api/chat", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            j = json.loads(r.read())
        self.tokens += j.get("eval_count", 0)
        self.gen_seconds += j.get("eval_duration", 0) / 1e9
        self.seconds += time.time() - t
        msg = {k: v for k, v in j["message"].items() if k in ("role", "content", "tool_calls")}
        if hit:
            hit.write_text(json.dumps(msg, ensure_ascii=False), encoding="utf-8")
        return msg

    def _chat(self, system: str, user: str, max_tokens: int, temperature: float) -> str:
        t = time.time()
        if self.kind == "gguf":
            if self.model is None:
                from llama_cpp import Llama
                self.model = Llama(model_path=self.target, n_ctx=4096, n_threads=os.cpu_count(),
                                   n_gpu_layers=-1, verbose=False)
            out = self.model.create_chat_completion(
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                max_tokens=max_tokens, temperature=temperature, top_p=0.9, repeat_penalty=1.1)
            text = out["choices"][0]["message"]["content"]
            self.tokens += out["usage"]["completion_tokens"]
        elif self.kind == "ollama":
            body = json.dumps({"model": self.target, "stream": False,
                               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                               "options": {"num_predict": max_tokens, "temperature": temperature}}).encode()
            req = urllib.request.Request(self.host + "/api/chat", body, {"Content-Type": "application/json"})
            for essai in (1, 2):
                try:
                    with urllib.request.urlopen(req, timeout=600) as r:
                        j = json.loads(r.read())
                    break
                except (urllib.error.URLError, OSError) as err:
                    if essai == 1:  # Ollama relance de lui-même un modèle qui a planté (mémoire pleine...) : un essai de plus
                        time.sleep(PAUSE_AVANT_REESSAI)
                        continue
                    # Ollama arrêté, modèle absent : le carnet va au bout sans lui
                    self.panne = f"{type(err).__name__} : {getattr(err, 'reason', err)}"
                    self.kind = "none"
                    self.seconds += time.time() - t
                    return ""
            text = j["message"]["content"]
            self.tokens += j.get("eval_count", 0)
            self.gen_seconds += j.get("eval_duration", 0) / 1e9  # sans chargement du modèle ni file d'attente
        else:
            text = ""
        self.seconds += time.time() - t
        return text.strip()
