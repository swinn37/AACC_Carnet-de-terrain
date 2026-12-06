"""Offline regional checklist: which species live in France, and their French names."""
from __future__ import annotations

import gzip
import pathlib
from functools import lru_cache

DATA = pathlib.Path(__file__).parent / "data" / "especes_france.tsv.gz"


class Checklist:
    def __init__(self, path: pathlib.Path = DATA):
        self.species: dict[str, dict] = {}
        self.genera: dict[str, int] = {}
        with gzip.open(path, "rt", encoding="utf-8") as f:
            next(f)
            for line in f:
                sci, fr, group, n = line.rstrip("\n").split("\t")
                self.species[sci.lower()] = {"sci": sci, "fr": fr, "group": group, "obs": int(n)}
                g = sci.split()[0].lower()
                self.genera[g] = self.genera.get(g, 0) + int(n)

    def get(self, sci: str) -> dict | None:
        return self.species.get(sci.lower())

    def has_genus(self, genus: str) -> bool:
        return genus.lower() in self.genera

    def french(self, sci: str) -> str:
        s = self.get(sci)
        return (s or {}).get("fr") or ""


@lru_cache(maxsize=1)
def load() -> Checklist:
    return Checklist()
