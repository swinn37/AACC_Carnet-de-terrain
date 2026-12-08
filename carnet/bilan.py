"""Le bilan de la balade : ses trois moments forts, choisis par l'agent, écrits d'après les faits et lus à voix haute
à la fin du carnet (et dans l'appli, quand le travail est fini).

L'agent passe en revue les rencontres qui peuvent compter, chacune avec ce qui la rend marquante d'après les faits :
une première fois pour ta collection, une surprise que ta fiche de sortie n'annonçait pas, un pari tenu, une espèce
vue et entendue, un doute que l'enquête a tranché, le même endroit qu'une autre balade, l'espèce la moins observée
du coin à cette saison, un chant très net. Le modèle local (Ministral, par appels d'outils) en retient trois et, pour
chacune, la raison parmi celles-là : un numéro qui n'est pas une rencontre est refusé, une raison que les faits ne
confirment pas aussi (la rencontre reste, avec sa vraie raison). Le code écrit ensuite chaque phrase : le modèle
choisit, il n'écrit rien qu'il pourrait inventer. Sans modèle, ou s'il ne sait pas appeler d'outils, une règle fixe
choisit (la raison la plus forte, en variant les raisons et les groupes).

    c["bilan"] = choisir(c, llm, J, cl, lat, lon, mois)   # dans agent.run, après la collection et les saisons
"""
from __future__ import annotations

import json
import re
import statistics
import urllib.error

from . import anglais

MOMENTS = 3
BUDGET = 10  # appels d'outils, en tout
LISTE = 10   # rencontres montrées au modèle, au plus
RAISONS = ("premiere", "surprise", "pari", "vue_et_entendue", "enquete", "saison", "rare", "chant", "rencontre")
# le tampon de la carte du moment (la première fois a le sien : « Première fois ! », « Premier chant »...)
ETIQUETTES = {"surprise": ("Surprise", "Surprise"), "pari": ("Pari tenu", "Bet won"),
              "vue_et_entendue": ("Vue et entendue", "Seen and heard"), "enquete": ("Doute tranché", "Doubt settled"),
              "saison": ("Même endroit", "Same spot"), "rare": ("La plus rare", "The rarest"),
              "chant": ("Chant très net", "Very clear song"), "rencontre": ("Rencontre", "Encounter")}
PREMIERES = {"Première fois !": "First time!", "Premier chant": "First song", "Première photo": "First photo"}
ORDINAUX = {1: [""], 2: ["D'abord", "Enfin"], 3: ["D'abord", "Ensuite", "Enfin"]}
ORDINALS = {1: [""], 2: ["First", "Finally"], 3: ["First", "Then", "Finally"]}
NOMBRE = {1: ("Mon moment fort", "My highlight"), 2: ("Mes deux moments forts", "My two highlights"),
          3: ("Mes trois moments forts", "My three highlights")}

SYSTEME = (
    "Tu es l'agent naturaliste de « Carnet de terrain », qui tourne sur l'ordinateur du promeneur. Le carnet de sa "
    "balade est écrit ; il se termine par un bilan lu à voix haute, avec les trois moments forts de la balade, et c'est "
    "toi qui les choisis. Appelle « rencontres » pour voir les rencontres qui peuvent compter et leurs raisons possibles, "
    "« planche » si tu veux le détail de l'une d'elles, puis « retenir » trois fois (un numéro de planche et une raison "
    "parmi les siennes), et termine par « conclure ». Règles : 1) ne retiens que des numéros donnés par « rencontres » ; "
    "2) préfère ce qui rend cette balade unique pour lui (une première fois, une surprise, une espèce rare) à une simple "
    "rencontre ; 3) varie les raisons et, si tu peux, les groupes (oiseaux, plantes, insectes) ; 4) tu n'écris aucune "
    "phrase : je les écris moi-même d'après les faits.")


