"""Les espèces à protéger : ce que dit la loi et ce que disent les listes rouges de chaque espèce du carnet, là où elle
a été vue, et ce qu'il faut faire ou éviter en la croisant. Tout est lu hors ligne, dans les textes officiels.

Les statuts viennent de la « Base de connaissance Statuts » de l'INPN (PatriNat, OFB-MNHN, Licence Ouverte 2.0),
embarquée dans data/statuts.json.gz (tools/build_statuts.py) : protections nationale, régionale et départementale,
listes rouges nationale et régionales (UICN), directives européennes Habitats et Oiseaux, plans nationaux d'actions,
et listes des espèces sensibles du SINP, dont la localisation précise ne se diffuse pas. Le département de la
balade, lu dans une grille de la France (data/departements.bin.gz, IGN Admin Express), dit quelles listes
régionales s'appliquent.

Rien ici ne vient d'un modèle : le niveau, le sens de chaque statut et les conseils sont écrits par le code, d'après
les textes. Trois niveaux :
- « alerte » : espèce menacée en France (en danger critique, en danger, vulnérable) ou en danger dans la région (ou
  disparue de la région), sur une liste d'espèces sensibles du SINP, ou protégée alors que la protection est rare
  dans son groupe (plantes, insectes, mollusques...). Sa position est floutée dans tout ce qui se partage ;
- « attention » : vulnérable dans la région, quasi menacée, d'intérêt européen (directive Habitats, annexes II et IV ;
  directive Oiseaux, annexe I), sous plan national d'actions, ou cueillette réglementée dans le département ;
- « info » : protégée, comme presque toutes les espèces de son groupe (la plupart des oiseaux, amphibiens, reptiles).

    s = statut("Parnassius apollo", 42.83, 0.17, mois=7)   # -> {"niveau": "alerte", "sensible": True, ...}

La version anglaise de ces phrases est refaite à partir des mêmes données par carnet/anglais.py (statut()).
"""
from __future__ import annotations

import gzip
import json
import math
import pathlib
import re
from functools import lru_cache

HERE = pathlib.Path(__file__).parent
DATA = HERE / "data" / "statuts.json.gz"
GRILLE = HERE / "data" / "departements.bin.gz"
SOURCE = "INPN, Base de connaissance Statuts v18 (2025)"
OUTIL = "statuts officiels hors ligne (INPN, base Statuts v18)"

# la grille des départements : une case de 0,01° (environ 1,1 km sur 0,75 km), du nord-ouest au sud-est
NORD, OUEST, PAS = 51.2, -5.3, 0.01
LIGNES, COLONNES = 1000, 1500
DEPARTEMENTS = [f"{i:02d}" for i in range(1, 20)] + ["2A", "2B"] + [f"{i:02d}" for i in range(21, 96)]
# chaque département, son ancienne région (avant 2016) et sa région, sous les codes qu'emploie l'INPN
ANCIENNES = {
    "FR-A": "67 68", "FR-B": "24 33 40 47 64", "FR-C": "03 15 43 63", "FR-P": "14 50 61", "FR-D": "21 58 71 89",
    "FR-E": "22 29 35 56", "FR-F": "18 28 36 37 41 45", "FR-G": "08 10 51 52", "FR-H": "2A 2B", "FR-I": "25 39 70 90",
    "FR-Q": "27 76", "FR-J": "75 77 78 91 92 93 94 95", "FR-K": "11 30 34 48 66", "FR-L": "19 23 87",
    "FR-M": "54 55 57 88", "FR-N": "09 12 31 32 46 65 81 82", "FR-O": "59 62", "FR-R": "44 49 53 72 85",
    "FR-S": "02 60 80", "FR-T": "16 17 79 86", "FR-U": "04 05 06 13 83 84", "FR-V": "01 07 26 38 42 69 73 74"}
