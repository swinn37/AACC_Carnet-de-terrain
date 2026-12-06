"""Build the offline regional checklist used by the agent (run once, online).

For every species observed in France on iNaturalist (research or needs-id), keep
its scientific name, French common name, iconic group and number of observations.
The result ships with the app, so the walk itself is analysed fully offline.
"""
import gzip, sys, time, pathlib, requests

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "carnet/data/especes_france.tsv.gz")
URL = "https://api.inaturalist.org/v1/observations/species_counts"
S = requests.Session(); S.headers["User-Agent"] = "carnet-de-terrain-checklist/0.1"
rows, page = [], 1
while True:
    for attempt in range(4):
        try:
            r = S.get(URL, params={"place_id": 6753, "verifiable": "true", "per_page": 500, "page": page, "locale": "fr"}, timeout=60)
            r.raise_for_status(); break
        except Exception as e:
            print("retry", page, e); time.sleep(3 * (attempt + 1))
    res = r.json()["results"]
    if not res: break
    for it in res:
        t = it["taxon"]
        if it["count"] < 2 or t.get("rank") != "species": continue
        rows.append("\t".join([t["name"], (t.get("preferred_common_name") or "").replace("\t", " "),
                               t.get("iconic_taxon_name") or "", str(it["count"])]))
    print(page, len(rows), flush=True); page += 1; time.sleep(1)
OUT.parent.mkdir(parents=True, exist_ok=True)
with gzip.open(OUT, "wt", encoding="utf-8") as f:
    f.write("scientific\tfrench\tgroup\tobs_france\n" + "\n".join(rows) + "\n")
print("wrote", OUT, len(rows))
