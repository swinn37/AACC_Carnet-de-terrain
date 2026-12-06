"""Reference portraits for species that were heard but not photographed (birds).

The agent paints them in the same watercolor style, from an openly licensed
reference photo. Portraits are cached, so a pack for the common birds of
France can be prepared once and used offline.
"""
from __future__ import annotations

import json
import pathlib

import requests

OK_LICENSES = {"cc0", "cc-by", "cc-by-sa"}
UA = {"User-Agent": "carnet-de-terrain/0.1"}


class Portraits:
    def __init__(self, cache_dir: pathlib.Path, online: bool = True):
        self.dir = pathlib.Path(cache_dir) / "portraits"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.online = online

    def get(self, sci: str) -> dict | None:
        """Returns {"photo": path, "credit": str} or None."""
        meta = self.dir / (sci.replace(" ", "_") + ".json")
        if meta.exists():
            m = json.loads(meta.read_text(encoding="utf-8"))
            return m if m.get("photo") else None
        if not self.online:
            return None
        m = {}
        try:
            r = requests.get("https://api.inaturalist.org/v1/taxa", params={"q": sci, "rank": "species", "per_page": 1},
                             headers=UA, timeout=20)
            res = r.json().get("results", [])
            if res:
                tid = res[0]["id"]
                t = requests.get(f"https://api.inaturalist.org/v1/taxa/{tid}", headers=UA, timeout=20).json()["results"][0]
                photos = [tp["photo"] for tp in t.get("taxon_photos", [])[:12]]
                if not any((ph.get("license_code") or "").lower() in OK_LICENSES for ph in photos):
                    # fall back on the most appreciated freely licensed field photos of that species
                    obs = requests.get("https://api.inaturalist.org/v1/observations",
                                       params={"taxon_id": tid, "photo_license": "cc-by,cc-by-sa,cc0", "quality_grade": "research",
                                               "order_by": "votes", "per_page": 5}, headers=UA, timeout=20).json().get("results", [])
                    photos += [o["photos"][0] for o in obs if o.get("photos")]
                for ph in photos:
                    if (ph.get("license_code") or "").lower() in OK_LICENSES:
                        url = ph.get("large_url") or ph["url"].replace("square", "large")
                        img = self.dir / (sci.replace(" ", "_") + ".jpg")
                        img.write_bytes(requests.get(url, headers=UA, timeout=60).content)
                        m = {"photo": str(img), "credit": ph.get("attribution", ""), "license": ph["license_code"]}
                        break
        except (requests.RequestException, KeyError, ValueError):
            m = {}
        meta.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        return m or None
