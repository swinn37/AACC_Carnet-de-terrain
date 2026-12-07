"""Carnet de terrain: turn a walk (photos + sound recordings) into an illustrated naturalist notebook.

    python -m carnet ma-balade/ --sortie carnet/ --llm ollama:ministral-3:8b
"""
from __future__ import annotations

import argparse
import html
import pathlib
import re
import sys
import time

from . import agent, render


def main():
    # Windows : une console en cp1252 ne sait pas écrire « → » ni l'espace fine ; on force l'UTF-8.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(prog="carnet", description="Carnet de terrain : ta balade devient un carnet naturaliste illustré.")
    ap.add_argument("balade", help="dossier contenant les photos (JPEG avec GPS) et les enregistrements (mp3, wav, m4a...)")
    ap.add_argument("--sortie", default="sortie", help="dossier de sortie (défaut : sortie/)")
    ap.add_argument("--llm", default="ollama:ministral-3:8b",
                    help="modèle d'écriture : ollama:<modèle>, gguf:<fichier.gguf> ou none (défaut : ollama:ministral-3:8b)")
    ap.add_argument("--vision", default="auto",
                    help="relecture des photos douteuses : ollama:<modèle>, gguf:<modèle>.gguf,<mmproj>.gguf ou none "
                         "(défaut : le modèle d'écriture s'il tourne dans Ollama)")
    ap.add_argument("--lieu", default=None, help="nom du lieu affiché en titre (sinon : le premier lieu-dit traversé)")
    ap.add_argument("--cache", default=None, help="dossier du cache hors-ligne (tuiles, fiches, portraits)")
    ap.add_argument("--hors-ligne", action="store_true", help="n'utiliser que le cache, aucune connexion")
    ap.add_argument("--peinture", default="auto", choices=["auto", "ia", "opencv"],
                    help="aquarelles : ia (FLUX.2 [klein] 4B sur une carte NVIDIA), opencv (filtre classique) ou auto "
                         "(l'IA si la carte graphique a la place, sinon le filtre ; défaut)")
    ap.add_argument("--pdf", action="store_true", help="imprimer aussi le carnet en PDF A4 (avec Edge, Chrome ou Chromium déjà installé)")
    ap.add_argument("--url-sons", default=None, metavar="URL",
                    help="adresse en ligne du dossier des enregistrements : dans le PDF, chaque chant reçoit un QR code pour l'écouter")
    ap.add_argument("--collection", default=None, metavar="DOSSIER",
                    help="dossier de ta collection d'espèces, qui retient toutes tes balades (défaut : collection/ dans le cache)")
    ap.add_argument("--sans-questions", action="store_true",
                    help="ne rien demander : l'agent garde ses doutes dans le carnet (c'est aussi le cas hors d'une console)")
    a = ap.parse_args()

    if a.vision == "auto":
        a.vision = a.llm if a.llm.startswith("ollama:") else None
    elif a.vision == "none":
        a.vision = None
    t = time.time()
    c = agent.run(a.balade, a.sortie, llm_spec=a.llm, lieu=a.lieu, cache_dir=a.cache, online=not a.hors_ligne,
                  vision_check=a.vision, poser=not a.sans_questions and sys.stdin.isatty(), peinture=a.peinture,
                  collection_dir=a.collection)
    credits = pathlib.Path(a.balade) / "CREDITS.md"
    credits_html = ""
    if credits.exists():
        rows = [r for r in credits.read_text(encoding="utf-8").splitlines() if r.startswith("| ") and "---" not in r and "Fichier" not in r]
        credits_html = "Balade de démonstration : " + " ; ".join(
            html.escape(re.sub(r"\s*\|\s*", " · ", r.strip("| "))) for r in rows)
    out = pathlib.Path(a.sortie) / "carnet.html"
    render.render(c, str(out), credits_html)
    print(f"\nCarnet écrit : {out}  ({out.stat().st_size / 1e6:.1f} Mo, {time.time() - t:.0f} s au total)")
    print("Ta collection :", out.with_name("ma-collection.html"))
    if a.pdf:
        pdf = render.to_pdf(c, str(out.with_suffix(".pdf")), credits_html, a.url_sons)
        print("Carnet à imprimer :", pdf or "échec : il faut Edge, Chrome ou Chromium sur cet ordinateur")


if __name__ == "__main__":
    main()
