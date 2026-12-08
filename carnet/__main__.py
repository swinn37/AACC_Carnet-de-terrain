"""Carnet de terrain: turn a walk (photos + sound recordings) into an illustrated naturalist notebook.

    python -m carnet ma-balade/ --sortie carnet/ --llm ollama:ministral-3:8b
"""
from __future__ import annotations

import argparse
import pathlib
import sys
import time

from . import agent, anglais, partage, render, sciences, voix
from .llm import verifier_ollama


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
                    help="modèle qui enquête sur les doutes et écrit : ollama:<modèle>, gguf:<fichier.gguf> (écriture seule) ou none (défaut : ollama:ministral-3:8b)")
    ap.add_argument("--vision", default="auto",
                    help="deuxième avis visuel pendant l'enquête sur les doutes : ollama:<modèle>, gguf:<modèle>.gguf,<mmproj>.gguf ou none "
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
    ap.add_argument("--preparation", default=None, metavar="FICHIER",
                    help="la fiche de sortie préparée avant la balade (preparation.json, de python -m carnet.preparation) : le carnet "
                         "compare ce qu'elle annonçait à ce que tu as vu (sinon : celle de ta collection pour ce jour et ce lieu)")
    ap.add_argument("--sans-questions", action="store_true",
                    help="ne rien demander : l'agent garde ses doutes dans le carnet (c'est aussi le cas hors d'une console)")
    ap.add_argument("--sans-voix", action="store_true",
                    help="ne pas lire le carnet à voix haute (sinon : Pocket TTS de Kyutai, en local, quelques minutes de plus)")
    ap.add_argument("--anglais", action="store_true",
                    help="ajouter la version anglaise du carnet, dans le même fichier (un lien Français · English en haut) : "
                         "le modèle local traduit chaque texte, les noms des espèces viennent d'iNaturalist "
                         "(moins d'une minute de plus sur carte graphique)")
    ap.add_argument("--partager", nargs="?", type=float, const=9.0, default=None, metavar="MO",
                    help="écrire aussi une copie à envoyer à un ami : un seul fichier, nommé avec le lieu et la date, "
                         "sans dépasser MO mégaoctets (défaut : 9, la limite la plus courante des messageries)")
    ap.add_argument("--sciences", action="store_true",
                    help="écrire aussi, dans sciences-participatives/, les observations sûres prêtes à importer sur iNaturalist, "
                         "Faune-France ou au format Darwin Core (GBIF, atlas) ; rien n'est envoyé")
    a = ap.parse_args()

    if a.vision == "auto":
        a.vision = a.llm if a.llm.startswith("ollama:") else None
    elif a.vision == "none":
        a.vision = None
    # Ollama arrêté ou modèle pas encore téléchargé : on le dit tout de suite, pas après trois minutes de travail
    for spec in dict.fromkeys(m for m in (a.llm, a.vision) if m and m.startswith("ollama:")):
        probleme = verifier_ollama(spec)
        if probleme:
            sys.exit(probleme)
    t = time.time()
    c = agent.run(a.balade, a.sortie, llm_spec=a.llm, lieu=a.lieu, cache_dir=a.cache, online=not a.hors_ligne,
                  vision_check=a.vision, poser=not a.sans_questions and sys.stdin.isatty(), peinture=a.peinture,
                  collection_dir=a.collection, preparation=a.preparation)
    credits_html = render.credits(a.balade)
    if not a.sans_voix:
        voix.lire_carnet(c, pathlib.Path(a.sortie) / "_atelier")
    if a.anglais:  # après la voix : son étape du journal est traduite aussi
        c["en"] = anglais.traduire(c, a.llm, a.cache or pathlib.Path.home() / ".cache" / "carnet-de-terrain")
    out = pathlib.Path(a.sortie) / "carnet.html"
    render.render(c, str(out), credits_html)
    if c.get("bilan"):
        print("\nLe bilan de la balade" + (" (lu à voix haute à la fin du carnet)" if (c.get("voix") or {}).get("bilan") else "")
              + " :\n  " + c["bilan"]["texte"])
    print(f"\nCarnet écrit : {out}  ({out.stat().st_size / 1e6:.1f} Mo, {time.time() - t:.0f} s au total)")
    print("Ta collection :", out.with_name("ma-collection.html"))
    if a.pdf:
        pdf = render.to_pdf(c, str(out.with_suffix(".pdf")), credits_html, a.url_sons)
        print("Carnet à imprimer :", pdf or "échec : il faut Edge, Chrome ou Chromium sur cet ordinateur")
        if pdf and c.get("en"):
            print("En anglais :", render.to_pdf(c, str(out.with_suffix(".en.pdf")), credits_html, a.url_sons, langue="en"))
    if a.partager is not None:
        r = partage.partager(out, max_mo=a.partager or None)
        print(f"Carnet à envoyer : {r['chemin']}  ({partage.mo(r['octets'])})")
    if a.sciences:
        r = sciences.exporter(sciences.depuis_entrees(c["entries"]), pathlib.Path(a.sortie) / sciences.DOSSIER,
                              c.get("lieu") or "", c["date"], a.balade)
        print("Sciences participatives :", sciences.resume(r))


if __name__ == "__main__":
    main()
