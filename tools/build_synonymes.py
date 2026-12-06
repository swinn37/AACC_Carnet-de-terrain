"""Build the table of old bird names (run once, online, with BioCLIP and BirdNET installed).

BirdNET and BioCLIP 2 learned some birds under names iNaturalist has since changed: the jackdaw
is Corvus monedula for them and Coloeus monedula in the checklist, the wren Troglodytes troglodytes
and Nannus troglodytes. For every name of theirs that is missing from the checklist but shares its
species name and family with a bird of France, ask iNaturalist which current species it stands for.

    python tools/build_synonymes.py [carnet/data/synonymes.tsv]
"""
import pathlib, sys, time, requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from carnet import birds, checklist  # noqa: E402
from carnet.vision import PhotoIdentifier  # noqa: E402

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "carnet/data/synonymes.tsv")
cl = checklist.Checklist(synonyms=False)
tol = [n[0] for n in PhotoIdentifier().clf.txt_names]  # kingdom ... family, genus, epithet
family = {t[5]: t[4] for t in tol if t[2] == "Aves"}
names = {f"{t[5]} {t[6]}" for t in tol if t[2] == "Aves"}
names |= {x.split("_")[0] for x in birds.BirdListener().analyzer.labels}
by_epithet: dict[str, list[str]] = {}
for s in cl.species.values():
    if s["group"] == "Aves" and " " in s["sci"]:
        by_epithet.setdefault(s["sci"].split()[1], []).append(s["sci"])
todo = sorted(n for n in names if " " in n and not cl.get(n) and family.get(n.split()[0]) and
              any(family.get(f.split()[0], family[n.split()[0]]) == family[n.split()[0]] for f in by_epithet.get(n.split()[1], [])))
print(len(todo), "noms à vérifier", flush=True)
S = requests.Session(); S.headers["User-Agent"] = "carnet-de-terrain-checklist/0.1"
rows = []
for n in todo:
    r = S.get("https://api.inaturalist.org/v1/taxa", params={"q": n, "rank": "species", "per_page": 1}, timeout=60).json()["results"]
    if r and r[0].get("matched_term") == n and r[0]["name"] != n and cl.get(r[0]["name"]):
        rows.append(f"{n}\t{r[0]['name']}")
        print(rows[-1], flush=True)
    time.sleep(1)
OUT.write_text("ancien_nom\tnom_inaturalist\n" + "\n".join(rows) + "\n", encoding="utf-8")
print("wrote", OUT, len(rows))
