"""Avant la balade : l'agent prépare ta sortie.

Tu lui dis où tu vas et quand, et si tu veux ce qui te ferait plaisir (« surtout les oiseaux », « avec les
enfants »). Il cherche ce qu'on observe autour de ce lieu à cette saison, regarde ce qui manque à ta collection,
puis Ministral 3 choisit lui-même ses outils et retient quelques espèces à guetter, avec un conseil. Il écrit une
fiche de sortie (une seule page HTML, à imprimer ou à garder sur le téléphone) et la garde dans ta collection :
au retour, le carnet compare ce qu'il avait annoncé à ce que tu as vu et entendu (comparer()).

    python -m carnet.preparation "Saintes-Maries-de-la-Mer" --date 2026-05-24 --envies "surtout les oiseaux"

D'où viennent les espèces attendues :
- en ligne : les observations iNaturalist à moins de 5 km (10, puis 20 si le coin est peu observé), au mois de la
  balade et aux deux mois voisins, toutes années confondues jusqu'à la veille de la balade. Seule la position part
  de l'ordinateur ; la réponse est gardée dans le cache, et la même sortie se prépare ensuite hors-ligne ;
- hors-ligne : la liste locale des espèces de France, avec leurs observations par zone d'environ 100 km et par
  mois. Moins précise (une ville voisine y pèse autant que la forêt où tu vas), et la fiche le dit.

Garde-fous, comme pour l'enquête (carnet/enquete.py) : Ministral ne peut retenir qu'une espèce observée près du
lieu à cette saison, ses phrases qui citent un chiffre absent des résultats des outils sont retirées, il a un budget d'appels,
et sans lui (ou sans Ollama) une règle fixe prépare la même fiche.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys
import time
import unicodedata
import urllib.error

import requests

from . import checklist, collection
from .collection import MOIS

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
HERE = pathlib.Path(__file__).parent
UA = {"User-Agent": "carnet-de-terrain/0.1 (offline-first naturalist notebook)"}
INAT = "https://api.inaturalist.org/v1/observations/species_counts"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
RAYONS = (5, 10, 20)  # km : on élargit tant que le coin compte moins de PEU espèces observées
PEU = 150
PAR_PREPARATION = 16  # appels d'outils au plus
PARIS = 6  # espèces à guetter retenues
# (clé, titre sur la fiche, groupes de la liste des espèces de France, nombre d'espèces sur la fiche)
GROUPES = [
    ("oiseaux", "Oiseaux à écouter et à guetter", {"Aves"}, 8),
    ("plantes", "Plantes et fleurs", {"Plantae"}, 8),
    ("insectes", "Papillons, insectes et araignées", {"Insecta", "Arachnida"}, 6),
    ("autres", "Reptiles, amphibiens, mammifères et autres", {"Reptilia", "Amphibia", "Mammalia", "Fungi", "Mollusca",
                                                               "Actinopterygii", "Animalia"}, 4),
]
TITRES = {k: t for k, t, _, _ in GROUPES}
ETIQUETTES = {"Aves": "Oiseau", "Plantae": "Plante", "Insecta": "Insecte", "Arachnida": "Araignée", "Reptilia": "Reptile",
              "Amphibia": "Amphibien", "Mammalia": "Mammifère", "Fungi": "Champignon", "Mollusca": "Mollusque",
              "Actinopterygii": "Poisson", "Animalia": "Animal"}
MOTS = {"oiseaux": ("oiseau", "chant", "ornitho", "rapace"),
        "plantes": ("plante", "fleur", "orchid", "arbre", "botani", "flore"),
        "insectes": ("papillon", "insecte", "libellule", "araign", "coléo", "coleo", "abeille"),
        "autres": ("reptile", "lézard", "lezard", "serpent", "grenouille", "amphibien", "mammif", "champignon")}

SYSTEME = (
    "Tu es l'agent naturaliste de « Carnet de terrain », qui tourne sur l'ordinateur du promeneur. Il part en balade "
    "et tu prépares sa sortie : quelles espèces il a des chances de voir et d'entendre. Appelle tes outils pour "
    "connaître les espèces observées près du lieu à cette saison et ce qui manque à sa collection, retiens 4 à 6 "
    "espèces à guetter, une à la fois avec « retenir », en tenant compte de ses envies, puis termine par « conclure » "
    "avec un conseil pour la balade. Règles : 1) ne retiens que des espèces citées par les outils ; 2) mélange des "
    "espèces faciles (très observées ici) et une ou deux plus rares ou jamais vues par lui ; 3) ne cite aucun nom ni "
    "aucun chiffre qui ne vienne pas des outils, et ne décris ni l'aspect ni le chant des espèces ; 4) pas de markdown, "
    "pas d'emoji.")


def _fn(name, description, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": props or {}, "required": required or list(props or {})}}}


RAISONS = ("facile", "nouvelle", "saison", "discrete", "envies")
_GROUPE = {"type": "string", "enum": [k for k, *_ in GROUPES], "description": "oiseaux, plantes, insectes ou autres"}
OUTILS = {
    "especes_du_coin": _fn("especes_du_coin", "Les espèces de ce groupe les plus observées près du lieu à cette saison, "
                           "avec leur nombre d'observations et si le promeneur les a déjà vues.", {"groupe": _GROUPE}),
    "jamais_vues": _fn("jamais_vues", "Les espèces observées près du lieu à cette saison qui ne sont pas encore dans la "
                       "collection du promeneur.", {"groupe": dict(_GROUPE, enum=_GROUPE["enum"] + ["tous"])}),
    "saison": _fn("saison", "À quels mois une espèce est observée en France : est-ce le bon moment ?",
                  {"nom": {"type": "string", "description": "nom latin d'une espèce déjà citée"}}),
    "fiche": _fn("fiche", "Le début de la fiche encyclopédique d'une espèce, pour savoir quoi guetter.",
                 {"nom": {"type": "string", "description": "nom latin d'une espèce déjà citée"}}),
    "retenir": _fn("retenir", "Ajoute une espèce à guetter sur la fiche de sortie, avec la raison de ce choix.",
                   {"nom": {"type": "string", "description": "nom latin d'une espèce observée près du lieu, donnée par un outil"},
                    "raison": {"type": "string", "enum": list(RAISONS), "description": "facile : très observée ici ; "
                               "nouvelle : pas encore dans sa collection ; saison : c'est son moment de l'année ; "
                               "discrete : plus rare ici, une belle trouvaille ; envies : ce qu'il a demandé"}}),
    "conclure": _fn("conclure", "Termine la préparation avec un conseil pratique pour la balade.",
                    {"conseil": {"type": "string", "description": "deux phrases au plus, en tutoyant le promeneur, sans décrire "
                                 "l'aspect ni le chant des espèces"}}),
}
VERBES = {"especes_du_coin": "je regarde les espèces du coin", "jamais_vues": "je cherche ce qui manque à ta collection",
          "saison": "je vérifie la saison", "fiche": "je lis la fiche", "retenir": "je retiens", "conclure": "je conclus"}


class Repli(Exception):
    """Le modèle ne sait pas appeler d'outils, ou Ollama ne répond plus : la règle fixe prépare la sortie."""


