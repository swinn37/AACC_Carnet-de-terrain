"""Ce que vaut la liste des espèces attendues, sur les trois balades de démonstration.

1. Parmi les espèces vraiment vues ou entendues (demo/<balade>/ground_truth.json, identifiées par les naturalistes),
   combien sont dans la liste iNaturalist de la zone, et combien dans ses N premières : à 5 km avec iNaturalist (observations jusqu'à la veille), et dans
   la zone d'environ 100 km de la liste hors-ligne.
2. « Attendu, vu » : la fiche de la démo (demo/<balade>/preparation.json) face au carnet publié
   (exemple/pc-rtx5080/<balade>-8b.json), comme le carnet le fera au retour.

    python tools/eval_preparation.py [--cache DOSSIER] [--n 25]
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carnet import checklist, ingest, preparation as P  # noqa: E402

BALADES = ["fontainebleau", "camargue", "pyrenees"]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(pathlib.Path.home() / ".cache" / "carnet-de-terrain"))
    ap.add_argument("--n", type=int, default=25)
    a = ap.parse_args()
    cl = checklist.load()
    print(f"| Balade | Espèces de la balade | Dans la liste iNaturalist à 5 km | Dans ses {a.n} premières "
          f"| Dans les {a.n} premières, liste hors-ligne (100 km) |")
    print("|---|---|---|---|---|")
    for b in BALADES:
        d = ROOT / "demo" / f"balade-{b}"
        walk = ingest.scan(str(d))
        (lat, lon), jour = walk.centre, walk.start.date()
        gt = json.loads((d / "ground_truth.json").read_text(encoding="utf-8"))
        vrai = {(cl.get(v["sci"]) or {}).get("sci", v["sci"]) for part in gt.values() for v in part.values() if v.get("sci")}
        res, tout = [], "hors-ligne"
        for comptes in (P.observations_inat(lat, lon, jour, 5, a.cache), P.observations_locales(lat, lon, jour, cl)):
            if comptes is None:
                res.append("hors-ligne")
                continue
            ranges = [cl.get(s)["sci"] for s, _ in sorted(comptes.items(), key=lambda x: -x[1]) if cl.get(s)]
            res.append(str(len(vrai & set(ranges[:a.n]))))
            if len(res) == 1:
                tout = f"{len(vrai & set(ranges))} (sur {len(ranges)} espèces)"
        print(f"| {b} | {len(vrai)} | {tout} | {res[0]} | {res[1]} |")
    print()
    for b in BALADES:
        prep, carnet = ROOT / "demo" / f"balade-{b}" / "preparation.json", ROOT / "exemple" / "pc-rtx5080" / f"{b}-8b.json"
        if prep.exists() and carnet.exists():
            p = json.loads(prep.read_text(encoding="utf-8"))
            att = P.comparer(p, json.loads(carnet.read_text(encoding="utf-8")), cl)
            print(f"{b} — à guetter : {', '.join(e['fr'] for e in p['paris'])}")
            print(f"    attendu, vu : {P.bilan(att)}")
            print(f"    paris tenus : {', '.join(e['fr'] for e in att['paris'] if e['vue']) or 'aucun'}")


if __name__ == "__main__":
    main()
