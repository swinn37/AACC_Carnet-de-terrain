"""Build the offline "where and when" table used by the agent (run once, online).

For every species observed in France on iNaturalist up to the end of 2025, count its
observations in each month and in each cell of a 1° x 1.5° grid over France. The agent
uses them to favour the species that are usually seen at that place and in that season.
Observations from 2026 are left out on purpose: they serve to check the agent (tools/eval_photos.py).

    python tools/build_frequences.py [carnet/data/frequences.tsv.gz]
"""
import gzip, sys, time, pathlib, requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from carnet.checklist import cell_of, load  # noqa: E402

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "carnet/data/frequences.tsv.gz")
URL = "https://api.inaturalist.org/v1/observations/species_counts"
BASE = {"place_id": 6753, "verifiable": "true", "d2": "2025-12-31", "per_page": 500}
S = requests.Session(); S.headers["User-Agent"] = "carnet-de-terrain-checklist/0.1"


def counts(**params) -> dict[str, int]:
    out, page = {}, 1
    while True:
        for attempt in range(5):
            try:
                r = S.get(URL, params={**BASE, **params, "page": page}, timeout=60)
                r.raise_for_status(); break
            except Exception as e:
                print("retry", params, page, e, flush=True); time.sleep(5 * (attempt + 1))
        res = r.json()["results"]
        out.update({it["taxon"]["name"]: it["count"] for it in res if it["taxon"].get("rank") == "species"})
        time.sleep(1)
        if len(res) < BASE["per_page"]:
            return out
        page += 1


known = load().species
months = {sci: [0] * 12 for sci in known}
for m in range(1, 13):
    for sci, n in counts(month=m).items():
        if sci.lower() in months:
            months[sci.lower()][m - 1] = n
    print("mois", m, flush=True)
cells: dict[str, dict[str, int]] = {}
for lat in range(41, 52):
    for lon in [x * 1.5 for x in range(-4, 7)]:
        key = cell_of(lat + 0.5, lon + 0.75)
        got = counts(swlat=lat, nelat=lat + 1, swlng=lon, nelng=lon + 1.5)
        for sci, n in got.items():
            if sci.lower() in known:
                cells.setdefault(sci.lower(), {})[key] = n
        print("case", key, len(got), flush=True)
OUT.parent.mkdir(parents=True, exist_ok=True)
with gzip.open(OUT, "wt", encoding="utf-8") as f:
    f.write("scientific\tmois_1_12\tcases\n")
    for sci, ref in known.items():
        c = cells.get(sci, {})
        if any(months[sci]) or c:
            f.write(f"{ref['sci']}\t{','.join(map(str, months[sci]))}\t{';'.join(f'{k}:{n}' for k, n in sorted(c.items()))}\n")
print("wrote", OUT)