# ---- petits outils de texte -------------------------------------------------------------------------------------
def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.strip().lower().replace("’", "'"))
    return "".join(c for c in s if not unicodedata.combining(c))


def milliers(n: float) -> str:
    return f"{round(n):,}".replace(",", " ")


def date_fr(d: dt.date) -> str:
    return f"{JOURS[d.weekday()]} {'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}"


def mois_autour(m: int) -> list[int]:
    return [(m - 2) % 12 + 1, m, m % 12 + 1]


def periode(m: int) -> str:
    """« d'avril à juin » pour mai : la saison qu'on regarde."""
    a, _, b = mois_autour(m)
    de = "d'" if MOIS[a - 1][0] in "aeiou" else "de "
    return f"{de}{MOIS[a - 1]} à {MOIS[b - 1]}"


def nom_propre(s: str) -> str:
    return re.sub(r"[^\w-]+", "-", _norm(s), flags=re.U).strip("-")[:50] or "sortie"


def guard(text: str, facts: str) -> tuple[str, int]:
    """Retire chaque phrase qui cite un chiffre absent des faits (comme agent.guard, sans charger tout l'agent)."""
    if not text:
        return text, 0
    known = set(re.findall(r"\d+", facts))
    sentences = re.split(r"(?<=[.!?…])\s+", text.replace("\n", " ").strip())
    kept = [x for x in sentences if not (set(re.findall(r"\d+", x)) - known)]
    return " ".join(kept).strip(), len(sentences) - len(kept)


def _propre(text: str) -> str:
    return re.sub(r"[*_#`]+", "", text or "").strip().strip("«»\"' ")


def _noms_cites(text: str, cl) -> set[str]:
    """Les espèces de la liste de France nommées dans un texte (nom français d'au moins deux mots, ou nom latin)."""
    t = " " + re.sub(r"[^a-z0-9]+", " ", _norm(text)) + " "
    return {sci for nom, sci in _noms(id(cl), cl) if f" {nom} " in t}


_NOMS: dict = {}


def _noms(cle, cl) -> list[tuple[str, str]]:
    if cle not in _NOMS:  # ponytail: 60 000 noms parcourus par phrase, quelques millisecondes
        out = []
        for s in cl.species.values():
            for n in (s["fr"], s["sci"]):
                n = re.sub(r"[^a-z0-9]+", " ", _norm(n or "")).strip()
                if " " in n and len(n) >= 8:
                    out.append((n, s["sci"].lower()))
        _NOMS[cle] = out
    return _NOMS[cle]


class Journal:
    """Les étapes de la préparation, comme le journal du carnet ; `suivre` les reçoit en direct (l'appli)."""

    def __init__(self, suivre=None):
        self.steps: list[dict] = []
        self.suivre = suivre
        self._t = time.time()

    def log(self, title: str, detail: str, tool: str = "", **extra):
        now = time.time()
        self.steps.append({"title": title, "detail": detail, "tool": tool, "seconds": round(now - self._t, 1), **extra})
        self._t = now
        print(f"[{self.steps[-1]['seconds']:>6.1f} s] " + "    " * (extra.get("niveau", 1) - 1) + f"{title} — {detail}"
              + (f" [{tool}]" if tool else ""), flush=True)
        if self.suivre:
            self.suivre(self.steps[-1])


# ---- 1. le lieu -------------------------------------------------------------------------------------------------
def trouver_lieu(texte: str, cache_dir, online: bool = True) -> dict | None:
    """« 43.45, 4.55 » ou un nom de lieu → {"nom", "lat", "lon", "source"} ; None si introuvable.
    Les noms sont cherchés dans OpenStreetMap (Nominatim), une fois : la réponse est gardée dans le cache."""
    texte = (texte or "").strip()
    m = re.fullmatch(r"\s*(-?\d{1,2}(?:[.,]\d+)?)\s*[,; ]\s*(-?\d{1,3}(?:[.,]\d+)?)\s*", texte)
    if m:
        lat, lon = float(m[1].replace(",", ".")), float(m[2].replace(",", "."))
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return {"nom": f"{lat:.3f}, {lon:.3f}".replace(".", ","), "lat": lat, "lon": lon, "source": "coordonnées"}
        return None
    if not texte:
        return None
    f = pathlib.Path(cache_dir) / "preparations" / "lieux.json"
    connus = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    cle = _norm(texte)
    if cle in connus:
        return connus[cle] or None
    if not online:
        return None
    try:
        r = requests.get(NOMINATIM, params={"q": texte, "format": "jsonv2", "limit": 1, "countrycodes": "fr",
                                            "accept-language": "fr"}, headers=UA, timeout=20)
        r.raise_for_status()
        res = r.json()
    except (requests.RequestException, ValueError):
        return None  # pas de réseau : rien à retenir, on réessaiera
    lieu = None
    if res:
        nom = res[0].get("name") or res[0].get("display_name", texte).split(",")[0]
        lieu = {"nom": nom or texte, "lat": float(res[0]["lat"]), "lon": float(res[0]["lon"]), "source": "OpenStreetMap"}
    connus[cle] = lieu
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(connus, ensure_ascii=False, indent=1), encoding="utf-8")
    return lieu


