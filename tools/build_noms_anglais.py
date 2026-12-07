"""Build the English common names of the species of France, for the English version of the notebook (run once, online).

Same query as tools/build_france_checklist.py, in English: for every species of carnet/data/especes_france.tsv.gz,
its English common name on iNaturalist when it has one. The notebook falls back to the scientific name otherwise.
"""
import gzip, sys, time, pathlib, requests

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "carnet/data/noms_anglais.tsv.gz")
LISTE = pathlib.Path("carnet/data/especes_france.tsv.gz")
URL = "https://api.inaturalist.org/v1/observations/species_counts"
S = requests.Session(); S.headers["User-Agent"] = "carnet-de-terrain-checklist/0.1"
with gzip.open(LISTE, "rt", encoding="utf-8") as f:
    especes = {line.split("\t")[0] for line in list(f)[1:]}
noms, page = {}, 1
while True:
    for attempt in range(4):
        try:
            r = S.get(URL, params={"place_id": 6753, "verifiable": "true", "per_page": 500, "page": page, "locale": "en"}, timeout=60)
            r.raise_for_status(); break
        except Exception as e:
            print("retry", page, e); time.sleep(3 * (attempt + 1))
    res = r.json()["results"]
    if not res: break
    for it in res:
        t = it["taxon"]
        nom = (t.get("preferred_common_name") or "").replace("\t", " ").strip()
        if t["name"] in especes and nom:
            noms[t["name"]] = nom
    print(page, len(noms), flush=True); page += 1; time.sleep(1)
OUT.parent.mkdir(parents=True, exist_ok=True)
with gzip.open(OUT, "wt", encoding="utf-8") as f:
    f.write("scientific\tenglish\n" + "".join(f"{s}\t{n}\n" for s, n in sorted(noms.items())))
print("wrote", OUT, len(noms))
