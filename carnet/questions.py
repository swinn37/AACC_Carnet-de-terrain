"""Quand l'agent doute, il te demande, puis il retient ta réponse pour les balades suivantes.

Les questions sont écrites par l'agent lui-même à partir des seuls faits (fichier, heure, candidats de
BioCLIP ou de BirdNET) : aucun modèle de langage n'intervient ici, donc rien d'inventé.

La mémoire est un petit fichier JSON dans le cache local (memoire.json), qui ne quitte pas la machine :
- « fichiers » : ta réponse pour une photo ou un enregistrement précis, repéré par son empreinte, pour ne
  jamais te reposer la même question ;
- « corrections » : « quand BioCLIP propose X, c'était Y », réutilisé sur les photos des balades suivantes,
  mais seulement là où BioCLIP doute, et en le signalant comme probable.
Pour tout oublier, il suffit d'effacer memoire.json.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import unicodedata
import webbrowser

from . import evenements
from .agent import MOIS, hhmm

ANIMAUX = {"Insecta", "Aves", "Arachnida", "Mammalia", "Reptilia", "Amphibia", "Actinopterygii"}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.strip().lower().replace("’", "'"))
    return "".join(c for c in s if not unicodedata.combining(c))


def _empreinte(path) -> str:
    return hashlib.sha1(pathlib.Path(path).read_bytes()).hexdigest()[:16]


def _date(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {MOIS[d.month - 1]}"


def _court(sci: str, cl) -> str:
    """Le nom français seul, avec sa majuscule, sinon le nom latin : pour le tableau de bord de l'agent."""
    fr = cl.french(sci)
    return fr[:1].upper() + fr[1:] if fr else sci


def _nom(sci: str, cl) -> str:
    fr = cl.french(sci)
    return f"{fr[:1].upper() + fr[1:]} ({sci})" if fr else sci


class Memoire:
    def __init__(self, cache):
        self.path = pathlib.Path(cache) / "memoire.json"
        m = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.fichiers: dict = m.get("fichiers", {})
        self.corrections: dict = m.get("corrections", {})

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"fichiers": self.fichiers, "corrections": self.corrections},
                                        ensure_ascii=False, indent=1), encoding="utf-8")


def resoudre(texte: str, cl) -> tuple[str, str] | None:
    """Nom tapé par la personne (latin ou français, accents facultatifs, le début du nom suffit)
    → (nom latin, rang), pris dans la liste des espèces de France ; None si rien ne correspond."""
    t = _norm(texte)
    if not t:
        return None
    s = cl.get(t)
    if s:
        return s["sci"], "espèce"
    fr = [s for s in cl.species.values() if s["fr"] and _norm(s["fr"]) == t]
    if not fr and cl.has_genus(t):
        return t.capitalize(), "genre"
    # ponytail: parcours linéaire des 30 000 noms, instantané à l'échelle d'une question
    fr = fr or [s for s in cl.species.values() if s["fr"] and _norm(s["fr"]).startswith(t)]
    if fr:
        return max(fr, key=lambda s: s["obs"])["sci"], "espèce"
    return None


def _taxo(d: dict, sci: str, cl) -> dict:
    """Règne, classe et ordre de l'espèce choisie, pour l'étiquette de la planche (Plante, Papillon...)."""
    ref = next((c for c in d.get("regional_top", []) if c["sci"] == sci), None)
    if ref:
        return {"group": ref["kingdom"], "class": ref["class"], "order": ref["order"]}
    g = (cl.get(sci) or {}).get("group", "")
    if g in ANIMAUX:
        new = {"group": "Animalia", "class": g, "order": ""}
    elif g in ("Plantae", "Fungi"):
        new = {"group": g, "class": "", "order": ""}
    elif g in ("Animalia", "Mollusca"):
        new = {"group": "Animalia", "class": "", "order": ""}
    else:
        return {}  # genre, ou groupe inconnu : on garde ce que BioCLIP avait vu
    same = d.get("class") == new["class"] if new["class"] else d.get("group") == new["group"]
    return {} if same else new


def _applique(d: dict, sci: str, rang: str, cl, toi: str, confiance: str = "sûr"):
    if sci != d["sci"]:
        d.update(_taxo(d, sci, cl))
        d.update({"sci": sci, "rank": rang, "alternatives": []})
    d["piste"] = None  # c'est ta réponse qui compte désormais
    d["confidence"] = confiance
    d["toi"] = toi