# ---- 2. les espèces observées autour -----------------------------------------------------------------------------
def observations_inat(lat: float, lon: float, date: dt.date, rayon: int, cache_dir, online: bool = True) -> dict | None:
    """{nom latin: observations} à moins de `rayon` km, au mois de la balade et aux deux voisins, jusqu'à la veille
    de la balade (iNaturalist, observations vérifiables). None si hors-ligne et rien en cache."""
    mois = ",".join(map(str, mois_autour(date.month)))
    veille = (date - dt.timedelta(days=1)).isoformat()
    f = pathlib.Path(cache_dir) / "preparations" / f"inat_{lat:.3f}_{lon:.3f}_{rayon}km_{mois.replace(',', '-')}_{veille}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    if not online:
        return None
    out: dict[str, int] = {}
    try:
        for page in (1, 2):  # les 1 000 espèces les plus observées suffisent largement
            r = requests.get(INAT, params={"lat": f"{lat:.4f}", "lng": f"{lon:.4f}", "radius": rayon, "month": mois,
                                           "verifiable": "true", "d2": veille, "per_page": 500, "page": page},
                             headers=UA, timeout=60)
            r.raise_for_status()
            res = r.json().get("results", [])
            out.update({it["taxon"]["name"]: it["count"] for it in res if it.get("taxon", {}).get("rank") == "species"})
            if len(res) < 500:
                break
            time.sleep(1)  # politesse envers l'API
    except (requests.RequestException, ValueError, KeyError):
        return None
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def observations_locales(lat: float, lon: float, date: dt.date, cl) -> dict[str, float]:
    """Hors-ligne : les observations de la zone d'environ 100 km du lieu (data/frequences.tsv.gz), multipliées par la
    part de l'année que l'espèce passe à être observée au mois de la balade et aux deux voisins."""
    cl.prior("Podarcis muralis")  # charge la table des fréquences
    case = checklist.cell_of(lat, lon)
    out = {}
    for key, cases in cl.cells.items():
        n = cases.get(case, 0)
        m = cl.months.get(key)
        if not n or not m or not sum(m):
            continue
        part = sum(m[i - 1] for i in mois_autour(date.month)) / sum(m)
        if n * part >= 1:
            out[cl.species[key]["sci"]] = round(n * part, 1)
    return out


def groupe_de(sci: str, cl) -> str | None:
    g = (cl.get(sci) or {}).get("group", "")
    return next((k for k, _, gs, _ in GROUPES if g in gs), None)


def classer(comptes: dict, cl, vues: dict) -> dict[str, list[dict]]:
    """Les espèces observées autour, par groupe, de la plus observée à la moins observée ; chacune dit si elle est
    déjà dans ta collection. comptes : {nom latin: observations} ; vues : collection.resume()["especes"] par nom."""
    par: dict[str, list[dict]] = {k: [] for k, *_ in GROUPES}
    for sci, n in comptes.items():
        ref = cl.get(sci)
        g = groupe_de(sci, cl)
        if not ref or not g or ref["sci"] == "Homo sapiens":
            continue
        s = vues.get(ref["sci"])
        fr = ref["fr"] or ""
        par[g].append({"sci": ref["sci"], "fr": (fr[:1].upper() + fr[1:]) if fr else ref["sci"], "groupe": g, "n": n,
                       "etiquette": ETIQUETTES.get(ref["group"], "Être vivant"),
                       "deja": (f"dans ta collection depuis le {s['premiere']['date']}" if s else ""), "nouvelle": not s})
    for g in par:
        # deux noms d'iNaturalist pour une même espèce de la liste (synonymes) : une seule ligne, comptes additionnés
        fusion: dict[str, dict] = {}
        for e in par[g]:
            if e["sci"] in fusion:
                fusion[e["sci"]]["n"] += e["n"]
            else:
                fusion[e["sci"]] = e
        par[g] = sorted(fusion.values(), key=lambda e: -e["n"])
    return par


# ---- 3. l'agent : Ministral choisit ses outils ------------------------------------------------------------------
def _bref(res: str, k: int = 4) -> str:
    """Pour le journal : la première ligne d'une liste d'espèces et ses premiers noms."""
    tete, *lignes = res.split("\n")
    noms = [m.group(1) for m in (re.match(r"\d+\. (.+?) \(", x) for x in lignes) if m]
    if not noms:
        return tete
    return f"{tete.rstrip(' :')} : {', '.join(noms[:k])}" + (", …" if len(noms) > k else "")