NOUVELLES = {"FR-A": "FR-GES", "FR-G": "FR-GES", "FR-M": "FR-GES", "FR-C": "FR-ARA", "FR-V": "FR-ARA", "FR-D": "FR-BFC",
             "FR-I": "FR-BFC", "FR-E": "FR-BRE", "FR-F": "FR-CVL", "FR-H": "FR-H", "FR-O": "FR-HDF", "FR-S": "FR-HDF",
             "FR-J": "FR-J", "FR-P": "FR-NOR", "FR-Q": "FR-NOR", "FR-B": "FR-NAQ", "FR-L": "FR-NAQ", "FR-T": "FR-NAQ",
             "FR-K": "FR-OCC", "FR-N": "FR-OCC", "FR-R": "FR-PDL", "FR-U": "FR-U"}
REGION_DE = {d: a for a, ds in ANCIENNES.items() for d in ds.split()}
# le nom de chaque région, et comment on dit « en » et « de » devant
REGIONS = {
    "FR-A": ("Alsace", "en Alsace", "d'Alsace"), "FR-B": ("Aquitaine", "en Aquitaine", "d'Aquitaine"),
    "FR-C": ("Auvergne", "en Auvergne", "d'Auvergne"), "FR-P": ("Basse-Normandie", "en Basse-Normandie", "de Basse-Normandie"),
    "FR-D": ("Bourgogne", "en Bourgogne", "de Bourgogne"), "FR-E": ("Bretagne", "en Bretagne", "de Bretagne"),
    "FR-F": ("Centre", "dans le Centre", "du Centre"), "FR-G": ("Champagne-Ardenne", "en Champagne-Ardenne", "de Champagne-Ardenne"),
    "FR-H": ("Corse", "en Corse", "de Corse"), "FR-I": ("Franche-Comté", "en Franche-Comté", "de Franche-Comté"),
    "FR-Q": ("Haute-Normandie", "en Haute-Normandie", "de Haute-Normandie"),
    "FR-J": ("Île-de-France", "en Île-de-France", "d'Île-de-France"),
    "FR-K": ("Languedoc-Roussillon", "en Languedoc-Roussillon", "du Languedoc-Roussillon"),
    "FR-L": ("Limousin", "dans le Limousin", "du Limousin"), "FR-M": ("Lorraine", "en Lorraine", "de Lorraine"),
    "FR-N": ("Midi-Pyrénées", "en Midi-Pyrénées", "de Midi-Pyrénées"),
    "FR-O": ("Nord-Pas-de-Calais", "dans le Nord-Pas-de-Calais", "du Nord-Pas-de-Calais"),
    "FR-R": ("Pays de la Loire", "dans les Pays de la Loire", "des Pays de la Loire"),
    "FR-S": ("Picardie", "en Picardie", "de Picardie"), "FR-T": ("Poitou-Charentes", "en Poitou-Charentes", "de Poitou-Charentes"),
    "FR-U": ("Provence-Alpes-Côte d'Azur", "en Provence-Alpes-Côte d'Azur", "de Provence-Alpes-Côte d'Azur"),
    "FR-V": ("Rhône-Alpes", "en Rhône-Alpes", "de Rhône-Alpes"),
    "FR-ARA": ("Auvergne-Rhône-Alpes", "en Auvergne-Rhône-Alpes", "d'Auvergne-Rhône-Alpes"),
    "FR-BFC": ("Bourgogne-Franche-Comté", "en Bourgogne-Franche-Comté", "de Bourgogne-Franche-Comté"),
    "FR-BRE": ("Bretagne", "en Bretagne", "de Bretagne"),
    "FR-CVL": ("Centre-Val de Loire", "en Centre-Val de Loire", "du Centre-Val de Loire"),
    "FR-GES": ("Grand Est", "dans le Grand Est", "du Grand Est"),
    "FR-HDF": ("Hauts-de-France", "dans les Hauts-de-France", "des Hauts-de-France"),
    "FR-NOR": ("Normandie", "en Normandie", "de Normandie"),
    "FR-NAQ": ("Nouvelle-Aquitaine", "en Nouvelle-Aquitaine", "de Nouvelle-Aquitaine"),
    "FR-OCC": ("Occitanie", "en Occitanie", "d'Occitanie"),
    "FR-PDL": ("Pays de la Loire", "dans les Pays de la Loire", "des Pays de la Loire"),
    "FR": ("France", "en France", "de France"),
}

