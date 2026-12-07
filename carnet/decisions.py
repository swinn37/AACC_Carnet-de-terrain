"""Le tableau de bord de l'agent : ce qu'il a décidé lui-même, et pourquoi, pour la partie « Les décisions de
l'agent » du carnet (templates/carnet.html.j2) et pour l'appli.

Rien n'y est recalculé : les chiffres viennent de c["decisions"] (carnet/agent.py, questions.py, voix.py) et
chaque dossier d'enquête rassemble les étapes du journal qui portent son « obs » (carnet/enquete.py), dans l'ordre
où le modèle a choisi ses outils. Un dossier est relié à sa planche par le fichier de la photo ou du chant.
"""
from __future__ import annotations

import pathlib
import re
from collections import Counter

OUTILS = {"regarder_de_plus_pres": "regarder de plus près", "avis_visuel": "deuxième avis visuel",
          "lieu_et_saison": "lieu et saison", "comparer": "comparer deux candidats", "reecouter": "réécouter le chant",
          "demander_au_promeneur": "te demander", "conclure": "conclure"}


REPONSES = {"confirmé": ("confirmation", "confirmations"), "corrigé": ("correction", "corrections"),
            "écarté": ("chant écarté", "chants écartés"), "je ne sais pas": ("« je ne sais pas »", "« je ne sais pas »")}


def accord(n: int, un: str, plusieurs: str) -> str:
    return un if n < 2 else plusieurs


def nom_modele(nom: str) -> str:
    """« ministral-3:8b » s'écrit Ministral 3 8B dans le carnet ; les autres modèles gardent leur nom."""
    m = re.fullmatch(r"ministral-3:(\d+)b(?:-.*)?", nom or "")
    return f"Ministral 3 {m[1]}B" if m else nom


def _fichiers(e: dict) -> list[str]:
    return [pathlib.Path(str(getattr(m, "path", m))).name for m in e.get("media", [])] or e.get("files", [])


def dossiers(journal: list[dict], entries: list[dict], outils: dict = OUTILS, regle: str = "ma règle") -> list[dict]:
    """Un dossier par observation examinée : d'où l'agent partait, chaque outil choisi avec son résultat en quelques
    mots, les refus des garde-fous, le verdict et la raison donnée par le modèle ; n : le numéro de sa planche.
    outils, regle : les noms des outils dans la langue du carnet (carnet/anglais.py pour l'anglais)."""
    par_obs: dict[tuple, dict] = {}
    for s in journal:
        o = s.get("obs")
        if s.get("niveau") != 2 or not o:
            continue
        d = par_obs.setdefault((o["fichier"], o["sci"]), dict(o, etapes=[], verdict="", issue="", taxon="", raison="",
                                                               question=False))
        if s.get("verdict") and not s.get("refuse"):
            d.update(verdict=s["verdict"], issue=s.get("issue", ""), taxon=s.get("taxon", ""), raison=s.get("raison", ""))
            if s.get("tool") == "conclure":
                continue  # la conclusion, c'est le tampon du dossier
        d["question"] |= bool(s.get("question"))
        d["etapes"].append({"outil": s.get("tool", ""), "nom": outils.get(s.get("tool", ""), regle),
                            "bref": s.get("bref") or s.get("detail", ""), "detail": s.get("detail", ""),
                            "refuse": bool(s.get("refuse"))})
    planche = {f: e["n"] for e in entries for f in _fichiers(e)}
    out = list(par_obs.values())
    for i, d in enumerate(out, 1):
        d["i"], d["n"] = i, planche.get(d["fichier"])
        d["verifications"] = sum(p["outil"] in OUTILS and p["outil"] != "conclure" for p in d["etapes"])
    return out