class Preparateur:
    def __init__(self, cl, par: dict, lieu: dict, date: dt.date, envies: str, source: str, vues: dict, enc=None, journal=None):
        self.cl, self.par, self.lieu, self.date, self.envies = cl, par, lieu, date, envies
        self.source, self.vues, self.enc, self.J = source, vues, enc, journal or Journal()
        self.paris: list[dict] = []
        self.conseil = ""
        self.vus = ""  # tout ce que les outils ont dit : les chiffres permis dans les phrases du modèle
        self.outils_appeles: list[str] = []
        self.refus = 0
        self.phrases_retirees = 0

    # ---- les faits ----
    def _index(self) -> dict[str, dict]:
        return {e["sci"].lower(): e for g in self.par.values() for e in g}

    def trouver(self, nom: str) -> dict | None:
        """Un nom tapé par le modèle (latin, ou français) → l'espèce du coin, si elle y est."""
        nom = (nom or "").replace("_", " ").strip().strip("«»\"' ")
        m = re.search(r"\(([^()]+)\)", nom)  # « Flamant rose (Phoenicopterus roseus) »
        if m and self.cl.get(m[1].strip()):
            nom = m[1].strip()
        idx = self._index()
        ref = self.cl.get(nom)
        if ref and ref["sci"].lower() in idx:
            return idx[ref["sci"].lower()]
        n = _norm(nom)
        return next((e for e in idx.values() if _norm(e["fr"]) == n), None)

    def _ligne(self, e: dict, i: int) -> str:
        return (f"{i}. {e['fr']} ({e['sci']}) : {milliers(e['n'])} observations"
                + (f" ; {e['deja']}" if e["deja"] else " ; jamais vue par toi" if self.vues else ""))

    def especes_du_coin(self, groupe: str, k: int = 12) -> str:
        es = self.par.get(groupe)
        if es is None:
            raise ValueError(f"groupe inconnu : {groupe}")
        if not es:
            return f"Aucune espèce de ce groupe ({TITRES[groupe].lower()}) dans les observations {self.source}."
        return (f"{TITRES[groupe]}, les plus observées {self.source} :\n"
                + "\n".join(self._ligne(e, i) for i, e in enumerate(es[:k], 1)))

    def jamais_vues(self, groupe: str = "tous", k: int = 10) -> str:
        if not self.vues:
            return "Le promeneur n'a pas encore de collection : toutes les espèces du coin seraient nouvelles pour lui."
        gs = [g for g, *_ in GROUPES] if groupe == "tous" else [groupe]
        if any(g not in self.par for g in gs):
            raise ValueError(f"groupe inconnu : {groupe}")
        es = sorted((e for g in gs for e in self.par[g] if e["nouvelle"]), key=lambda e: -e["n"])[:k]
        if not es:
            return "Toutes les espèces les plus observées ici sont déjà dans sa collection."
        return f"Jamais vues par le promeneur, parmi les espèces observées {self.source} :\n" + \
            "\n".join(self._ligne(e, i) for i, e in enumerate(es, 1))

    def saison(self, nom: str) -> str:
        e = self.trouver(nom)
        ref = self.cl.get(e["sci"] if e else nom)
        if not ref:
            return f"« {nom} » n'est pas dans la liste des espèces de France."
        self.cl.prior(ref["sci"])
        m = self.cl.months.get(ref["sci"].lower())
        if not m or not sum(m):
            return f"{ref['sci']} : pas assez d'observations en France pour dire sa saison."
        part = sum(m[i - 1] for i in mois_autour(self.date.month)) / sum(m)
        haut = sorted(range(12), key=lambda i: -m[i])[:3]
        txt = (f"{e['fr'] if e else ref['sci']} ({ref['sci']}) : {round(part * 100)} % de ses observations en France "
               f"tombent {periode(self.date.month)} ; ses mois les plus observés : {', '.join(MOIS[i] for i in sorted(haut))}.")
        return txt + (" Donc : le bon moment." if part >= 0.25 else " Donc : un peu tôt ou un peu tard." if part >= 0.1
                      else " Donc : rarement vue à cette saison.")

    def fiche(self, nom: str) -> str:
        e = self.trouver(nom)
        if not e:
            return f"« {nom} » n'est pas parmi les espèces du coin : cite une espèce donnée par un outil."
        if not self.enc:
            return f"Pas d'encyclopédie disponible pour {e['fr']}."
        d = self.enc.lookup([e["sci"]])
        ext = (d.get("extract") or "")[:420]
        return f"Fiche de {e['fr']} ({e['sci']}) : « {ext} »" if ext else f"Pas de fiche trouvée pour {e['fr']}."

    def retenir(self, nom: str, raison: str = "") -> tuple[str, bool]:
        e = self.trouver(nom)
        if not e:  # le seul garde-fou qui compte : une espèce vraiment observée près d'ici à cette saison
            self.refus += 1
            return (f"Refusé : « {nom} » n'est pas dans les observations {self.source}. Retiens une espèce donnée par "
                    "tes outils."), True
        if any(p["sci"] == e["sci"] for p in self.paris):
            return f"{e['fr']} est déjà retenue.", False
        if len(self.paris) >= PARIS:
            return f"Tu as déjà retenu {PARIS} espèces : appelle « conclure ».", False
        texte, vrai = self._raison(e, raison)
        self.paris.append(dict(e, pourquoi=texte, raison=raison if vrai else "", par="modèle"))
        res = f"Retenue : {e['fr']} ({e['sci']}). {len(self.paris)} espèce(s) retenue(s) sur {PARIS} au plus."
        if raison and not vrai:  # la raison choisie ne tient pas face aux faits : l'espèce reste, avec le constat des outils
            self.refus += 1
            return f"Raison « {raison} » refusée : les faits ne la confirment pas. {res} Raison gardée : {texte}", True
        return res, False

    def garde_noms(self, text: str) -> tuple[str, int]:
        """Retire chaque phrase qui nomme une espèce de France absente des observations du coin, ou un nom propre
        absent des faits (un lieu inventé)."""
        if not text:
            return text, 0
        ici = {e["sci"].lower() for g in self.par.values() for e in g}
        connu = _norm(self.vus)
        sentences = re.split(r"(?<=[.!?…])\s+", text)
        # un nom propre (une majuscule en milieu de phrase) absent des faits : un lieu inventé, le plus souvent
        propres = lambda x: [m for m in re.findall(r"(?<=[\s'’(])[A-ZÀÂÉÈÊÎÔÛ][\w-]+", x) if _norm(m) not in connu]  # noqa: E731
        kept = [x for x in sentences if not any(sci not in ici for sci in _noms_cites(x, self.cl)) and not propres(x)]
        return " ".join(kept).strip(), len(sentences) - len(kept)

    def _part_saison(self, sci: str) -> float:
        self.cl.prior(sci)
        m = self.cl.months.get(sci.lower())
        return sum(m[i - 1] for i in mois_autour(self.date.month)) / sum(m) if m and sum(m) else 0.0

    def _raison(self, e: dict, raison: str) -> tuple[str, bool]:
        """La raison choisie par le modèle, vérifiée et écrite d'après les faits ; (constat des outils, False) si elle ne
        tient pas. Le modèle choisit le pourquoi, il n'écrit pas la phrase : rien d'inventé sur la fiche."""
        rang = next(i for i, x in enumerate(self.par[e["groupe"]], 1) if x["sci"] == e["sci"])
        obs = f"{milliers(e['n'])} observation{'s' if e['n'] >= 2 else ''} {self.source}"
        part = self._part_saison(e["sci"])
        voulus = [g for g, mots in MOTS.items() if any(m in _norm(self.envies) for m in mots)]
        haut = self.par[e["groupe"]][0]["n"]  # la plus observée du groupe : la mesure de « facile » et de « discrète »
        if raison == "facile" and e["n"] >= haut / 3:
            return f"Facile à croiser : {obs}" + (", la plus observée de son groupe" if rang == 1 else "") + ".", True
        if raison == "nouvelle" and e["nouvelle"] and self.vues:
            return f"Pas encore dans ta collection ; {obs}.", True
        if raison == "saison" and part >= 0.25:
            return f"C'est sa saison : {round(part * 100)} % de ses observations en France tombent {periode(self.date.month)}.", True
        if raison == "discrete" and e["n"] < haut / 2:
            return f"Plus discrète : {obs}. Une belle trouvaille si tu la croises.", True
        if raison == "envies" and e["groupe"] in voulus:
            return f"Pour tes envies (« {self.envies} ») : {obs}.", True
        return self._pourquoi(e), False

    def _pourquoi(self, e: dict) -> str:
        rang = next(i for i, x in enumerate(self.par[e["groupe"]], 1) if x["sci"] == e["sci"])
        dit = (f"la plus observée de son groupe {self.source}" if rang == 1 else
               f"{milliers(e['n'])} observations {self.source}")
        return dit[:1].upper() + dit[1:] + (" ; jamais encore dans ta collection" if e["nouvelle"] and self.vues else "") + "."

    # ---- la boucle ----
    def agent(self, llm) -> bool:
        """Ministral choisit ses outils jusqu'à « conclure » ; False s'il n'a pas conclu dans son budget."""
        collection_txt = (f"{len(self.vues)} espèces déjà vues, au fil de ses balades" if self.vues
                          else "pas encore de collection : c'est peut-être sa première balade avec le carnet")
        faits = (f"Balade prévue : {self.lieu['nom']}, le {date_fr(self.date)}.\n"
                 f"Ses envies : « {self.envies or 'rien de précisé'} ».\n"
                 f"Sa collection : {collection_txt}.\n"
                 f"Les observations viennent de : {self.source}.")
        self.vus = faits
        messages = [{"role": "system", "content": SYSTEME}, {"role": "user", "content": faits}]
        # sans collection, « jamais_vues » n'a rien à dire : l'outil n'est pas proposé
        outils = [o for k, o in OUTILS.items() if self.vues or k != "jamais_vues"]
        budget, muet = PAR_PREPARATION, 0
        while budget > 0:
            try:
                msg = llm.outils(messages, outils, max_tokens=220)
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
                if msg["role"] != "user":
                    messages.append({"role": "user", "content": "Appelle un outil (« conclure » quand ta préparation est finie)."})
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
                fini, refuse = False, False
                try:
                    if name == "especes_du_coin":
                        res = self.especes_du_coin(str(args.get("groupe", "")))
                    elif name == "jamais_vues":
                        res = self.jamais_vues(str(args.get("groupe") or "tous"))
                    elif name == "saison":
                        res = self.saison(str(args.get("nom", "")))
                    elif name == "fiche":
                        res = self.fiche(str(args.get("nom", "")))
                    elif name == "retenir":
                        res, refuse = self.retenir(str(args.get("nom", "")), str(args.get("raison", "")))
                    elif name == "conclure":
                        self.vus += "\n" + "\n".join(p["pourquoi"] for p in self.paris)
                        conseil, n_rm = guard(_propre(str(args.get("conseil", "")))[:320], self.vus)
                        conseil, n_noms = self.garde_noms(conseil)
                        self.phrases_retirees += n_rm + n_noms
                        self.conseil = conseil
                        res, fini = "Préparation terminée.", True
                    else:
                        res, refuse = f"Outil inconnu : {name}. Outils possibles : {', '.join(OUTILS)}.", True
                        self.refus += 1
                except (KeyError, TypeError, ValueError) as err:
                    res, refuse = f"Arguments invalides ({err}).", True
                    self.refus += 1
                self.vus += "\n" + res
                quoi = args.get("groupe") or args.get("nom") or ""
                self.J.log(f"{VERBES.get(name, name)}" + (f" · {quoi}" if quoi and name != "conclure" else ""),
                           _bref(res) if name in ("especes_du_coin", "jamais_vues") else res, name, niveau=2,
                           refuse=refuse)
                messages.append({"role": "tool", "content": res, "tool_name": name})
                if fini:
                    return True
                if budget <= 0:
                    break
        return False

    def regle(self):
        """Sans modèle, ou pour compléter ses choix : les plus observées de chaque groupe, en commençant par ce qui
        te ferait plaisir, avec une ou deux espèces que ta collection n'a pas encore."""
        voulus = [g for g, mots in MOTS.items() if any(m in _norm(self.envies) for m in mots)]
        ordre = voulus + [g for g, *_ in GROUPES if g not in voulus]
        quota = {g: (3 if g in voulus else 1) for g in ordre} if voulus else {"oiseaux": 2, "plantes": 2, "insectes": 1, "autres": 1}
        pris = {p["sci"] for p in self.paris}
        for g in ordre:
            for e in self.par[g][:quota.get(g, 0)]:
                if len(self.paris) < PARIS and e["sci"] not in pris:
                    self.paris.append(dict(e, pourquoi=self._pourquoi(e), par="règle"))
                    pris.add(e["sci"])
        if self.vues:  # au moins une espèce jamais vue, si le coin en a
            nouvelles = sorted((e for g in ordre for e in self.par[g][:12] if e["nouvelle"] and e["sci"] not in pris),
                               key=lambda e: -e["n"])
            if nouvelles and not any(p["nouvelle"] for p in self.paris):
                e = nouvelles[0]
                if len(self.paris) >= PARIS:
                    self.paris.pop()
                self.paris.append(dict(e, pourquoi=self._pourquoi(e), par="règle"))
        for g in ordre:  # un coin pauvre en espèces : on complète avec ce qu'il y a
            for e in self.par[g]:
                if len(self.paris) >= min(PARIS, 4):
                    break
                if e["sci"] not in pris:
                    self.paris.append(dict(e, pourquoi=self._pourquoi(e), par="règle"))
                    pris.add(e["sci"])