MENACEES = {"CR", "CR*", "EN", "VU", "RE", "RE?"}
GRAVES_ICI = {"CR", "CR*", "EN", "RE", "RE?"}  # dans une région : l'alerte ; vulnérable dans la région : l'attention
CATEGORIES = {"CR": "en danger critique", "CR*": "en danger critique (peut-être déjà disparue)", "EN": "en danger",
              "VU": "vulnérable", "NT": "quasi menacée", "RE": "disparue de la région", "RE?": "peut-être disparue de la région"}
SENS = {"CR": "son risque de disparition est extrêmement élevé", "CR*": "son risque de disparition est extrêmement élevé",
        "EN": "son risque de disparition est très élevé", "VU": "son risque de disparition est élevé",
        "NT": "elle est proche du seuil des espèces menacées",
        "RE": "on la croyait disparue de la région : ton observation peut être précieuse",
        "RE?": "on la croyait peut-être disparue de la région : ton observation peut être précieuse"}
ORDRE = ["RE", "RE?", "CR*", "CR", "EN", "VU", "NT"]
VERTEBRES = {"Aves", "Mammalia", "Amphibia", "Reptilia"}
NIDS = range(3, 9)          # mars à août : la saison des nids
PONTES = range(2, 6)        # février à mai : les amphibiens à la mare
HIBERNATION = (11, 12, 1, 2, 3)

# ce que la loi interdit, d'après l'article cité (les arrêtés de protection, sur Légifrance) ; « la » : l'espèce
INTERDIT = {
    "plante": "la loi interdit de la cueillir, de la couper, de l'arracher ou de la détruire, et de la transporter ou de la vendre",
    "NV2": "la loi interdit de la détruire, et la récolter demande une autorisation",
    "NO3": "la loi interdit de la tuer, de la capturer ou de la déranger volontairement, de toucher à ses œufs et à son nid, "
           "et de détruire les lieux où elle niche et se repose",
    "NO4": "la loi interdit de la tuer, de la capturer ou de la déranger volontairement, et de toucher à ses œufs et à son nid",
    "FRAR2": "la loi interdit de la tuer, de la capturer ou de la déranger volontairement, de la transporter, et de détruire "
             "les lieux où elle se reproduit et se repose",
    "FRAR3": "la loi interdit de la tuer, de la capturer ou de l'emporter, et de la transporter ou de la vendre",
    "FRAR4": "la loi interdit de la mutiler, de la naturaliser ou de la vendre",
    "NI2": "la loi interdit de la tuer, de la capturer ou de la déranger volontairement, de toucher à ses œufs, larves et "
           "chrysalides, et de détruire les lieux où elle se reproduit",
    "NI3": "la loi interdit de la tuer, de la capturer ou de la déranger volontairement, et de toucher à ses œufs, larves et "
           "chrysalides",
    "NM2": "la loi interdit de la tuer, de la capturer ou de la déranger volontairement, et de détruire les lieux où elle se "
           "reproduit et se repose",
    "animal": "la loi interdit de la tuer, de la capturer ou de la déranger volontairement",
}
LOI = "Ne pas respecter cette protection est un délit (Code de l'environnement, article L. 415-3)."