def tableau(c: dict, langue: str = "fr") -> dict | None:
    """Ce que montre la partie « Les décisions de l'agent » ; None pour un carnet fait avant elle.
    langue="en" : la même partie en anglais, pour la version anglaise du carnet (c["en"], carnet/anglais.py)."""
    D = c.get("decisions")
    if D is None:
        return None
    entries = c["entries"]
    if langue == "en":
        from .anglais import OUTILS as OUTILS_EN
        ds = dossiers(c.get("journal", []), entries, OUTILS_EN, "my rule")
    else:
        ds = dossiers(c.get("journal", []), entries)
    modele = nom_modele((c.get("modeles") or {}).get("texte", "")) if D.get("enquete") == "modèle" else ""
    etapes = [p for d in ds for p in d["etapes"]]
    verifs = Counter(p["outil"] for p in etapes if p["outil"] in OUTILS and p["outil"] != "conclure")
    refus = sum(p["refuse"] for p in etapes)
    verdicts = Counter(d["verdict"] for d in ds)
    doutes = D.get("doutes", len(ds))
    Q = D.get("questions") or {}
    posees = Q.get("posees", [])
    for d in ds:  # ta réponse, sur le dossier de la photo ou du chant
        d["reponse"] = next((q for q in posees if q["fichier"] == d["fichier"]), None)

    if langue == "en":
        tuiles = _tuiles_en(ds, D, Q, posees, modele, verifs, verdicts, refus, doutes, entries)
        return {"modele": modele, "tuiles": tuiles, "dossiers": ds,
                "par_planche": {n: [d for d in ds if d["n"] == n] for n in {d["n"] for d in ds if d["n"]}},
                "outils": [(OUTILS_EN[k], v) for k, v in verifs.most_common()], "max": max(verifs.values(), default=1),
                "questions": [q for q in posees if not any(d["reponse"] is q for d in ds)]}

    tuiles = []
    # 1. il enquête
    if ds:
        lignes = [f"{modele or 'Le modèle'} a choisi seul {sum(verifs.values())} "
                  f"{accord(sum(verifs.values()), 'vérification', 'vérifications')}, une à la fois, avant de conclure"]
        if verdicts["regle"]:
            lignes.append(f"{verdicts['regle']} fois, son budget d'outils épuisé, ma règle fixe a tranché")
        if D.get("enquete") == "repli":
            lignes.append("puis il n'a plus répondu : ma règle fixe pour le reste")
        tuiles.append({"titre": "J'enquête sur mes doutes", "chiffre": len(ds),
                       "unite": accord(len(ds), "doute examiné", "doutes examinés"), "lignes": lignes, "c": "blue"})
    else:
        lignes = (["Toutes les identifications étaient sûres : rien à examiner"] if not doutes else
                  ["Le modèle ne sait pas appeler d'outils : ma règle fixe les a tranchés"] if D.get("enquete") == "repli" else
                  ["Sans modèle d'enquête, ma règle fixe les a tranchés"])
        tuiles.append({"titre": "J'enquête sur mes doutes", "chiffre": doutes, "unite": accord(doutes, "doute", "doutes"),
                       "lignes": lignes, "c": "blue"})
    # 2. il n'affirme que ce qu'il mesure
    arrets = sum(e["rank"] != "espèce" for e in entries)
    lignes = ["une espèce n'est nommée que si elle atteint 70 %"]
    if refus:
        lignes.append(f"{refus} {accord(refus, 'demande', 'demandes')} de {modele or 'du modèle'} "
                      f"{accord(refus, 'refusée', 'refusées')} par mes garde-fous")
    if verdicts["remonte"]:
        lignes.append(f"{verdicts['remonte']} fois plus prudent que mes mesures, pour une raison trouvée par un outil")
    if D.get("hors_france"):
        lignes.append(f"{D['hors_france']} {accord(D['hors_france'], 'proposition écartée', 'propositions écartées')} : "
                      f"{accord(D['hors_france'], 'absente', 'absentes')} de France")
    tuiles.append({"titre": "Je n'affirme que ce que je mesure", "chiffre": arrets,
                   "unite": accord(arrets, "planche arrêtée avant l'espèce", "planches arrêtées avant l'espèce"),
                   "lignes": lignes, "c": "red"})
    # 3. il te demande, ou garde ses doutes
    if Q.get("poser"):
        n = len(posees)
        rep = Counter(q["issue"] for q in posees)
        lignes = [f"{k} {accord(k, 'choisie', 'choisies')} par {modele} au fil de l'enquête"
                  for k in [sum(d["question"] for d in ds)] if k and modele]
        lignes += (["tes réponses : " + ", ".join(f"{v} {accord(v, *REPONSES[k])}" for k, v in rep.items())] if rep
                   else ["je n'ai rien eu à te demander"])
        if Q.get("souvenues"):
            lignes.append(f"{Q['souvenues']} {accord(Q['souvenues'], 'réponse reprise', 'réponses reprises')} de ma mémoire, "
                          "sans te reposer la question")
        tuiles.append({"titre": "Je te demande", "chiffre": n, "unite": accord(n, "question", "questions"), "lignes": lignes,
                       "c": "ochre"})
    else:
        g = Q.get("gardees", 0)
        tuiles.append({"titre": "Je garde mes doutes", "chiffre": g, "unite": accord(g, "doute signalé", "doutes signalés"),
                       "lignes": ["carnet fait sans toi : je n'ai rien demandé",
                                  "chaque doute est écrit sur sa planche, avec ma piste"], "c": "ochre"})
    # 4. il se relit
    relues = [e for e in entries if "ratees" in e]
    refaites = sum(e["ratees"] >= 1 for e in relues)
    phrases, voix = D.get("phrases_retirees", 0), D.get("voix_relues")
    lignes = []
    if relues:
        filtre = sum(e["ratees"] >= 2 for e in relues)
        lignes.append(f"{len(relues)} aquarelles relues par BioCLIP : {refaites} {accord(refaites, 'refaite', 'refaites')}"
                      + (f", dont {filtre} au filtre classique" if filtre else ""))
    if D.get("textes"):
        lignes.append(f"{D['textes']} textes vérifiés contre les faits : {phrases} "
                      f"{accord(phrases, 'phrase retirée', 'phrases retirées')}")
    if voix is not None:
        lignes.append(f"ma voix réécoutée par Whisper : {voix} {accord(voix, 'phrase relue', 'phrases relues')}")
    n = refaites + phrases + (voix or 0)
    tuiles.append({"titre": "Je me relis", "chiffre": n, "unite": accord(n, "correction", "corrections"),
                   "lignes": lignes or ["rien à corriger"], "c": "green"})

    return {"modele": modele, "tuiles": tuiles, "dossiers": ds, "par_planche": {n: [d for d in ds if d["n"] == n] for n in {d["n"] for d in ds if d["n"]}},
            "outils": [(OUTILS[k], v) for k, v in verifs.most_common()], "max": max(verifs.values(), default=1),
            "questions": [q for q in posees if not any(d["reponse"] is q for d in ds)]}