def conseil_regle(paris: list[dict]) -> str:
    oiseaux = any(p["groupe"] == "oiseaux" for p in paris)
    return ("Prends le téléphone chargé : une photo pour ce qui se voit" + (", un enregistrement pour ce qui chante" if oiseaux else "")
            + ". Au retour, je te dirai ce que tu as trouvé sur ma liste, et ce que je n'avais pas vu venir.")


# ---- 4. la fiche de sortie ---------------------------------------------------------------------------------------
def _portrait(sci: str, cache_dir, online: bool) -> tuple[str, str]:
    """Une photo de référence (licence libre) en petite vignette, pour savoir quoi chercher ; ("", "") sans réseau."""
    try:
        from .refs import Portraits
        ref = Portraits(pathlib.Path(cache_dir), online).get(sci)
    except Exception:
        return "", ""
    if not ref or not pathlib.Path(ref["photo"]).exists():
        return "", ""
    import base64
    import io
    from PIL import Image
    try:
        im = Image.open(ref["photo"]).convert("RGB")
    except OSError:
        return "", ""
    im.thumbnail((360, 360))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), ref.get("credit", "")


def ecrire_fiche(p: dict, out_html, cache_dir, online: bool = True) -> str:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from .render import datauri
    for e in p["paris"]:
        e["image"], e["credit"] = _portrait(e["sci"], cache_dir, online)
    fonts = {k: datauri(HERE / "static" / "fonts" / f) for k, f in
             (("caveat", "caveat.woff2"), ("fell", "fell.woff2"), ("fell_italic", "fell-italic.woff2"))}
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html", "j2"]))
    out = pathlib.Path(out_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(env.get_template("preparation.html.j2").render(p=p, fonts=fonts, titres=TITRES), encoding="utf-8")
    return str(out)


# ---- tout ensemble ------------------------------------------------------------------------------------------------
def preparer(lieu: str, date: dt.date, envies: str = "", llm_spec: str = "none", cache_dir=None, online: bool = True,
             collection_dir=None, sortie=None, position: tuple[float, float] | None = None, suivre=None) -> dict:
    """Prépare la sortie : trouve le lieu, les espèces observées autour à cette saison, fait choisir à Ministral les
    espèces à guetter (la règle sinon), écrit la fiche de sortie et la garde dans la collection.
    Renvoie la préparation (un dict prêt pour JSON), avec "html" et "json" : les fichiers écrits."""
    from .llm import LLM
    cache = pathlib.Path(cache_dir or (pathlib.Path.home() / ".cache" / "carnet-de-terrain"))
    J = Journal(suivre)
    t0 = time.time()

    # 1. le lieu
    if position:
        ou = {"nom": lieu or f"{position[0]:.3f}, {position[1]:.3f}", "lat": position[0], "lon": position[1], "source": "coordonnées"}
    else:
        ou = trouver_lieu(lieu, cache, online)
        if not ou:
            raise ValueError(f"Je ne trouve pas « {lieu} »" + ("" if online else " hors-ligne")
                             + " : essaie un nom de commune, ou ses coordonnées (par exemple 43.45, 4.55).")
        if ou["source"] == "OpenStreetMap" and _norm(lieu) != _norm(ou["nom"]):
            ou["nom"] = lieu.strip()[:80]  # le nom tapé par la personne, plus parlant que celui de la carte
    J.log("Je situe ta balade", f"{ou['nom']} : {ou['lat']:.3f}, {ou['lon']:.3f}".replace(".", ",")
          + f" ; le {date_fr(date)}", {"coordonnées": "tes coordonnées", "OpenStreetMap": "OpenStreetMap (Nominatim, cache local)"}.get(ou["source"], ou["source"]))

    # 2. ce qu'on observe autour, à cette saison
    cl = checklist.load()
    comptes, rayon = None, None
    for r in RAYONS:
        c = observations_inat(ou["lat"], ou["lon"], date, r, cache, online)
        if c is None:
            break
        comptes, rayon = c, r
        if len(c) >= PEU:
            break
    if comptes:
        source = f"à moins de {rayon} km, {periode(date.month)}"
        detail = (f"{milliers(len(comptes))} espèces et {milliers(sum(comptes.values()))} observations à moins de {rayon} km, "
                  f"{periode(date.month)}, avant le {date.day} {MOIS[date.month - 1]} {date.year}"
                  + (f" (moins de {PEU} espèces à {RAYONS[0]} km : j'ai élargi)" if rayon != RAYONS[0] else ""))
        outil = "iNaturalist (observations vérifiables, cache local)"
    else:
        comptes, rayon = observations_locales(ou["lat"], ou["lon"], date, cl), 0
        source = f"dans la région (zone d'environ 100 km), {periode(date.month)}"
        detail = (f"pas de réseau : j'utilise ma liste hors-ligne, {milliers(len(comptes))} espèces observées dans une zone "
                  f"d'environ 100 km, {periode(date.month)} ; moins précis qu'à quelques kilomètres près")
        outil = "liste des espèces de France + fréquences par zone et par mois (hors-ligne)"
    J.log("Je regarde ce qu'on observe autour, à cette saison", detail, outil)

    coll = collection.resume(collection_dir or cache / "collection")
    vues = {s["sci"]: s for s in coll["especes"]}
    par = classer(comptes, cl, vues)
    nouvelles = sum(e["nouvelle"] for g in par.values() for e in g[:12]) if vues else 0
    J.log("Je regarde ta collection", (f"{len(vues)} espèces déjà vues en {coll['totaux']['balades']} balade(s) ; "
                                       f"{nouvelles} des espèces les plus observées ici seraient nouvelles pour toi")
          if vues else "pas encore de collection : tout ce que tu verras sera une première fois", "ma collection locale")

    # 3. Ministral choisit les espèces à guetter (la règle sinon)
    enc = None
    try:
        from .fiches import Encyclopedia
        enc = Encyclopedia(cache, online)
    except Exception:
        pass
    prep = Preparateur(cl, par, ou, date, envies, source, vues, enc, J)
    llm = LLM(llm_spec, cache)
    mode = "règle"
    if llm.kind == "ollama" and any(par.values()):
        try:
            J.log("Je choisis ce que tu pourras guetter", f"{llm.name} choisit ses outils, {PAR_PREPARATION} au plus, "
                  "puis retient les espèces ; il ne peut retenir qu'une espèce observée près d'ici à cette saison", llm.name)
            conclu = prep.agent(llm)
            mode = "modèle"
            if not conclu:
                J.log("Je reprends la main", f"{llm.name} n'a pas conclu dans son budget : la règle complète", "règle fixe")
        except Repli as err:
            J.log("Je reviens à ma règle fixe", f"le modèle ne répond pas ou ne sait pas appeler d'outils ({err})", "repli")
            mode = "repli"
    n_modele = len(prep.paris)
    if len(prep.paris) < 3:
        prep.regle()
    if not prep.conseil:
        prep.conseil = conseil_regle(prep.paris)
    J.log("Je retiens les espèces à guetter", ", ".join(p["fr"] for p in prep.paris)
          + (f" ({n_modele} choisies par {llm.name}" + (", le reste par la règle" if len(prep.paris) > n_modele else "") + ")"
             if mode == "modèle" else " (la règle fixe : les plus observées de chaque groupe)"),
          llm.name if mode == "modèle" else "règle fixe")

    groupes = [{"cle": g, "titre": t, "especes": par[g][:k]} for g, t, _, k in GROUPES if par[g]]
    attendues = [e["sci"] for g in groupes for e in g["especes"]]
    attendues += [p["sci"] for p in prep.paris if p["sci"] not in attendues]
    creee = dt.datetime.now().replace(microsecond=0)
    p = {"id": f"{date.isoformat()}_{nom_propre(ou['nom'])}", "lieu": ou["nom"], "lat": round(ou["lat"], 5),
         "lon": round(ou["lon"], 5), "date": date.isoformat(), "date_fr": date_fr(date), "envies": envies,
         "creee": creee.isoformat(), "creee_fr": f"{creee.day} {MOIS[creee.month - 1]} {creee.year}",
         "source": source, "rayon": rayon, "mode": mode, "modele": llm.name if mode == "modèle" else "",
         "paris": prep.paris, "conseil": prep.conseil, "groupes": groupes, "attendues": attendues,
         # les observations de tout le coin, pour reconnaître au retour une vraie surprise d'une espèce juste oubliée
         "comptes": {cl.get(s)["sci"]: n for s, n in comptes.items() if cl.get(s)},
         "outils": prep.outils_appeles, "refus": prep.refus, "phrases_retirees": prep.phrases_retirees,
         "collection": len(vues)}
    J.log("J'écris ta fiche de sortie", f"{len(prep.paris)} espèces à guetter, {len(attendues)} espèces attendues en tout, "
          f"préparée en {time.time() - t0:.0f} s" + (f" ; {prep.phrases_retirees} phrase(s) retirée(s) : un chiffre absent des faits"
                                                     if prep.phrases_retirees else ""), "fiche HTML")
    p["journal"] = J.steps

    out = pathlib.Path(sortie or (pathlib.Path("sortie") / "preparations" / p["id"]))
    out.mkdir(parents=True, exist_ok=True)
    p["html"] = ecrire_fiche(p, out / "preparation.html", cache, online)
    p["json"] = str(out / "preparation.json")
    garde = {k: v for k, v in p.items() if k not in ("html", "json")}
    for e in garde["paris"]:
        e.pop("image", None)  # les vignettes sont dans la fiche HTML, pas besoin de les garder deux fois
    texte = json.dumps(garde, ensure_ascii=False, indent=1)
    pathlib.Path(p["json"]).write_text(texte, encoding="utf-8")
    # dans la collection : au retour, l'agent la retrouve d'après la date et le lieu de la balade
    col = pathlib.Path(collection_dir or cache / "collection") / "preparations"
    col.mkdir(parents=True, exist_ok=True)
    (col / f"{p['id']}.json").write_text(texte, encoding="utf-8")
    return p


def pour_telephone(p: dict, par_groupe: int = 3) -> str:
    """La liste à guetter, assez petite pour un QR code : l'appli du téléphone l'ouvre (#guetter=...) et la garde,
    même sans réseau. JSON compressé (deflate brut, que DecompressionStream lit) puis base64 pour une adresse web."""
    import base64
    import zlib
    data = {"i": p["id"], "l": p["lieu"], "d": p["date"],
            "p": [[e["fr"], e["etiquette"]] for e in p["paris"]],
            "g": [[g["titre"], [e["fr"] for e in g["especes"][:par_groupe] if e["sci"] not in {x["sci"] for x in p["paris"]}]]
                  for g in p["groupes"]]}
    z = zlib.compressobj(9, zlib.DEFLATED, -15)
    brut = z.compress(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()) + z.flush()
    return base64.urlsafe_b64encode(brut).decode().rstrip("=")


def qr_svg(lien: str) -> str:
    """Le QR code du lien vers le téléphone : correction d'erreur basse, des carrés plus gros pour un lien plus long
    (il se lit sur un écran, pas sur un papier froissé)."""
    import qrcode
    import qrcode.image.svg
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=2, image_factory=qrcode.image.svg.SvgPathImage)
    q.add_data(lien)
    q.make(fit=True)
    return q.make_image().to_string(encoding="unicode")