# ce qu'il faut faire ou éviter en la croisant, groupe par groupe ; puis selon le statut et la saison
CONSEILS = {
    "oiseau": (["Observe-le aux jumelles, de loin, et éloigne-toi s'il s'agite ou lance des cris d'alarme."],
               ["T'approcher de son nid ou d'un oisillon, même pour une photo.",
                "Lui repasser son chant au téléphone pour le faire venir : la repasse le dérange."]),
    "plante": (["Photographie-la sans la toucher, et reste sur le sentier pour ne pas piétiner les pieds voisins."],
               ["La cueillir, même une seule fleur, l'arracher ou la déterrer pour un jardin."]),
    "champignon": (["Photographie-le sur place, sans le cueillir."],
                   ["Le ramasser ou piétiner l'endroit où il pousse."]),
    "amphibien": (["Observe-le sans le prendre en main : sa peau est fragile."],
                  ["Le porter d'une mare à une autre : on transporte aussi des maladies mortelles pour les amphibiens.",
                   "Retourner pierres et souches sans les remettre en place : ce sont ses abris."]),
    "reptile": (["Observe-le de loin : il s'enfuira de lui-même."],
                ["Le capturer ou le déplacer.",
                 "Retourner pierres et souches sans les remettre en place : ce sont ses abris."]),
    "mammifere": (["Observe-le de loin et en silence, sans le suivre."],
                  ["Le nourrir ou le toucher, ou approcher un jeune seul : sa mère n'est sans doute pas loin."]),
    "chauve-souris": (["Observe-la sans la toucher ; si tu en trouves une au sol, appelle un centre de soins de la faune sauvage."],
                      ["La prendre à mains nues.", "Entrer dans une grotte ou une cave où elles hibernent, de novembre à mars."]),
    "insecte": (["Photographie-le posé, sans le capturer."],
                ["Le capturer, même pour le relâcher.", "Arracher ou piétiner les plantes où il pond."]),
    "autre": (["Observe-le sur place, sans le déranger."], ["Le prélever ou le déplacer."]),
}
SAISON = {
    "oiseau": (NIDS, "C'est la saison des nids : reste sur le sentier, et passe ton chemin s'il revient sans cesse au même buisson."),
    "amphibien": (PONTES, "C'est la saison des pontes : ne marche pas dans les mares ni sur leurs bords."),
    "chauve-souris": (HIBERNATION, "C'est la saison de l'hibernation : chaque réveil lui coûte des réserves qu'elle ne retrouvera pas."),
}
FAIRE_SIGNALER = ("Signale-la à un atlas ou à une association naturaliste (bouton « Partager avec la science ») : "
                  "chaque donnée compte pour une espèce menacée.")
FAIRE_SENSIBLE = "Garde sa position pour toi : je l'ai floutée dans la copie à envoyer et dans l'export pour la science."
EVITER_SENSIBLE = ("Publier sa position exacte en ligne : une espèce rare peut être pillée par des collectionneurs ou dérangée "
                   "par l'afflux de curieux.")
FAIRE_SI = "Fais d'abord confirmer l'identification (une photo plus nette, un deuxième avis) ; d'ici là, fais comme si."
COMME = {"Aves": "la plupart des oiseaux sauvages", "Amphibia": "presque tous les amphibiens",
         "Reptilia": "presque tous les reptiles"}
INFO = {"oiseau": "on l'observe sans la déranger, et on ne touche ni à son nid ni à ses œufs.",
        "amphibien": "on l'observe sans la prendre en main.", "reptile": "on l'observe sans la capturer.",
        "autre": "on l'observe sans la déranger."}
TAMPONS = ["Espèce menacée", "Disparue de la région ?", "Espèce sensible", "Espèce protégée", "Quasi menacée",
           "Intérêt européen", "À ménager", "Menacée dans la région"]