REPONSES_EN = {"confirmé": ("confirmation", "confirmations"), "corrigé": ("correction", "corrections"),
               "écarté": ("song discarded", "songs discarded"), "je ne sais pas": ("“I don't know”", "“I don't know”")}


def _tuiles_en(ds, D, Q, posees, modele, verifs, verdicts, refus, doutes, entries) -> list[dict]:
    """Les quatre comportements de l'agent, en anglais : mêmes chiffres que tableau() en français."""
    def pl(n, un, plusieurs):
        return un if n == 1 else plusieurs
    tuiles = []
    if ds:
        n = sum(verifs.values())
        lignes = [f"{modele or 'The model'} chose {n} {pl(n, 'check', 'checks')} on its own, one at a time, before concluding"]
        if verdicts["regle"]:
            lignes.append(f"{verdicts['regle']} {pl(verdicts['regle'], 'time', 'times')}, with its tool budget spent, "
                          "my fixed rule decided")
        if D.get("enquete") == "repli":
            lignes.append("then it stopped answering: my fixed rule for the rest")
        tuiles.append({"titre": "I investigate my doubts", "chiffre": len(ds),
                       "unite": pl(len(ds), "doubt examined", "doubts examined"), "lignes": lignes, "c": "blue"})
    else:
        lignes = (["All identifications were certain: nothing to examine"] if not doutes else
                  ["The model cannot call tools: my fixed rule decided them"] if D.get("enquete") == "repli" else
                  ["Without an investigation model, my fixed rule decided them"])
        tuiles.append({"titre": "I investigate my doubts", "chiffre": doutes, "unite": pl(doutes, "doubt", "doubts"),
                       "lignes": lignes, "c": "blue"})
    arrets = sum(e["rank"] != "espèce" for e in entries)
    lignes = ["a species is named only if it reaches 70%"]
    if refus:
        lignes.append(f"{refus} {pl(refus, 'request', 'requests')} from {modele or 'the model'} refused by my guardrails")
    if verdicts["remonte"]:
        lignes.append(f"{verdicts['remonte']} {pl(verdicts['remonte'], 'time', 'times')} more cautious than my "
                      "measurements, for a reason found by a tool")
    if D.get("hors_france"):
        k = D["hors_france"]
        lignes.append(f"{k} {pl(k, 'suggestion', 'suggestions')} discarded: not found in France")
    tuiles.append({"titre": "I only claim what I measure", "chiffre": arrets,
                   "unite": pl(arrets, "plate stopped before species", "plates stopped before species"),
                   "lignes": lignes, "c": "red"})
    if Q.get("poser"):
        n = len(posees)
        rep = Counter(q["issue"] for q in posees)
        lignes = [f"{k} chosen by {modele} during the investigation" for k in [sum(d["question"] for d in ds)] if k and modele]
        lignes += (["your answers: " + ", ".join(f"{v} {pl(v, *REPONSES_EN[k])}" for k, v in rep.items())] if rep
                   else ["I had nothing to ask you"])
        if Q.get("souvenues"):
            k = Q["souvenues"]
            lignes.append(f"{k} {pl(k, 'answer', 'answers')} taken from my memory, without asking you again")
        tuiles.append({"titre": "I ask you", "chiffre": n, "unite": pl(n, "question", "questions"), "lignes": lignes,
                       "c": "ochre"})
    else:
        g = Q.get("gardees", 0)
        tuiles.append({"titre": "I keep my doubts", "chiffre": g, "unite": pl(g, "doubt flagged", "doubts flagged"),
                       "lignes": ["notebook made without you: I asked nothing",
                                  "each doubt is written on its plate, with my lead"], "c": "ochre"})
    relues = [e for e in entries if "ratees" in e]
    refaites = sum(e["ratees"] >= 1 for e in relues)
    phrases, voix = D.get("phrases_retirees", 0), D.get("voix_relues")
    lignes = []
    if relues:
        filtre = sum(e["ratees"] >= 2 for e in relues)
        lignes.append(f"{len(relues)} watercolours reread by BioCLIP: {refaites} redone"
                      + (f", {filtre} of them with the classic filter" if filtre else ""))
    if D.get("textes"):
        lignes.append(f"{D['textes']} texts checked against the facts: {phrases} {pl(phrases, 'sentence', 'sentences')} removed")
    if voix is not None:
        lignes.append(f"the French voice listened to again by Whisper: {voix} {pl(voix, 'sentence', 'sentences')} redone")
    n = refaites + phrases + (voix or 0)
    tuiles.append({"titre": "I check what I wrote", "chiffre": n, "unite": pl(n, "correction", "corrections"),
                   "lignes": lignes or ["nothing to correct"], "c": "green"})
    return tuiles