# ---- au retour : attendu, vu --------------------------------------------------------------------------------------
def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    import math
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def trouver(balade, date: dt.date, lat: float, lon: float, collection_dir=None, explicite=None) -> dict | None:
    """La préparation de cette balade : celle donnée, sinon preparation.json dans le dossier de la balade, sinon celle
    que le téléphone a emportée (son id dans balade.json), sinon celle de la collection faite pour le même jour (ou la
    veille, le lendemain) à moins de 25 km."""
    from .telephone import FICHE
    for f in (explicite, pathlib.Path(balade) / "preparation.json" if balade else None):
        if f and pathlib.Path(f).is_file():
            return json.loads(pathlib.Path(f).read_text(encoding="utf-8"))
    d = pathlib.Path(collection_dir or (pathlib.Path.home() / ".cache" / "carnet-de-terrain" / "collection")) / "preparations"
    for fiche in pathlib.Path(balade).rglob(FICHE) if balade and pathlib.Path(balade).is_dir() else []:
        try:
            pid = json.loads(fiche.read_text(encoding="utf-8")).get("preparation") or ""
        except (OSError, ValueError, AttributeError):
            continue
        if re.fullmatch(r"[\w.-]+", pid) and (d / f"{pid}.json").is_file():
            return json.loads((d / f"{pid}.json").read_text(encoding="utf-8"))
    meilleure = None
    for f in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            p = json.loads(f.read_text(encoding="utf-8"))
            ecart = abs((dt.date.fromisoformat(p["date"]) - date).days)
            km = _km((p["lat"], p["lon"]), (lat, lon))
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if ecart <= 1 and km <= 25 and (meilleure is None or (ecart, km) < meilleure[0]):
            meilleure = ((ecart, km), p)
    return meilleure[1] if meilleure else None