@lru_cache(maxsize=1)
def donnees() -> dict:
    if not DATA.exists():
        return {"especes": {}, "textes": [], "libelles": {}, "zones": {}, "part_protegee": {}}
    with gzip.open(DATA, "rt", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _grille() -> bytes:
    return gzip.decompress(GRILLE.read_bytes()) if GRILLE.exists() else b""


def departement(lat: float | None, lon: float | None) -> str | None:
    """Le département (« 77 », « 2A ») d'un point de France métropolitaine ; None ailleurs. Sur la côte, la case la plus
    proche à moins de 2 km (la grille suit le trait de côte de l'IGN, simplifié)."""
    g = _grille()
    if not g or lat is None or lon is None:
        return None
    r0, c0 = int((NORD - lat) / PAS), int((lon - OUEST) / PAS)
    if not (0 <= r0 < LIGNES and 0 <= c0 < COLONNES):
        return None
    for rayon in range(0, 3):
        best = None
        for r in range(r0 - rayon, r0 + rayon + 1):
            for c in range(c0 - rayon, c0 + rayon + 1):
                if 0 <= r < LIGNES and 0 <= c < COLONNES and g[r * COLONNES + c]:
                    d = math.hypot(r - r0, c - c0)
                    if best is None or d < best[0]:
                        best = (d, g[r * COLONNES + c])
        if best:
            return DEPARTEMENTS[best[1] - 1]
    return None


def zones(dep: str | None) -> list[str]:
    """Les territoires dont les listes s'appliquent, du plus large au plus local : France, région, ancienne région,
    département."""
    if not dep:
        return []
    ancienne = REGION_DE.get(dep)
    return [z for z in dict.fromkeys(["FR", NOUVELLES.get(ancienne), ancienne, f"FR-{dep}"]) if z]


def est_departement(zone: str) -> bool:
    return bool(re.fullmatch(r"FR-(\d\d|2[AB])", zone))


def nom_zone(zone: str) -> str:
    if zone in REGIONS:
        return REGIONS[zone][0]
    return donnees()["zones"].get(zone, zone)


def en_zone(zone: str) -> str:
    """« en Île-de-France », « dans le Grand Est » ; pour un département : « dans ce département (Jura) »."""
    if zone in REGIONS:
        return REGIONS[zone][1]
    return f"dans ce département ({nom_zone(zone)})" if est_departement(zone) else f"en {nom_zone(zone)}"


def de_zone(zone: str) -> str:
    if zone in REGIONS:
        return REGIONS[zone][2]
    return f"de ce département ({nom_zone(zone)})" if est_departement(zone) else f"de {nom_zone(zone)}"


# les genres de chauves-souris de France (la liste des espèces ne donne que la classe)
CHIROPTERES = {"Barbastella", "Cnephaeus", "Eptesicus", "Hypsugo", "Miniopterus", "Myotis", "Nyctalus", "Pipistrellus",
               "Plecotus", "Rhinolophus", "Tadarida", "Vespertilio"}


def famille(groupe_liste: str, sci: str) -> str:
    """Le groupe pour les conseils : oiseau, plante, amphibien... (d'après le groupe de la liste des espèces de France)."""
    if groupe_liste == "Mammalia" and sci.split()[0] in CHIROPTERES:
        return "chauve-souris"
    return {"Aves": "oiseau", "Plantae": "plante", "Fungi": "champignon", "Amphibia": "amphibien", "Reptilia": "reptile",
            "Mammalia": "mammifere", "Insecta": "insecte"}.get(groupe_liste, "autre")


def _texte(texte_id: int) -> dict:
    t = donnees()["textes"][texte_id]
    court = re.match(r"^Arrêté(?: interministériel| ministériel| préfectoral(?: modificatif)?)?(?: n° ?\S+)? du (\d+(?:er)? "
                     r"[a-zéû]+ \d{4})", t[1])
    url = re.sub(r"^http://((?:www\.)?legifrance\.gouv\.fr|inpn\.mnhn\.fr)/", r"https://\1/", t[3] or "")  # Légifrance : en https
    return {"titre": t[1], "annee": t[2], "url": url, "court": f"arrêté du {court[1]}" if court else t[1]}


def _saison(x: list) -> str:
    rq = x[3].lower()
    return "hivernants" if "hivernant" in rq else "de passage" if ("passage" in rq or "visiteur" in rq) else "nicheurs"


def _liste_rouge(lignes: list, zone: str, oiseau: bool, mois: int | None) -> dict | None:
    """La catégorie d'une liste rouge (nationale ou d'une région) : pour un oiseau, la liste des nicheurs, ou celle des
    hivernants en hiver quand elle l'évalue ; la plus récente quand deux listes couvrent le même territoire."""
    rows = [x for x in lignes if x[0] in ("LRN", "LRR") and x[1] == zone]
    if not rows:
        return None
    if oiseau:
        voulu = "hivernants" if mois in (11, 12, 1, 2) else "nicheurs"
        rows = ([x for x in rows if _saison(x) == voulu and x[2] not in ("NA", "NE", "DD")]
                or [x for x in rows if _saison(x) == "nicheurs"] or rows)
    x = max(rows, key=lambda x: (_texte(x[4])["annee"], -ORDRE.index(x[2]) if x[2] in ORDRE else -99))
    return {"categorie": x[2], "zone": zone, "oiseaux": _saison(x) if oiseau else "", **_texte(x[4])}


def statut(sci: str, lat: float | None, lon: float | None, mois: int | None = None) -> dict | None:
    """Les statuts d'une espèce là où elle a été vue, son niveau et les conseils ; None si elle n'en a aucun qui compte
    (ou hors de France métropolitaine, où ces textes ne s'appliquent pas)."""
    from . import checklist
    D = donnees()
    ref = checklist.load().get(sci or "")
    if not ref:
        return None
    lignes = D["especes"].get(ref["sci"])
    dep = departement(lat, lon)
    if not lignes or not dep:
        return None
    ici = zones(dep)
    lignes = [x for x in lignes if x[1] in ici]
    groupe = ref.get("group", "")
    fam = famille(groupe, ref["sci"])

    protections = []
    for x in lignes:
        if x[0] in ("PN", "PR", "PD"):
            m = re.search(r":\s*Article\s*(\w+)", D["libelles"].get(x[2], ""))
            if x[0] == "PD":
                cle = ""
            elif x[2] in INTERDIT:
                cle = x[2]
            else:
                cle = "plante" if fam in ("plante", "champignon") else "animal"
            protections.append({"type": x[0], "zone": x[1], "code": x[2], "article": m[1] if m else "", "interdit": cle,
                                **_texte(x[4])})
    protections.sort(key=lambda p: (["PN", "PR", "PD"].index(p["type"]), ici.index(p["zone"])))
    national = _liste_rouge(lignes, "FR", fam == "oiseau", mois)
    regional = None
    for z in ici[1:]:
        r = _liste_rouge(lignes, z, fam == "oiseau", mois)
        if r and (regional is None or r["annee"] > regional["annee"]):
            regional = r
    listes = [r for r in (national, regional) if r and r["categorie"] in MENACEES | {"NT"}]
    europe_ = sorted({("DH", {"CDH2": "II", "CDH4": "IV"}[x[2]]) for x in lignes if x[0] == "DH" and x[2] in ("CDH2", "CDH4")}
                     | {("DO", "I") for x in lignes if x[0] == "DO" and x[2] == "CDO1"})
    pna = any(x[0] == "PNA" for x in lignes)
    sinp = sorted({x[1] for x in lignes if x[0].startswith("SENS")}, key=ici.index)

    protegee = [p for p in protections if p["type"] in ("PN", "PR")]
    grave = [r for r in listes if r["categorie"] in (MENACEES if r["zone"] == "FR" else GRAVES_ICI)]
    if grave or sinp or (protegee and groupe not in VERTEBRES):
        niveau = "alerte"
    elif listes or europe_ or pna or len(protegee) < len(protections):
        niveau = "attention"
    elif protegee:
        niveau = "info"
    else:
        return None
    s = {"niveau": niveau, "sensible": niveau == "alerte", "famille": fam, "groupe": groupe, "departement": dep,
         "mois": mois, "protections": protections, "listes": listes, "europe": [list(x) for x in europe_], "pna": pna,
         "sinp": sinp, "part_protegee": D["part_protegee"].get(groupe, 0), "source": SOURCE, "si": False}
    s["tampon"] = tampon(s)
    s.update(phrases(s))
    return s


def tampon(s: dict) -> str:
    """Le mot du tampon de la planche."""
    menace = [r for r in s["listes"] if r["categorie"] in MENACEES]
    if menace:
        r = min(menace, key=lambda r: ORDRE.index(r["categorie"]))
        if r["categorie"].startswith("RE"):
            return TAMPONS[1]
        return TAMPONS[0] if any(m["zone"] == "FR" for m in menace) else TAMPONS[7]
    if s["sinp"]:  # sa position ne se publie pas : c'est ce qui compte d'abord, protégée ou non
        return TAMPONS[2]
    if any(p["type"] in ("PN", "PR") for p in s["protections"]):
        return TAMPONS[3]
    if s["listes"]:
        return TAMPONS[4]
    if s["europe"]:
        return TAMPONS[5]
    return TAMPONS[6]


def europe(e: list) -> str:
    return {"DH": "directive Habitats", "DO": "directive Oiseaux"}[e[0]] + f", annexe {e[1]}"


def liste(r: dict) -> str:
    qui = f"des oiseaux {r['oiseaux']} " if r.get("oiseaux") else ""
    return f"{CATEGORIES[r['categorie']]} sur la liste rouge {qui}{de_zone(r['zone'])}"


def phrases(s: dict) -> dict:
    """Les phrases de l'alerte, écrites par le code : ce que dit chaque statut (avec sa source), ce qu'il faut faire,
    ce qu'il faut éviter, et la loi. Chaque ligne de « sens » : {"texte", "source", "url"}."""
    fam = s["famille"]
    sens = []
    for p in [p for p in s["protections"] if p["type"] in ("PN", "PR")][:2]:
        art = f", article {p['article']}" if p["article"] else ""
        sens.append({"texte": f"Protégée {en_zone(p['zone'])}" + (f" : {INTERDIT[p['interdit']]}." if p["interdit"] else "."),
                     "source": p["court"] + art, "url": p["url"]})
    for p in [p for p in s["protections"] if p["type"] == "PD"][:1]:
        sens.append({"texte": f"Sa cueillette est réglementée {en_zone(p['zone'])}.", "source": p["court"], "url": p["url"]})
    for r in s["listes"]:
        t = liste(r)
        sens.append({"texte": f"{t[:1].upper()}{t[1:]} : {SENS[r['categorie']]}.", "source": f"UICN, {r['annee']}",
                     "url": r["url"]})
    if s["europe"]:
        sens.append({"texte": "D'intérêt européen (" + ", ".join(europe(e) for e in s["europe"]) + ") : l'Europe demande "
                     "de protéger les lieux où elle vit.", "source": "", "url": ""})
    if s["pna"]:
        sens.append({"texte": "Un plan national d'actions est en cours pour la sauver.", "source": "", "url": ""})
    if s["sinp"]:
        sens.append({"texte": f"Sur la liste des espèces sensibles {' et '.join(de_zone(z) for z in s['sinp'])} : sa "
                     "localisation précise ne se diffuse pas au public.", "source": "SINP", "url": ""})
    faire, eviter = (list(x) for x in CONSEILS.get(fam, CONSEILS["autre"]))
    saison = SAISON.get(fam)
    if saison and s.get("mois") in saison[0]:
        faire.insert(0, saison[1])
    if any(r["categorie"] in MENACEES for r in s["listes"]):
        faire.append(FAIRE_SIGNALER)
    if s["sensible"]:
        faire.append(FAIRE_SENSIBLE)
        eviter.append(EVITER_SENSIBLE)
    if s.get("si") and s["niveau"] != "info":
        faire.insert(0, FAIRE_SI)
    prot = [p for p in s["protections"] if p["type"] in ("PN", "PR")]
    info = {"texte": "", "source": "", "url": ""}
    if prot:  # protégée comme presque toutes celles de son groupe : une ligne, sans encadré
        comme = f", comme {COMME[s['groupe']]}" if s["groupe"] in COMME else ""
        info = {"texte": f"Protégée {en_zone(prot[0]['zone'])}{comme} : {INFO.get(fam, INFO['autre'])}",
                "source": prot[0]["court"], "url": prot[0]["url"]}
    return {"sens": sens, "faire": faire, "eviter": eviter, "loi": LOI if prot else "", "info": info, "resume": resume(s)}


def resume(s: dict) -> str:
    """En quelques mots, ce qui la distingue (pour la liste « À protéger ») : la liste rouge la plus grave, sinon sa
    protection, sinon l'Europe."""
    menace = sorted(s["listes"], key=lambda r: (ORDRE.index(r["categorie"]), r["zone"] != "FR"))
    if menace:
        t = liste(menace[0])
    elif any(p["type"] in ("PN", "PR") for p in s["protections"]):
        t = "protégée " + en_zone(next(p for p in s["protections"] if p["type"] in ("PN", "PR"))["zone"])
    elif s["europe"]:
        t = "d'intérêt européen (" + ", ".join(europe(e) for e in s["europe"]) + ")"
    elif s["sinp"]:
        t = "sur la liste des espèces sensibles " + de_zone(s["sinp"][0])
    elif s["pna"]:
        t = "sous plan national d'actions"
    else:
        t = "cueillette réglementée " + en_zone(next((p["zone"] for p in s["protections"] if p["type"] == "PD"), "FR"))
    return t[:1].upper() + t[1:]


def pour_le_carnet(entries: list[dict], lat: float, lon: float, mois: int) -> dict:
    """Pose sur chaque planche son statut (e["statut"]), et rend le bilan de la balade : les espèces à protéger, et
    les autres protégées, comme presque toutes celles de leur groupe. Une espèce nommée avec doute, ou seulement
    au genre avec une piste, a son statut au conditionnel : « si c'est bien elle »."""
    rangs: dict[str, list] = {"alerte": [], "attention": [], "info": []}
    for e in entries:
        e.pop("statut", None)
        sci = e["sci"] if e["rank"] == "espèce" else e.get("piste") if e["rank"] == "genre" else None
        if not sci:
            continue
        la, lo = (e["lat"], e["lon"]) if e.get("lat") is not None else (lat, lon)
        s = statut(sci, la, lo, mois)
        if not s:
            continue
        if e["confidence"] != "sûr" or e["rank"] != "espèce":
            s["si"] = True
            s.update(phrases(s))
        e["statut"] = s
        rangs[s["niveau"]].append(e["n"])
    return {"alertes": rangs["alerte"], "attention": rangs["attention"], "info": rangs["info"],
            "departement": departement(lat, lon), "source": SOURCE}


def bilan(entries: list[dict], b: dict) -> str:
    """Le détail de l'étape du journal : combien d'espèces à protéger, lesquelles, et ce que l'agent en fait."""
    if not b.get("departement"):
        return "balade hors de France métropolitaine : les protections et les listes rouges françaises ne s'y appliquent pas"
    par_n = {e["n"]: e for e in entries}

    def nom(n):
        e = par_n[n]
        return f"{e['fr']} ({e['statut']['tampon'].lower()}{', à confirmer' if e['statut']['si'] else ''})"
    a, t, i = b["alertes"], b["attention"], b["info"]
    if not (a or t or i):
        return "aucune espèce protégée ni menacée dans ce carnet"
    morceaux = []
    if a:
        morceaux.append(f"{len(a)} à protéger : " + ", ".join(nom(n) for n in a))
    if t:
        morceaux.append(f"{len(t)} à ménager : " + ", ".join(par_n[n]["fr"] for n in t))
    if i:
        morceaux.append(f"{len(i)} autre{'s' * (len(i) > 1)} protégée{'s' * (len(i) > 1)} par la loi, comme presque "
                        "toutes celles de leur groupe")
    fin = f" ; je floute la position de {len(a)} espèce{'s' * (len(a) > 1)} dans ce qui se partage" if a else ""
    return " ; ".join(morceaux) + fin
