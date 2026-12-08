"""Ce que l'agent fait, en direct : chaque étape, chaque planche peinte, chaque question.

En console, personne n'écoute et les questions passent par input(). L'appli locale (carnet/appli.py)
s'abonne pour tout afficher dans le navigateur, et répond aux questions avec la personne.

Événements émis (un dict avec "type") :
- etape   : title, detail, tool, seconds, et niveau=2 pour une sous-étape (Journal.log de l'agent, une étape finie)
- planche : n, fr, sci, rank, group, kind, confidence, time, fichiers, image, sonogram, audio, piste, doute
            (une planche peinte ou complétée ; image, sonogram et audio sont des chemins, "" s'il n'y en a pas ;
            piste : l'espèce la plus probable quand l'agent s'arrête au genre ou à la famille ;
            statut, niveau : le tampon et le niveau d'une espèce protégée ou menacée, carnet/statuts.py, "" sinon)
Questions (bloquantes) : `repondre(question)` ; voir carnet/questions.py pour leur forme.
"""
from __future__ import annotations

abonnes: list = []  # fonctions appelées avec chaque événement
repondre = None  # fonction(question: dict) -> réponse ; None : la question est posée dans la console


def emettre(type: str, **data):
    for f in list(abonnes):
        f({"type": type, **data})


def planche(e: dict):
    """Une entrée du carnet vient d'être peinte (aquarelle, portrait) ou d'avoir son chant."""
    emettre("planche", n=e["n"], fr=e["fr"], sci=e["sci"], rank=e["rank"], group=e["group"], kind=e["kind"],
            confidence=e["confidence"], time=e["time"], fichiers=[m.path.name for m in e["media"]],
            image=str(e.get("image") or ""), sonogram=str(e.get("sonogram") or ""), audio=str(e.get("audio") or ""),
            piste=e.get("piste") or "", doute=e.get("doute") or "",
            statut=(e.get("statut") or {}).get("tampon", ""), niveau=(e.get("statut") or {}).get("niveau", ""))