def comparer(p: dict, entries: list[dict], cl) -> dict:
    """Ce que l'agent avait annoncé avant la balade, face à ce que le carnet a trouvé : les espèces affirmées, sûres
    ou probables (une observation « à confirmer » ne compte pas, comme dans la collection)."""
    attendues = {s.lower() for s in p.get("attendues", [])}
    paris = {e["sci"].lower() for e in p.get("paris", [])}
    comptes = {s.lower(): n for s, n in p.get("comptes", {}).items()}
    vues, surprises, deja = [], [], set()
    for e in entries:
        if e.get("rank") != "espèce" or e.get("confidence") not in ("sûr", "probable"):  # comme la collection
            continue
        sci = (cl.get(e["sci"]) or {}).get("sci", e["sci"])
        if sci.lower() in deja:
            continue
        deja.add(sci.lower())
        o = {"n": e["n"], "fr": e["fr"], "sci": sci, "pari": sci.lower() in paris}
        if sci.lower() in attendues:
            vues.append(o)
            e["annoncee"] = "Pari tenu" if o["pari"] else "Annoncée"
            continue
        n = comptes.get(sci.lower(), 0)
        ou = f"à moins de {p['rayon']} km" if p.get("rayon") else "dans la région"
        o["rarete"] = (f"aucune observation {ou} à cette saison avant ta balade" if not n else
                       f"seulement {milliers(n)} observation{'s' if n >= 2 else ''} {ou} à cette saison" if n < 10 else
                       f"{milliers(n)} observations {ou} à cette saison, pas assez pour ma liste")
        o["rare"] = n < 10
        e["annoncee"] = "Surprise"
        surprises.append(o)
    surprises.sort(key=lambda o: (not o["rare"], o["n"]))
    vus_sci = {o["sci"].lower() for o in vues}
    manquees = [e for g in p.get("groupes", []) for e in g["especes"][:3] if e["sci"].lower() not in vus_sci]
    return {"lieu": p["lieu"], "date_fr": p["date_fr"], "creee_fr": p.get("creee_fr", ""), "source": p["source"],
            "n_attendues": len(attendues), "vues": vues, "paris": [dict(e, vue=e["sci"].lower() in vus_sci) for e in p.get("paris", [])],
            "paris_tenus": sum(o["pari"] for o in vues), "surprises": surprises, "manquees": manquees[:6]}


