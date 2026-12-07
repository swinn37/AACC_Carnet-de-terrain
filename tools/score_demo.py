"""Score the agent's identifications against the naturalists' own identifications.

    python tools/score_demo.py demo/balade-fontainebleau/ground_truth.json sortie/carnet.json

Two scores: the best lead ("piste", the species the agent prefers, even when it is not sure enough to
affirm it) and what the notebook affirms (a species, or only its genus, family... with the lead as a hint).
"""
import json
import sys


def main(truth_path, carnet_path):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    truth = json.load(open(truth_path, encoding="utf-8"))
    entries = json.load(open(carnet_path, encoding="utf-8"))
    by_file = {}
    for e in entries:
        for f in e["files"]:
            by_file.setdefault(f, []).append(e)
    rows, score = [], {"photos": [0, 0, 0], "sons": [0, 0, 0]}  # species ok, genus ok, total
    affirme = {"espèce": [0, 0], "genre": [0, 0], "plus haut": [0, 0]}  # right, wrong (family and above: not checked)
    for kind in ("photos", "sons"):
        for f, t in truth[kind].items():
            got = by_file.get(f, [])
            t = dict(t, sci=" ".join(t["sci"].split()[:2]))  # a subspecies counts as its species
            tg = t["sci"].split()[0]
            lead = [e.get("piste") or e["sci"] for e in got]
            exact = any(s == t["sci"] or (len(t["sci"].split()) == 1 and s.split()[0] == tg) for s in lead)
            genus = exact or any(s.split()[0] == tg for s in lead)
            for e in (got if kind == "photos" else []):  # ce que le carnet affirme d'une photo (un chant reste à l'espèce)
                if e["rank"] == "espèce":
                    affirme["espèce"][not (e["sci"] == t["sci"] or (len(t["sci"].split()) == 1 and e["sci"].split()[0] == tg))] += 1
                elif e["rank"] == "genre":
                    affirme["genre"][e["sci"] != tg] += 1
                else:
                    affirme["plus haut"][0] += 1
            score[kind][0] += exact
            score[kind][1] += genus
            score[kind][2] += 1
            mark = ("✓ genre" if len(t["sci"].split()) == 1 else "✓ espèce") if exact else "≈ genre" if genus else "✗"
            shown = ", ".join(e["fr"] + " (*" + e["sci"] + "*)" + (f", {e['rank']}, piste *{e['piste']}*" if e.get("piste") else "") for e in got)
            rows.append(f"| {f} | {(t['fr'] + ' ') if t['fr'] else ''}(*{t['sci']}*) | {shown or '—'} | {', '.join(e['confidence'] for e in got)} | {mark} |")
    extra = [e for e in entries if e["kind"] == "son" and not any(t["sci"] == e["sci"] for t in truth["sons"].values())]
    print("| Fichier | Identification des naturalistes (iNaturalist) | Identification de l'agent | Certitude affichée | Meilleure piste |")
    print("|---|---|---|---|---|")
    print("\n".join(rows))
    p, s = score["photos"], score["sons"]
    print(f"\nPhotos : {p[0]}/{p[2]} justes à l'espèce, {p[1]}/{p[2]} au moins au genre (meilleure piste).")
    a = affirme
    print(f"Photos affirmées par le carnet : {a['espèce'][0]} espèce(s) juste(s), {a['espèce'][1]} fausse(s) ; {a['genre'][0]} genre(s) juste(s), "
          f"{a['genre'][1]} faux ; {a['plus haut'][0]} arrêt(s) à la famille ou plus haut.")
    print(f"Sons : {s[0]}/{s[2]} justes à l'espèce.")
    if extra:
        print("Espèces entendues en plus, non vérifiables : " + ", ".join(f"{e['fr']} (*{e['sci']}*)" for e in extra))


if __name__ == "__main__":
    main(*sys.argv[1:3])
