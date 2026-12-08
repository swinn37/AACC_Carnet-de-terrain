"""Ce que vaut « Le savais-tu ? » sur les espèces des quatre balades de démonstration.

Pour chaque espèce nommée à l'espèce ou au genre dans les carnets publiés (exemple/pc-rtx5080/<balade>-8b.json) : la
fiche et l'article Wikipédia (cache local, téléchargés une fois), puis l'agent comme dans le carnet : le choix du modèle,
sa phrase recopiée, la relecture mot à mot, la relecture du modèle, le repli. Écrit un rapport en Markdown : chaque
anecdote avec sa source, et chaque phrase refusée avec la raison.

    python tools/eval_savais.py [--llm ollama:ministral-3:8b] [--cache DOSSIER] [--sortie exemple/savais/essai.md]
"""
import argparse
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carnet import savais  # noqa: E402
from carnet.fiches import Encyclopedia  # noqa: E402
from carnet.llm import LLM  # noqa: E402

BALADES = ["fontainebleau", "camargue", "pyrenees", "fontainebleau-automne"]
ISSUES = {"redite": "recopiée par le modèle, relue", "refusee": "recopie refusée : la phrase de l'article citée",
          "citee": "citée telle quelle (sans modèle)", "aucune": "pas d'anecdote sûre", "sans_article": "pas d'article"}


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", default="ollama:ministral-3:8b")
    ap.add_argument("--cache", default=str(pathlib.Path.home() / ".cache" / "carnet-de-terrain"))
    ap.add_argument("--sortie", default=str(ROOT / "exemple" / "savais" / "essai-ministral-3-8b.md"))
    ap.add_argument("--hors-ligne", action="store_true", help="seulement ce qui est déjà dans le cache")
    a = ap.parse_args()
    cache = pathlib.Path(a.cache)
    enc, articles = Encyclopedia(cache, not a.hors_ligne), savais.Articles(cache, not a.hors_ligne)
    llm = LLM(a.llm, cache) if a.llm != "none" else None
    vues, lignes, bilan, secondes = set(), [], {k: 0 for k in ISSUES}, []
    for b in BALADES:
        for e in json.loads((ROOT / "exemple" / "pc-rtx5080" / f"{b}-8b.json").read_text(encoding="utf-8")):
            if e["rank"] not in ("espèce", "genre") or e["sci"] in vues:
                continue
            vues.add(e["sci"])
            noms = [e["sci"]] if e["rank"] == "espèce" else [f"{e['sci']} (plante)", f"{e['sci']} (genre)", e["sci"]]
            e["fiche"] = enc.lookup(noms)
            t, avant = time.time(), (llm.hits if llm else 0)
            s, comment = savais.anecdote(e, articles, llm)
            if llm and llm.hits == avant:  # du vrai calcul, pas une réponse reprise du cache
                secondes.append(time.time() - t)
            bilan[comment] += 1
            refus = e.get("savais_refus")
            lignes.append(f"### {e['fr']} (*{e['sci']}*) · {b}\n\n**{ISSUES[comment]}**"
                          + (f" — [{s['section'] or 'introduction'}]({s['url']})" if s else "") + "\n")
            if s:
                lignes.append(f"> {s['texte']}\n")
            if refus:
                lignes.append(f"Recopie du modèle, refusée ({refus['pourquoi']}) :\n\n> ~~{refus['redite']}~~\n\n"
                              f"Phrase de l'article : « {refus['source']} »\n")
            print(f"{e['sci']:<32} {comment:<12} {(s or {}).get('texte', '')[:90]}", flush=True)
    n = len(vues)
    tete = [f"# « Le savais-tu ? » : essai sur les {n} espèces des balades de démonstration\n",
            f"Modèle : {llm.name if llm else 'aucun (la règle)'} ; articles : Wikipédia FR (CC BY-SA), lus une fois puis "
            "gardés dans le cache local. Fait par `python tools/eval_savais.py`.\n",
            "| Issue | Espèces |", "|---|---|"] + [f"| {ISSUES[k]} | {v} |" for k, v in bilan.items()]
    if len(secondes) >= n / 2:  # un passage surtout repris du cache ne dit rien du temps
        tete.append(f"\nTemps sur ce poste : {sum(secondes) / len(secondes):.0f} s par espèce en moyenne "
                    + (f"({len(secondes)} espèces calculées sur {n}, le reste repris du cache)." if len(secondes) < n
                       else f"(les {n} espèces calculées, sans cache)."))
    out = pathlib.Path(a.sortie)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(tete) + "\n\n" + "\n".join(lignes), encoding="utf-8")
    print(bilan, out)


if __name__ == "__main__":
    main()