def bilan(a: dict) -> str:
    """Le détail de l'étape « Je compare à ce que j'avais annoncé », pour le journal du carnet."""
    n = len(a["vues"])
    txt = f"sur {a['n_attendues']} espèces attendues, {n} vue{'s' if n > 1 else ''} ou entendue{'s' if n > 1 else ''}"
    if a["paris"]:
        txt += f" ; {a['paris_tenus']} pari{'s' if a['paris_tenus'] > 1 else ''} tenu{'s' if a['paris_tenus'] > 1 else ''} sur {len(a['paris'])}"
    if a["surprises"]:
        txt += f" ; {len(a['surprises'])} surprise{'s' if len(a['surprises']) > 1 else ''} : " + ", ".join(o["fr"] for o in a["surprises"][:4])
    return txt


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(prog="carnet.preparation",
                                 description="Avant la balade : l'agent prépare ta sortie (ce que tu as des chances de voir et d'entendre).")
    ap.add_argument("lieu", help="où tu vas : un nom de lieu (« Saintes-Maries-de-la-Mer ») ou des coordonnées (« 43.45, 4.55 »)")
    ap.add_argument("--date", default=None, help="le jour de la balade, AAAA-MM-JJ (défaut : demain)")
    ap.add_argument("--envies", default="", help="ce qui te ferait plaisir : « surtout les oiseaux », « des orchidées »...")
    ap.add_argument("--position", default=None, metavar="LAT,LON", help="la position exacte, si le nom du lieu ne suffit pas")
    ap.add_argument("--llm", default="ollama:ministral-3:8b", help="modèle qui choisit les espèces : ollama:<modèle> ou none (règle fixe)")
    ap.add_argument("--sortie", default=None, help="dossier de la fiche (défaut : sortie/preparations/<date>_<lieu>/)")
    ap.add_argument("--cache", default=None, help="dossier du cache hors-ligne")
    ap.add_argument("--collection", default=None, metavar="DOSSIER", help="dossier de ta collection (défaut : collection/ dans le cache)")
    ap.add_argument("--hors-ligne", action="store_true", help="aucune connexion : la liste hors-ligne, par zones d'environ 100 km")
    a = ap.parse_args()
    date = dt.date.fromisoformat(a.date) if a.date else dt.date.today() + dt.timedelta(days=1)
    position = tuple(float(x) for x in a.position.replace(";", ",").split(",")) if a.position else None
    if a.llm.startswith("ollama:"):
        from .llm import verifier_ollama
        probleme = verifier_ollama(a.llm)
        if probleme:
            print("Attention : " + probleme.splitlines()[0] + " La règle fixe prépare la sortie.", flush=True)
            a.llm = "none"
    try:
        p = preparer(a.lieu, date, a.envies, a.llm, a.cache, not a.hors_ligne, a.collection, a.sortie, position)
    except ValueError as err:
        sys.exit(str(err))
    print(f"\nFiche de sortie : {p['html']}")
    print("À guetter : " + ", ".join(e["fr"] for e in p["paris"]))


if __name__ == "__main__":
    main()
