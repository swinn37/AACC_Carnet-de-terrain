"""Offline regional checklist: which species live in France, their French names,
and where and when each one is usually seen."""
from __future__ import annotations

import gzip
import math
import pathlib
from collections import Counter
from functools import lru_cache

DATA = pathlib.Path(__file__).parent / "data" / "especes_france.tsv.gz"
FREQ = pathlib.Path(__file__).parent / "data" / "frequences.tsv.gz"
SYN = pathlib.Path(__file__).parent / "data" / "synonymes.tsv"
SHRINK = 1000  # an area with few observations borrows this many "observations" from the whole of France


def cell_of(lat: float, lon: float) -> str:
    """Cell of the 1° x 1.5° grid used by data/frequences.tsv.gz (tools/build_frequences.py)."""
    return f"{math.floor(lat)}/{math.floor(lon / 1.5)}"


def around(lat: float, lon: float) -> list[str]:
    """The cell of the walk and its 8 neighbours: about 300 km across."""
    r, c = math.floor(lat), math.floor(lon / 1.5)
    return [f"{r + i}/{c + j}" for i in (-1, 0, 1) for j in (-1, 0, 1)]


class Checklist:
    def __init__(self, path: pathlib.Path = DATA, synonyms: bool = True):
        self.species: dict[str, dict] = {}
        self.genera: dict[str, int] = {}
        with gzip.open(path, "rt", encoding="utf-8") as f:
            next(f)
            for line in f:
                sci, fr, group, n = line.rstrip("\n").split("\t")
                self.species[sci.lower()] = {"sci": sci, "fr": fr, "group": group, "obs": int(n)}
                g = sci.split()[0].lower()
                self.genera[g] = self.genera.get(g, 0) + int(n)
        # old names still used by BirdNET and BioCLIP (Corvus monedula -> Coloeus monedula), tools/build_synonymes.py
        self.synonyms: dict[str, str] = {}
        if synonyms and SYN.exists():
            rows = SYN.read_text(encoding="utf-8").splitlines()[1:]
            self.synonyms = {old.lower(): new.lower() for old, new in (r.split("\t") for r in rows if r)}

    def get(self, sci: str) -> dict | None:
        key = sci.lower()
        return self.species.get(key) or self.species.get(self.synonyms.get(key, ""))

    def has_genus(self, genus: str) -> bool:
        return genus.lower() in self.genera

    def french(self, sci: str) -> str:
        s = self.get(sci)
        return (s or {}).get("fr") or ""

    def _frequencies(self):
        self.months: dict[str, list[int]] = {}
        self.cells: dict[str, dict[str, int]] = {}
        self.cell_total: Counter = Counter()
        self.total = sum(s["obs"] for s in self.species.values())
        if not FREQ.exists():
            return
        with gzip.open(FREQ, "rt", encoding="utf-8") as f:
            next(f)
            for line in f:
                sci, months, cells = line.rstrip("\n").split("\t")
                self.months[sci.lower()] = [int(x) for x in months.split(",")]
                c = {k: int(n) for k, n in (kv.split(":") for kv in cells.split(";") if kv)}
                self.cells[sci.lower()] = c
                self.cell_total.update(c)

    def prior(self, sci: str, lat: float | None = None, lon: float | None = None, month: int | None = None) -> float:
        """How likely this species is before looking at the photo or listening: its share of the observations
        made around the walk (or in all of France where the area has few), times how much more often it is
        seen in this season (the month and its two neighbours) than in an average season."""
        if not hasattr(self, "months"):
            self._frequencies()
        ref = self.get(sci)
        key = ref["sci"].lower()
        p = ref["obs"] / self.total
        if lat is not None and lon is not None and self.cells:
            cells = around(lat, lon)
            local = sum(self.cells.get(key, {}).get(k, 0) for k in cells)
            p = (local + SHRINK * p) / (sum(self.cell_total[k] for k in cells) + SHRINK)
        m = self.months.get(key)
        if month and m:
            p *= 4 * (m[month - 2] + m[month - 1] + m[month % 12] + 1) / (sum(m) + 4)
        return p


@lru_cache(maxsize=1)
def load() -> Checklist:
    return Checklist()
