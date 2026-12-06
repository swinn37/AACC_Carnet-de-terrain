"""Score the agent's identifications against the naturalists' own identifications.

    python tools/score_demo.py demo/balade-fontainebleau/ground_truth.json sortie/carnet.json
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
    for kind in ("photos", "sons"):
        for f, t in truth[kind].items():
            got = by_file.get(f, [])
            t = dict(t, sci=" ".join(t["sci"].split()[:2]))  # a subspecies counts as its species
            tg = t["sci"].split()[0]
            exact = any(e["sci"] == t["sci"] or (len(t["sci"].split()) == 1 and e["sci"].split()[0] == tg) for e in got)
            genus = exact or any(e["sci"].split()[0] == tg for e in got)
            score[kind][0] += exact
            score[kind][1] += genus
            score[kind][2] += 1
            mark = ("✓ genre" if len(t["sci"].split()) == 1 else "✓ espèce") if exact else "≈ genre" if genus else "✗"
            rows.append(f"| {f} | {t['fr'] or ''} (*{t['sci']}*) | {', '.join(e['fr'] + ' (*' + e['sci'] + '*)' for e in got) or '—'} | {', '.join(e['confidence'] for e in got)} | {mark} |")
    extra = [e for e in entries if e["kind"] == "son" and not any(t["sci"] == e["sci"] for t in truth["sons"].values())]
    print("| Fichier | Identification des naturalistes (iNaturalist) | Identification de l'agent | Certitude affichée | Résultat |")
    print("|---|---|---|---|---|")
    print("\n".join(rows))
    p, s = score["photos"], score["sons"]
    print(f"\nPhotos : {p[0]}/{p[2]} justes à l'espèce, {p[1]}/{p[2]} au moins au genre.")
    print(f"Sons : {s[0]}/{s[2]} justes à l'espèce.")
    if extra:
        print("Espèces entendues en plus, non vérifiables : " + ", ".join(f"{e['fr']} (*{e['sci']}*)" for e in extra))


if __name__ == "__main__":
    main(*sys.argv[1:3])