def _fn(name, description, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": props or {}, "required": required if required is not None else list(props or {})}}}


OUTILS = {
    "rencontres": _fn("rencontres", "Les rencontres de la balade qui peuvent compter dans le bilan : numéro de planche, "
                      "heure, lieu-dit, nom, groupe, et les raisons que les faits confirment."),
    "planche": _fn("planche", "Le détail d'une rencontre : sa note, sa certitude, et ce que disent les faits de chaque raison.",
                   {"n": {"type": "integer", "description": "numéro de planche donné par « rencontres »"}}),
    "retenir": _fn("retenir", "Retient une rencontre comme moment fort du bilan, avec la raison de ce choix.",
                   {"n": {"type": "integer", "description": "numéro de planche donné par « rencontres »"},
                    "raison": {"type": "string", "enum": list(RAISONS), "description":
                               "premiere : une première fois pour sa collection ; surprise : absente de ma fiche de sortie ; "
                               "pari : un de mes paris d'avant la balade, tenu ; vue_et_entendue : sur une photo et dans un "
                               "enregistrement ; enquete : un doute que mon enquête a tranché ; saison : au même endroit "
                               "qu'une autre balade ; rare : la moins observée du coin à cette saison ; chant : un chant "
                               "très net ; rencontre : une rencontre, sans plus"}}),
    "conclure": _fn("conclure", "Termine le choix des moments forts."),
}


TOOLS = {"rencontres": "encounters", "planche": "plate", "retenir": "keep", "conclure": "conclude"}


# ---- ce qui rend chaque rencontre marquante, d'après les faits ---------------------------------------------------
def candidats(c: dict, cl=None, lat=None, lon=None, mois=None) -> dict[int, dict[str, dict]]:
    """{numéro de planche: {raison: faits}} pour les rencontres affirmées (espèce sûre ou probable) que les faits rendent
    marquantes ; s'il y en a moins de trois, toutes les rencontres affirmées (« rencontre » pour celles qui n'ont rien
    d'autre). Une observation « à confirmer » ou arrêtée au genre n'est pas un moment fort."""
    from . import decisions
    entries = [e for e in c["entries"] if e.get("rank") == "espèce" and e.get("confidence") in ("sûr", "probable")]
    surprises = {o["n"]: o for o in (c.get("attendu") or {}).get("surprises", [])}
    tranches = {d["n"]: d for d in decisions.dossiers(c.get("journal", []), c["entries"]) if d.get("verdict") == "espece" and d.get("n")}
    out: dict[int, dict[str, dict]] = {}
    for e in entries:
        a = {}
        if e.get("premiere") in PREMIERES:
            a["premiere"] = {"etiquette": e["premiere"]}
        if e.get("annoncee") == "Surprise" and e["n"] in surprises:
            o = surprises[e["n"]]
            k = re.match(r"(?:aucune|seulement (\d+)) observation", o.get("rarete", ""))
            a["surprise"] = {"rarete": o.get("rarete", ""), "rare": bool(o.get("rare")),
                             "observations": (int(k[1]) if k[1] else 0) if k else None}
        if e.get("annoncee") == "Pari tenu":
            a["pari"] = {}
        if e.get("kind") == "photo+son":
            a["vue_et_entendue"] = {}
        if e["n"] in tranches:
            a["enquete"] = {"verifications": tranches[e["n"]].get("verifications", 0)}
        if e.get("meme_endroit"):
            a["saison"] = {"texte": re.sub(r", à \d+ m d'ici$", "", e["meme_endroit"])}
        best = (e.get("bird") or {}).get("best")
        if "son" in e.get("kind", "") and best and best >= 0.95:
            a["chant"] = {"pour_cent": round(best * 100)}
        out[e["n"]] = a
    # la moins observée du coin à cette saison, parmi tes rencontres : seulement si elle l'est nettement
    if cl is not None and len(entries) >= 4:
        p = {e["n"]: cl.prior(e["sci"], lat, lon, mois) for e in entries if cl.get(e["sci"])}
        if len(p) >= 4:
            n = min(p, key=p.get)
            if p[n] <= statistics.median(p.values()) / 4:
                out[n]["rare"] = {"parmi": len(entries)}
    # « une rencontre, sans plus » : seulement pour une rencontre qui n'a rien d'autre, et seulement s'il faut
    # compléter (le modèle ne lit pas vingt lignes pour rien)
    fortes = {n: a for n, a in out.items() if a}
    if len(fortes) >= MOMENTS:
        return fortes
    by_n, ns = {e["n"]: e for e in entries}, [e["n"] for e in c["entries"]]

    def rencontre(n):
        return {"kind": by_n[n].get("kind", "photo"), "ordre": "premiere" if n == ns[0] else "derniere" if n == ns[-1] else ""}
    return {n: a or {"rencontre": rencontre(n)} for n, a in out.items()}


POIDS = {"premiere": 6, "surprise": 5, "pari": 4, "enquete": 4, "rare": 4, "saison": 3, "vue_et_entendue": 3, "chant": 2,
         "rencontre": 0}


def _poids(raison: str, f: dict, banales=()) -> float:
    """Ce que pèse une raison : une surprise jamais observée ici avant ta balade plus qu'une surprise courante, une
    première rencontre plus qu'une première photo ; une raison que partagent plus de la moitié des rencontres de la
    balade (tout est « première fois » au premier carnet d'une région) pèse moins."""
    w = POIDS[raison]
    if raison == "premiere" and f["etiquette"] != "Première fois !":
        w = 3
    if raison == "surprise":
        k = f.get("observations")
        if k is not None and k < 4:  # (presque) jamais observée ici avant toi : jamais banal
            return 7 if k == 0 else 6
        w = 5 if f.get("rare") else 3
    return w - 4 * (raison in banales)


def _banales(cands: dict[int, dict[str, dict]]) -> set[str]:
    return {r for r in RAISONS if sum(r in a for a in cands.values()) * 2 > len(cands) and len(cands) >= 4}


def meilleure(atouts: dict[str, dict], prises=(), banales=()) -> str:
    """La raison la plus forte d'une rencontre, en évitant celles déjà prises par les autres moments."""
    return max(atouts, key=lambda r: (_poids(r, atouts[r], banales) - 2 * (r in prises), -RAISONS.index(r)))


def regle(cands: dict[int, dict[str, dict]], groupes: dict[int, str], deja=()) -> list[tuple[int, str]]:
    """Sans modèle (ou pour compléter son choix) : la rencontre la plus marquante (sa raison la plus forte, un peu plus
    pour chaque autre raison), en variant les raisons et les groupes ; à égalité, la plus tôt dans la balade."""
    choix = list(deja)
    banales = _banales(cands)
    while len(choix) < min(MOMENTS, len(cands)):
        pris = {n for n, _ in choix}
        raisons = [r for _, r in choix]
        vus = [groupes.get(n) for n, _ in choix]
        options = [(_poids(r, f, banales) + 0.5 * (len(a) - 1) - 3 * raisons.count(r) - 2 * vus.count(groupes.get(n)),
                    -n, -RAISONS.index(r), n, r)
                   for n, a in cands.items() if n not in pris for r, f in a.items()]
        *_, n, r = max(options)
        choix.append((n, r))
    return choix


# ---- les phrases, écrites d'après les faits --------------------------------------------------------------------
def pourquoi(raison: str, f: dict) -> str:
    if raison == "premiere":
        return {"Première fois !": "Une espèce que tu n'avais jamais rencontrée.",
                "Premier chant": "Le premier chant de cette espèce dans ta collection.",
                "Première photo": "Ta première photo de cette espèce."}[f["etiquette"]]
    if raison == "surprise":
        return "Une surprise, absente de ma fiche de sortie" + (f" ; {f['rarete']}." if f.get("rarete") else ".")
    if raison == "pari":
        return "Un de mes paris d'avant la balade, tenu."
    if raison == "vue_et_entendue":
        return "Sur ta photo et dans ton enregistrement à la fois."
    if raison == "enquete":
        k = f.get("verifications", 0)
        return ("J'avais un doute ; " + (f"après {k} vérification{'s' * (k > 1)}, " if k else "après enquête, ")
                + "j'ai tranché pour l'espèce.")
    if raison == "saison":
        return f["texte"] + "."
    if raison == "rare":
        return "De toutes tes rencontres, l'espèce la moins observée dans la région à cette saison."
    if raison == "chant":
        return f"Un chant si net que BirdNET en est sûr à {f['pour_cent']}\u202f%."
    if f.get("ordre"):
        return f"Ta {'première' if f['ordre'] == 'premiere' else 'dernière'} rencontre de la balade."
    return "Dans ton enregistrement." if f.get("kind") == "son" else "Sur ta photo."


def etiquette(raison: str, f: dict) -> str:
    return f["etiquette"] if raison == "premiere" else ETIQUETTES[raison][0]


def court(raison: str, f: dict, en: bool = False) -> str:
    """La raison en deux mots, pour le journal : « première fois », « surprise »..."""
    t = (PREMIERES[f["etiquette"]] if en else f["etiquette"]) if raison == "premiere" else ETIQUETTES[raison][en]
    return t.rstrip(" !").lower()


def _km(km: float, en: bool = False) -> str:
    return f"{km:.1f}" if en else f"{km:.1f}".replace(".", ",")


def resume(c: dict) -> str:
    n = len(c["entries"])
    return f"{n} espèce{'s' * (n > 1)} en {c['duree']}, sur {_km(c['km'])} km."


def fin(c: dict) -> str:
    total = (c.get("collection") or {}).get("total")
    return (f"Ta collection compte maintenant {total} espèce{'s' * (total > 1)}. " if total else "") + "À la prochaine balade !"


def texte(c: dict, moments: list[dict]) -> str:
    """Ce que lit la voix, à la fin du carnet."""
    parts = [f"Le bilan de ta balade : {resume(c)}", NOMBRE[len(moments)][0] + "."]
    for mot, m in zip(ORDINAUX[len(moments)], moments):
        t = (f"{mot}, " if mot else "") + f"à {m['time']}" + (f", {m['near']}" if m.get("near") else "")
        t += f" : {m['nom']}. {m['pourquoi']}"
        parts.append(t[:1].upper() + t[1:])
    parts.append(fin(c))
    return " ".join(parts)


def moment(e: dict, raison: str, f: dict) -> dict:
    return {"n": e["n"], "nom": e["fr"], "sci": e["sci"], "time": e["time"], "near": e.get("near") or "", "kind": e["kind"],
            "group": e.get("group", ""), "raison": raison, "faits": f, "etiquette": etiquette(raison, f),
            "pourquoi": pourquoi(raison, f)}


# ---- le choix par le modèle ------------------------------------------------------------------------------------
class Repli(Exception):
    """Le modèle ne sait pas appeler d'outils, ou Ollama ne répond plus : la règle fixe choisit."""


class Choix:
    def __init__(self, c: dict, cands: dict[int, dict[str, dict]], J=None, cl=None):
        self.c, self.cands, self.J, self.cl = c, cands, J, cl
        self.par_n = {e["n"]: e for e in c["entries"]}
        self.retenus: list[tuple[int, str]] = []
        self.refus = 0
        self.outils_appeles: list[str] = []

    def _en(self, n: int) -> str:
        e = self.par_n[n]
        return anglais.nom(e["sci"], self.cl, (e.get("bird") or {}).get("en", "") or e["fr"])

    def _log(self, titre, detail, titre_en, detail_en, outil, refuse=False):
        if self.J is not None:
            self.J.log(titre, detail, outil, niveau=2, refuse=refuse,
                       en={"title": titre_en, "detail": detail_en, "tool": TOOLS.get(outil, outil)})

    def _ligne(self, n: int) -> str:
        e = self.par_n[n]
        vu = {"photo": "vue", "son": "entendue"}.get(e["kind"], "vue et entendue")
        return (f"n° {n} · {e['time']}" + (f" · {e['near']}" if e.get("near") else "") + f" · {e['fr']} ({e['sci']}), "
                f"{e.get('group', '').lower()}, {vu} · raisons : {', '.join(self.cands[n])}")

    def rencontres(self) -> str:
        # les plus marquantes d'abord retenues (dix au plus : un petit modèle lit mieux une liste courte), dans l'ordre de la balade
        banales = _banales(self.cands)
        poids = {n: max(_poids(r, f, banales) for r, f in a.items()) + 0.5 * (len(a) - 1) for n, a in self.cands.items()}
        montrees = sorted(sorted(self.cands, key=lambda n: (-poids[n], n))[:LISTE])
        res = (f"{len(self.cands)} rencontres sur {len(self.c['entries'])} peuvent compter"
               + (f" ; voici les {len(montrees)} plus marquantes" if len(montrees) < len(self.cands) else "") + " :\n"
               + "\n".join(self._ligne(n) for n in montrees)
               + f"\nChoisis-en {min(MOMENTS, len(self.cands))} : appelle « retenir » pour chacune (numéro de planche et raison), "
               "puis « conclure ».")
        # en aperçu, au journal : les rencontres qui ont le plus de raisons, avec la plus forte
        banales = _banales(self.cands)
        fortes = sorted((n for n in self.cands if "rencontre" not in self.cands[n]), key=lambda n: (-len(self.cands[n]), n))
        top = {n: meilleure(self.cands[n], (), banales) for n in fortes[:4]}
        apercu = ", ".join(f"{self.par_n[n]['fr']} ({court(r, self.cands[n][r])})" for n, r in top.items())
        apercu_en = ", ".join(f"{self._en(n)} ({court(r, self.cands[n][r], True)})" for n, r in top.items())
        self._log("je passe en revue les rencontres", f"{len(self.cands)} sur {len(self.c['entries'])} peuvent compter"
                  + (f" : {apercu}" + ("…" if len(fortes) > 4 else "") if fortes else ""),
                  "I go over the encounters", f"{len(self.cands)} of {len(self.c['entries'])} may count"
                  + (f": {apercu_en}" + ("…" if len(fortes) > 4 else "") if fortes else ""), "rencontres")
        return res

    def planche(self, n) -> str:
        n = _entier(n)
        if n not in self.cands:
            self.refus += 1
            self._log("je relis une planche", f"refusé : n° {n} n'est pas une rencontre qui compte",
                      "I reread a plate", f"refused: no. {n} is not an encounter that counts", "planche", True)
            return f"Refusé : la planche n° {n} n'est pas dans les rencontres qui peuvent compter."
        e = self.par_n[n]
        a = self.cands[n]
        res = (f"Planche n° {n} : {e['fr']} ({e['sci']}), {e.get('group', '').lower()}, « {e['confidence']} », à {e['time']}"
               + (f", {e['near']}" if e.get("near") else "") + f". Note : {e.get('note', '')}\n"
               + "\n".join(f"- {r} : {pourquoi(r, f)}" for r, f in a.items()))
        self._log(f"{e['fr']} · je relis la planche", f"n° {n}, {e['time']} ; raisons : {', '.join(court(r, f) for r, f in a.items())}",
                  f"{self._en(n)} · I reread the plate",
                  f"no. {n}, {anglais.heure(e['time'])}; reasons: {', '.join(court(r, f, True) for r, f in a.items())}", "planche")
        return res

    def retenir(self, n, raison: str) -> tuple[str, bool]:
        n = _entier(n)
        if n not in self.cands:
            self.refus += 1
            self._log("je retiens une rencontre", f"refusé : n° {n} n'est pas une rencontre qui compte",
                      "I keep an encounter", f"refused: no. {n} is not an encounter that counts", "retenir", True)
            return f"Refusé : la planche n° {n} n'est pas dans les rencontres qui peuvent compter.", True
        e = self.par_n[n]
        if any(x == n for x, _ in self.retenus):
            return f"{e['fr']} est déjà retenue.", False
        if len(self.retenus) >= MOMENTS:
            return f"Tu as déjà retenu {MOMENTS} moments forts : appelle « conclure ».", False
        a = self.cands[n]
        vraie = raison in a
        r = raison if vraie else meilleure(a, {x for _, x in self.retenus}, _banales(self.cands))
        self.retenus.append((n, r))
        k = len(self.retenus)
        if vraie:
            self._log(f"{e['fr']} · je retiens", f"moment fort {k} sur {MOMENTS} : {court(r, a[r])}",
                      f"{self._en(n)} · I keep it", f"highlight {k} of {MOMENTS}: {court(r, a[r], True)}", "retenir")
            return f"Retenue : {e['fr']}, {court(r, a[r])}. {k} moment(s) fort(s) sur {MOMENTS}.", False
        self.refus += 1
        self._log(f"{e['fr']} · je retiens", f"raison « {raison} » refusée, les faits ne la confirment pas : "
                  f"retenue pour {court(r, a[r])} (moment fort {k} sur {MOMENTS})",
                  f"{self._en(n)} · I keep it", f"reason “{raison}” refused, the facts do not confirm it: "
                  f"kept for {court(r, a[r], True)} (highlight {k} of {MOMENTS})", "retenir", True)
        return (f"Raison « {raison} » refusée : les faits ne la confirment pas. Retenue pour la raison « {r} ». "
                f"{k} moment(s) fort(s) sur {MOMENTS}."), True

    def agent(self, llm) -> bool:
        """Ministral choisit ses outils jusqu'à « conclure » ; False s'il n'a pas conclu dans son budget."""
        faits = (f"Balade du {self.c.get('date', '')}" + (f", {self.c['lieu']}" if self.c.get("lieu") else "")
                 + f" : {len(self.c['entries'])} espèces, {self.c.get('duree', '')} de balade.")
        messages = [{"role": "system", "content": SYSTEME}, {"role": "user", "content": faits}]
        outils = list(OUTILS.values())
        budget, muet = BUDGET, 0
        while budget > 0:
            try:
                msg = llm.outils(messages, outils, max_tokens=160)
            except urllib.error.HTTPError as err:
                if err.code != 500:
                    raise Repli(f"HTTP {err.code} : {err.reason}") from err
                msg = {"role": "user", "content": "Ton dernier appel d'outil était illisible. Appelle un seul outil, avec des arguments simples."}
            except Exception as err:  # Ollama arrêté
                raise Repli(f"{type(err).__name__} : {err}") from err
            calls = msg.get("tool_calls") or []
            messages.append(msg)
            if not calls:
                muet += 1
                if muet > 1:
                    break
                if msg["role"] != "user":  # il a répondu par écrit : ses phrases ne vont pas au carnet, ses outils si
                    messages.append({"role": "user", "content": "N'écris pas de phrase : appelle l'outil « retenir » pour "
                                     "chaque moment fort (numéro de planche et raison), puis « conclure »."})
                continue
            for call in calls:
                name = call["function"]["name"]
                args = call["function"].get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {}
                budget -= 1
                self.outils_appeles.append(name)
                fini = False
                try:
                    if name == "rencontres":
                        res = self.rencontres()
                    elif name == "planche":
                        res = self.planche(args.get("n"))
                    elif name == "retenir":
                        res, _ = self.retenir(args.get("n"), str(args.get("raison", "")))
                    elif name == "conclure":
                        manque = min(MOMENTS, len(self.cands)) - len(self.retenus)
                        if manque > 0 and budget > manque:  # trop tôt : il lui reste de quoi retenir ce qui manque
                            self.refus += 1
                            res = (f"Refusé : tu as retenu {len(self.retenus)} moment(s) fort(s) sur {MOMENTS}. Appelle "
                                   f"« retenir » encore {manque} fois (numéro de planche et raison), puis « conclure ».")
                            self._log("je conclus", f"refusé : {len(self.retenus)} moment(s) fort(s) retenu(s) sur {MOMENTS}",
                                      "I conclude", f"refused: {len(self.retenus)} highlight(s) kept out of {MOMENTS}",
                                      "conclure", True)
                        else:
                            fini = True
                            res = "Choix terminé."
                            self._log("je conclus", f"{len(self.retenus)} moment(s) fort(s) retenu(s)",
                                      "I conclude", f"{len(self.retenus)} highlight(s) kept", "conclure")
                    else:
                        self.refus += 1
                        res = f"Outil inconnu : {name}. Outils possibles : {', '.join(OUTILS)}."
                except (KeyError, TypeError, ValueError) as err:
                    self.refus += 1
                    res = f"Arguments invalides ({err})."
                messages.append({"role": "tool", "content": res, "tool_name": name})
                if fini:
                    return True
                if budget <= 0:
                    break
        return False


def _entier(n) -> int:
    """Le numéro donné par le modèle : 4, « 4 », « n° 4 »."""
    if isinstance(n, bool):
        raise ValueError(n)
    if isinstance(n, (int, float)):
        return int(n)
    m = re.search(r"\d+", str(n or ""))
    if not m:
        raise ValueError(f"numéro de planche illisible : {n!r}")
    return int(m[0])


def choisir(c: dict, llm=None, J=None, cl=None, lat=None, lon=None, mois=None) -> dict | None:
    """Choisit les moments forts et écrit le bilan (c["bilan"]) ; None si aucune rencontre ne peut compter.
    llm : le modèle d'écriture de agent.run (Ollama pour les appels d'outils ; sinon, la règle fixe)."""
    from .decisions import nom_modele
    cands = candidats(c, cl, lat, lon, mois)
    if not cands:
        return None
    par_n = {e["n"]: e for e in c["entries"]}
    groupes = {n: par_n[n].get("group", "") for n in cands}
    k, total = len(cands), len(c["entries"])
    C = Choix(c, cands, J, cl)
    modele = nom_modele(llm.name) if llm is not None else ""
    par = "règle"
    if llm is not None and getattr(llm, "kind", "") == "ollama" and not getattr(llm, "panne", ""):
        if J is not None:
            J.log("Je choisis les moments forts", f"{k} rencontre{'s' * (k > 1)} sur {total} peu{'ven' * (k > 1)}t compter ; "
                  f"{modele} en retient {min(MOMENTS, k)}, je vérifie chaque raison", llm.name,
                  en={"title": "I choose the highlights", "detail": f"{k} encounter{'s' * (k != 1)} of {total} may count; "
                      f"{modele} keeps {min(MOMENTS, k)}, I check every reason"})
        try:
            C.agent(llm)
            par = "modèle"
        except Repli as err:
            if J is not None:
                J.log("Je reviens à ma règle fixe", f"{modele} ne choisit pas ({err})", "repli",
                      en={"title": "I go back to my fixed rule", "detail": f"{modele} does not choose ({err})"})
            par = "repli"
    elif J is not None:
        J.log("Je choisis les moments forts", f"{k} rencontre{'s' * (k > 1)} sur {total} peu{'ven' * (k > 1)}t compter ; "
              f"ma règle fixe en retient {min(MOMENTS, k)}", "règle fixe",
              en={"title": "I choose the highlights", "detail": f"{k} encounter{'s' * (k != 1)} of {total} may count; "
                  f"my fixed rule keeps {min(MOMENTS, k)}"})
    choix = C.retenus if par == "modèle" else []
    completes = max(0, min(MOMENTS, k) - len(choix)) if par == "modèle" else 0
    choix = regle(cands, groupes, choix)
    moments = [moment(par_n[n], r, cands[n][r]) for n, r in sorted(choix)]  # dans l'ordre de la balade
    b = {"moments": moments, "resume": resume(c), "fin": fin(c), "par": par, "modele": modele if par == "modèle" else "",
         "candidats": k, "refus": C.refus, "completes": completes, "outils": C.outils_appeles}
    qui = modele if par == "modèle" else "ma règle fixe"
    b["choix"] = (f"Choisis par {qui} parmi {k} rencontre{'s' * (k > 1)} qui compte{'nt' * (k > 1)}"
                  + (f" ; {C.refus} choix refusé{'s' * (C.refus > 1)} par mes garde-fous" if C.refus else "")
                  + (f" ; {completes} complété{'s' * (completes > 1)} par ma règle" if completes else "") + ".")
    b["texte"] = texte(c, moments)
    if J is not None:
        liste = ", ".join(f"{m['time']} {m['nom']} ({court(m['raison'], m['faits'])})" for m in moments)
        liste_en = ", ".join(f"{anglais.heure(m['time'])} {C._en(m['n'])} ({court(m['raison'], m['faits'], True)})" for m in moments)
        J.log("J'écris le bilan de la balade", liste
              + (f" ; {C.refus} choix refusé{'s' * (C.refus > 1)} par mes garde-fous" if C.refus else "")
              + (f" ; {completes} complété{'s' * (completes > 1)} par ma règle" if completes else ""),
              "phrases écrites d'après les faits",
              en={"title": "I write the summary of the walk", "detail": liste_en
                  + (f"; {C.refus} choice{'s' * (C.refus != 1)} refused by my guardrails" if C.refus else "")
                  + (f"; {completes} completed by my rule" if completes else ""),
                  "tool": "sentences written from the facts"})
    return b


# ---- en anglais (carnet/anglais.py) : les mêmes moments, refaits d'après leurs faits, sans le modèle ---------------
def pourquoi_en(raison: str, f: dict, cl=None, T=None) -> str:
    if raison == "premiere":
        return {"Première fois !": "A species you had never met before.",
                "Premier chant": "The first song of this species in your collection.",
                "Première photo": "Your first photo of this species."}[f["etiquette"]]
    if raison == "surprise":
        return "A surprise, missing from my outing sheet" + (f"; {anglais.rarete(f['rarete'])}." if f.get("rarete") else ".")
    if raison == "pari":
        return "One of my bets from before the walk, won."
    if raison == "vue_et_entendue":
        return "On your photo and in your recording at once."
    if raison == "enquete":
        k = f.get("verifications", 0)
        return "I had a doubt; " + (f"after {k} check{'s' * (k != 1)}, " if k else "after investigating, ") + "I settled on the species."
    if raison == "saison":
        return (anglais._meme_endroit(f["texte"], cl, T) if T is not None else f["texte"]) + "."
    if raison == "rare":
        return "Of all your encounters, the species least observed in the region in this season."
    if raison == "chant":
        return f"A song so clear that BirdNET is {f['pour_cent']}% sure."
    if f.get("ordre"):
        return f"Your {'first' if f['ordre'] == 'premiere' else 'last'} encounter of the walk."
    return "In your recording." if f.get("kind") == "son" else "On your photo."


def en(b: dict, c: dict, noms_planches: dict | None = None, cl=None, T=None) -> dict:
    """Le bilan de la version anglaise du carnet : noms anglais des planches, heures à l'anglaise, mêmes faits.
    Pas de texte à lire : la voix ne parle que français."""
    out = {k: v for k, v in b.items() if k != "texte"}
    moments = []
    for m in b["moments"]:
        x = dict(m)
        x["nom"] = (noms_planches or {}).get(m["n"]) or anglais.nom(m["sci"], cl, m["nom"])
        x["time"] = anglais.heure(m["time"])
        x["etiquette"] = PREMIERES[m["faits"]["etiquette"]] if m["raison"] == "premiere" else ETIQUETTES[m["raison"]][1]
        x["pourquoi"] = pourquoi_en(m["raison"], m["faits"], cl, T)
        moments.append(x)
    out["moments"] = moments
    n = len(c["entries"])
    out["resume"] = f"{n} species in {anglais.duree(c['duree'])}, over {_km(c['km'], True)} km."
    total = (c.get("collection") or {}).get("total")
    out["fin"] = (f"Your collection now holds {total} species. " if total else "") + "See you on the next walk!"
    k, refus, completes = b.get("candidats", 0), b.get("refus", 0), b.get("completes", 0)
    qui = b.get("modele") if b.get("par") == "modèle" else "my fixed rule"
    out["choix"] = (f"Chosen by {qui} among {k} encounter{'s' * (k != 1)} that count{'s' * (k == 1)}"
                    + (f"; {refus} choice{'s' * (refus != 1)} refused by my guardrails" if refus else "")
                    + (f"; {completes} completed by my rule" if completes else "") + ".")
    return out