def _demande(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def _question_photo(d: dict, cl, regle: dict | None) -> tuple[str, str] | None:
    m = d["media"]
    cands = list(dict.fromkeys(([regle["sci"]] if regle else []) + [d["sci"]] + d["alternatives"]))[:4]
    if evenements.repondre:  # l'appli : la personne voit la photo et clique, ou tape un nom
        r = evenements.repondre({
            "type": "photo", "fichier": str(m.path), "heure": hhmm(m.time), "confiance": d["confidence"],
            "candidats": [{"sci": sci, "fr": cl.french(sci), "rang": d["rank"] if sci == d["sci"] else "",
                           "choix": sci == d["sci"], "correction": _date(regle["date"]) if regle and sci == regle["sci"] else ""}
                          for sci in cands]})
        if r in cands:
            return r, d["rank"] if r == d["sci"] else ("espèce" if cl.get(r) else "genre")
        return resoudre(r, cl) if r else None
    print(f"\n  ? Photo {m.path.name}, prise à {hhmm(m.time)} : BioCLIP 2 hésite (« {d['confidence']} »). Qu'as-tu vu ?")
    for i, sci in enumerate(cands, 1):
        rang = f", {d['rank']}" if sci == d["sci"] and d["rank"] != "espèce" else ""
        mark = ("  ← mon choix" if sci == d["sci"] else "") + \
               (f"  ← ta correction du {_date(regle['date'])}" if regle and sci == regle["sci"] else "")
        print(f"     {i}. {_nom(sci, cl)}{rang}{mark}")
    while True:
        r = _demande("    Numéro, ou un autre nom (français ou latin) ; v = voir la photo ; Entrée = je ne sais pas : ")
        if not r:
            return None
        if r.lower() == "v":
            webbrowser.open(m.path.resolve().as_uri())
            continue
        if r.isdigit() and 1 <= int(r) <= len(cands):
            sci = cands[int(r) - 1]
            return sci, d["rank"] if sci == d["sci"] else ("espèce" if cl.get(sci) else "genre")
        got = resoudre(r, cl)
        if got:
            print(f"    → {_nom(got[0], cl)}")
            return got
        print(f"    Je ne trouve pas « {r} » parmi les espèces de France.")


def _question_son(h: dict, cl) -> bool | None:
    m = h["media"]
    if evenements.repondre:
        from .birds import best_window
        r = evenements.repondre({"type": "son", "fichier": str(m.path), "heure": hhmm(m.time), "sci": h["sci"],
                                 "fr": cl.french(h["sci"]), "pourcent": round(h["best"] * 100),
                                 "debut": max(0, round(best_window(h)[1] - 1, 1)) if h.get("detections") else 0})
        return {"oui": True, "non": False}.get(r)
    print(f"\n  ? Enregistrement {m.path.name} ({hhmm(m.time)}) : BirdNET croit entendre "
          f"{_nom(h['sci'], cl)}, mais n'en est sûr qu'à {round(h['best'] * 100)} %.")
    while True:
        r = _demande("    Tu confirmes ? o = oui, n = non ; e = écouter ; Entrée = je ne sais pas : ").lower()
        if r == "e":
            webbrowser.open(m.path.resolve().as_uri())
        elif r in ("o", "oui"):
            return True
        elif r in ("n", "non"):
            return False
        elif not r:
            return None


def relire(seen: list[dict], heard: list[dict], cl, cache, poser: bool, bilan: dict | None = None) -> tuple[str, str]:
    """Passe en revue les identifications : réponse déjà connue, question si l'agent doute (et que
    `poser` le permet), ou doute gardé dans le carnet. Modifie `seen` et `heard` sur place ;
    renvoie le titre et le détail de l'étape pour le journal de l'agent. `bilan`, s'il est donné, reçoit les
    chiffres et chaque question posée avec ta réponse, pour le tableau de bord de l'agent (carnet/decisions.py)."""
    mem = Memoire(cache)
    today = dt.date.today().isoformat()
    n_q = confirmes = gardes = 0
    corriges, retires, souvenus, appris = [], [], [], []
    posees: list[dict] = []  # chaque question, ce que l'agent proposait et ta réponse

    def entete():
        if n_q == 1:
            print("\nJ'ai quelques doutes : réponds si tu sais, sinon appuie sur Entrée.")

    for d in sorted(seen, key=lambda d: d["media"].time):
        cle, old = _empreinte(d["media"].path), d.get("piste") or d["sci"]  # old : l'espèce que BioCLIP propose
        r = mem.fichiers.get(cle)  # déjà répondu pour cette photo : ta réponse prime, même si BioCLIP se croit sûr
        if r:
            souvenus.append(d["media"].path.name)
        elif d["confidence"] == "sûr" and d["rank"] == "espèce":
            continue
        else:
            regle = mem.corrections.get(old)
            choix = None
            if poser and d.get("demander", True):  # après une enquête, seulement si l'agent a jugé bon de te demander
                n_q += 1; entete()
                choix = _question_photo(d, cl, regle)
                posees.append({"fichier": d["media"].path.name, "heure": hhmm(d["media"].time), "genre": "photo",
                               "propose": _court(old, cl), "reponse": _court(choix[0], cl) if choix else "",
                               "issue": "je ne sais pas" if not choix else "confirmé" if choix[0] == old else "corrigé"})
            if choix:
                sci, rang = choix
                r = mem.fichiers[cle] = {"sci": sci, "rang": rang, "proposé": old, "fichier": d["media"].path.name,
                                         "date": today}
                if sci == old:
                    confirmes += 1
                    mem.corrections.pop(old, None)  # cette fois, BioCLIP avait raison
                else:
                    mem.corrections[old] = {"sci": sci, "rang": rang, "date": today}
                    corriges.append(f"{old} → {sci}")
                mem.save()
            elif regle and regle["sci"] != old:  # une autre photo m'a appris que X était en fait Y
                _applique(d, regle["sci"], regle["rang"], cl,
                          f" ; d'après ta correction du {_date(regle['date'])} (BioCLIP 2 proposait {old})", "probable")
                d["alternatives"] = [old]
                appris.append(f"{d['media'].path.name} : {old} → {regle['sci']}")
                continue
            else:
                gardes += 1
                continue
        fait = "confirmé" if r["sci"] == r["proposé"] else "corrigé"
        prop = "" if r["sci"] == r["proposé"] else f" (BioCLIP 2 proposait {r['proposé']})"
        _applique(d, r["sci"], r["rang"], cl, f" ; {fait} par toi le {_date(r['date'])}{prop}")

    for h in list(heard):
        cle = _empreinte(h["media"].path) + "|" + h["sci"]
        r = mem.fichiers.get(cle)
        if r:
            souvenus.append(h["media"].path.name)
        elif h["confidence"] == "sûr":
            continue
        elif poser and h.get("demander", True):
            n_q += 1; entete()
            oui = _question_son(h, cl)
            posees.append({"fichier": h["media"].path.name, "heure": hhmm(h["media"].time), "genre": "son",
                           "propose": _court(h["sci"], cl), "reponse": {True: "oui", False: "non"}.get(oui, ""),
                           "issue": {True: "confirmé", False: "écarté"}.get(oui, "je ne sais pas")})
            if oui is not None:
                r = mem.fichiers[cle] = {"sci": h["sci"] if oui else None, "proposé": h["sci"],
                                         "fichier": h["media"].path.name, "date": today}
                mem.save()
                confirmes += oui
        if not r:
            gardes += 1
        elif r["sci"]:
            h["confidence"], h["toi"] = "sûr", f" ; confirmé par toi le {_date(r['date'])}"
        else:
            heard.remove(h)
            retires.append(h["sci"])

    faits = []
    if confirmes:
        faits.append(f"{confirmes} identification(s) confirmée(s) par toi")
    if corriges:
        faits.append("corrigé par toi : " + ", ".join(corriges))
    if retires:
        faits.append("chant(s) écarté(s) à ta demande : " + ", ".join(retires))
    if souvenus:
        faits.append(f"{len(souvenus)} réponse(s) reprise(s) de ma mémoire, sans te reposer la question")
    if appris:
        faits.append("appliqué ce que tu m'as appris sur une autre photo, en le gardant probable : " + ", ".join(appris))
    if gardes:
        faits.append(f"{gardes} doute(s) gardé(s) dans le carnet" + ("" if poser else " (mode sans questions)"))
    if bilan is not None:
        bilan.update(poser=poser, posees=posees, confirmees=confirmes, corrigees=len(corriges), ecartees=len(retires),
                     souvenues=len(souvenus), apprises=len(appris), gardees=gardes)
    titre = ("Je te pose mes questions" if n_q else "Je me souviens de tes réponses" if souvenus or appris
             else "Je garde mes doutes pour le carnet")
    return titre, " ; ".join(faits) or "aucun doute : rien à te demander"
