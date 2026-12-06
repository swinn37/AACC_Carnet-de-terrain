"""Species sheets: short encyclopedia extracts the writer may quote from.

The agent writes its notes only from these facts, to avoid inventing things.
Sheets are cached on disk: once a species has been met, it works offline.
A full offline pack (Wikipédia FR extracts for every species of France) can be
built ahead of time with the same cache format.
"""
from __future__ import annotations

import json
import re
import pathlib
import urllib.parse

import requests

LIVING = re.compile(r"esp[èe]ce|genre|famille|plante|insecte|oiseau|crustac|champignon|arbre|arbuste|papillon", re.I)
UA = {"User-Agent": "carnet-de-terrain/0.1 (prototype; offline-first naturalist notebook)"}


class Encyclopedia:
    def __init__(self, cache_dir: pathlib.Path, online: bool = True):
        self.dir = pathlib.Path(cache_dir) / "fiches"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.online = online

    def get(self, sci: str) -> dict:
        f = self.dir / (sci.replace(" ", "_") + ".json")
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8"))
            d["extract"] = re.sub(r"([’'])\s+", r"\1", d.get("extract", ""))
            return d
        empty = {"title": "", "extract": "", "url": ""}
        if not self.online:
            return empty
        data, final = self._from_page(sci)
        if final:
            f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    def lookup(self, names: list[str]) -> dict:
        """First article among `names` that really is about a living thing (avoids homonyms)."""
        for n in names:
            d = self.get(n)
            if d.get("extract") and LIVING.search(d["extract"][:400]):
                return d
        return {"title": "", "extract": "", "url": ""}

    def _from_page(self, sci: str) -> tuple[dict, bool]:
        """Read the introduction of the French Wikipedia article (the API is often rate-limited)."""
        from bs4 import BeautifulSoup
        url = "https://fr.wikipedia.org/wiki/" + urllib.parse.quote(sci.replace(" ", "_"))
        try:
            r = requests.get(url, headers=UA, timeout=30)
        except requests.RequestException:
            return {"title": "", "extract": "", "url": ""}, False
        if r.status_code == 404:
            return {"title": "", "extract": "", "url": ""}, True
        if not r.ok:
            return {"title": "", "extract": "", "url": ""}, False
        soup = BeautifulSoup(r.text, "html.parser")
        title = soup.find(id="firstHeading").get_text(" ", strip=True) if soup.find(id="firstHeading") else sci
        body = soup.select_one("div.mw-parser-output")
        intro = body.find("section") if body is not None and body.find("section") is not None else body
        paras = []
        if intro is not None:
            for el in intro.find_all("p", recursive=False):
                if "noexcerpt" in (el.get("class") or []):
                    continue
                for sup in el.find_all(["sup", "style"]):
                    sup.decompose()
                t = el.get_text(" ", strip=True)
                if len(t) > 40:
                    paras.append(t)
        extract = " ".join(paras)
        extract = extract.replace(" ,", ",").replace(" .", ".").replace("( ", "(").replace(" )", ")")
        extract = re.sub(r"([’'])\s+", r"\1", extract)
        return {"title": title, "extract": extract[:1200], "url": r.url}, True
