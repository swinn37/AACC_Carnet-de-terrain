"""Build the protection and red-list statuses of the species of France, read offline by carnet/statuts.py (run once).

Two files in carnet/data/:
- statuts.json.gz : for every species of carnet/data/especes_france.tsv.gz that has one, its official statuses in
  metropolitan France, from the « Base de connaissance Statuts » of the INPN (PatriNat, OFB-MNHN), Licence Ouverte 2.0:
  national, regional and departmental protection (PN, PR, PD), national and regional red lists (LRN, LRR), EU
  Habitats and Birds directives (DH, DO), national action plans (PNA) and the SINP lists of sensitive species
  (SENSNAT, SENSREG, SENSDEP). Overseas territories, ZNIEFF and hunting/trade rules are left out.
- departements.bin.gz : the département of every 0.01° cell of metropolitan France (IGN Admin Express, through
  github.com/gregoiredavid/france-geojson), so that the notebook knows which regional lists apply, without network.

The names of the checklist (iNaturalist) are matched to TAXREF v18 (its synonyms included), then to the statuses of
the valid taxon (CD_REF). Inputs, downloaded once (the INPN site refuses scripts; GeoNature keeps the same files):
    https://geonature.fr/data/inpn/taxonomie/BDC-STATUTS-v18.zip       -> bdc_statuts_18.csv
    https://geonature.fr/data/inpn/taxonomie/TAXREF_v18_2025.zip       -> TAXREFv18.txt
    https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements.geojson

    python tools/build_statuts.py bdc_statuts_18.csv TAXREFv18.txt departements.geojson
"""
from __future__ import annotations

import csv
import gzip
import html
import json
import pathlib
import re
import sys
from collections import defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from carnet import statuts  # noqa: E402  (la grille et les régions : mêmes constantes à la lecture)

DATA = pathlib.Path(__file__).resolve().parents[1] / "carnet" / "data"
TYPES = {"PN", "PR", "PD", "LRN", "LRR", "DH", "DO", "PNA", "SENSNAT", "SENSREG", "SENSDEP"}
NATIONAL = {"France métropolitaine", "France"}
DOM = {"FR-GP", "FR-GF", "FR-MQ", "FR-RE", "FR-YT"}
csv.field_size_limit(10_000_000)


def sans_balises(t: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t or ""))).strip()


def texte_court(row: dict) -> tuple[str, str]:
    """Le titre du texte (en italique dans la citation de l'INPN, sinon la citation jusqu'au premier point) et son année."""
    cit = row["FULL_CITATION"] or ""
    m = re.search(r"<em>(.*?)</em>", cit)
    titre = sans_balises(m[1]) if m and len(sans_balises(m[1])) > 12 else sans_balises(cit).split(". ")[0]
    if row["CD_TYPE_STATUT"] in ("PN", "PR", "PD"):  # un arrêté : son titre est toute la citation
        titre = sans_balises(cit).rstrip(".")
    an = re.findall(r"\b(19[5-9]\d|20[0-4]\d)\b", sans_balises(cit))
    return titre.strip(" .")[:300], (an[0] if an else "")


def taxref(path: str) -> tuple[dict[str, int], dict[str, int]]:
    """Nom scientifique (sans auteur, en minuscules) -> CD_REF du taxon valide, pour les espèces et leurs synonymes ;
    et nom français (en minuscules) -> CD_REF, quand un seul taxon le porte (iNaturalist suit parfois une autre
    taxonomie : Nannus troglodytes y est le Troglodytes troglodytes de TAXREF, tous deux « Troglodyte mignon »)."""
    noms: dict[str, int] = {}
    vern: dict[str, set] = defaultdict(set)
    with open(path, encoding="utf-8") as f:
        r = csv.reader(f, delimiter="\t")
        tete = next(r)
        i_nom, i_ref, i_rang, i_vern = tete.index("LB_NOM"), tete.index("CD_REF"), tete.index("RANG"), tete.index("NOM_VERN")
        for row in r:
            if row[i_rang] in ("ES", "SSES", "VAR") and row[i_ref]:
                cle = row[i_nom].lower()
                if row[i_rang] == "ES" or cle not in noms:
                    noms.setdefault(cle, int(row[i_ref]))
                if row[i_rang] == "ES":
                    for v in row[i_vern].split(","):
                        if v.strip():
                            vern[v.strip().lower()].add(int(row[i_ref]))
    return noms, {v: next(iter(refs)) for v, refs in vern.items() if len(refs) == 1}


def grille(geojson: str) -> bytes:
    """Le numéro du département (1..96, 0 hors de France) de chaque case de 0,01°, ligne par ligne du nord au sud."""
    from PIL import Image, ImageDraw
    deps = json.loads(pathlib.Path(geojson).read_text(encoding="utf-8"))
    im = Image.new("L", (statuts.COLONNES, statuts.LIGNES), 0)
    d = ImageDraw.Draw(im)

    def px(lon, lat):
        return ((lon - statuts.OUEST) / statuts.PAS, (statuts.NORD - lat) / statuts.PAS)
    for feat in deps["features"]:
        code = feat["properties"]["code"]
        k = statuts.DEPARTEMENTS.index(code) + 1
        g = feat["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            d.polygon([px(*p) for p in poly[0]], fill=k)
            for trou in poly[1:]:
                d.polygon([px(*p) for p in trou], fill=0)
    return im.tobytes()


def main(bdc: str, taxref_txt: str, geojson: str):
    cl = {}
    with gzip.open(DATA / "especes_france.tsv.gz", "rt", encoding="utf-8") as f:
        next(f)
        for line in f:
            sci, _fr, groupe, n = line.rstrip("\n").split("\t")
            cl[sci] = (groupe, int(n), _fr)
    syn = {}
    for row in (DATA / "synonymes.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        if row:
            vieux, neuf = row.split("\t")
            syn.setdefault(neuf.lower(), []).append(vieux.lower())
    noms, vern = taxref(taxref_txt)
    print(len(noms), "noms TAXREF", flush=True)

    par_ref: dict[int, list] = defaultdict(list)
    textes: dict[tuple, int] = {}
    liste_textes: list = []
    libelles: dict[str, str] = {}
    zones: dict[str, str] = {"FR": "France"}
    with open(bdc, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            t = row["CD_TYPE_STATUT"]
            if t not in TYPES:
                continue
            iso = row["CD_ISO3166_2"]
            if row["LB_ADM_TR"] in NATIONAL and row["NIVEAU_ADMIN"] in ("Territoire", "État"):
                zone = "FR"
            elif iso and iso not in DOM and row["NIVEAU_ADMIN"] in ("Région", "Ancienne région", "Département"):
                zone = iso
                zones[iso] = row["LB_ADM_TR"]
            else:
                continue
            titre, an = texte_court(row)
            cle = (t, titre, an, row["DOC_URL"] or "")
            if cle not in textes:
                textes[cle] = len(liste_textes)
                liste_textes.append([t, titre, an, row["DOC_URL"] or ""])
            if t in ("PN", "PR", "PD", "DH", "DO"):
                libelles[row["CODE_STATUT"]] = sans_balises(row["LABEL_STATUT"])
            par_ref[int(row["CD_REF"])].append([t, zone, row["CODE_STATUT"], sans_balises(row["RQ_STATUT"])[:60],
                                                textes[cle]])
    print(sum(map(len, par_ref.values())), "statuts pour", len(par_ref), "taxons", flush=True)

    especes, sans, par_nom_fr = {}, 0, []
    for sci, (_g, _n, fr) in cl.items():
        refs = [noms.get(n) for n in [sci.lower()] + syn.get(sci.lower(), [])]
        ref = next((r for r in refs if r), None)
        if ref is None and fr:  # un nom latin qu'ignore TAXREF : son nom français, s'il désigne un seul taxon
            ref = vern.get(fr.lower())
            if ref:
                par_nom_fr.append(sci)
        if ref is None:
            sans += 1
            continue
        if ref not in par_ref:
            continue
        lignes = sorted({tuple(x) for x in par_ref[ref]})
        especes[sci] = [list(x) for x in lignes]
    print(len(especes), "espèces de la liste ont un statut ;", len(par_nom_fr), "retrouvées par leur nom français ;", sans,
          "absentes de TAXREF", flush=True)

    # la part des observations de chaque groupe qui portent sur une espèce protégée en France (protection « banale »)
    obs, prot = defaultdict(int), defaultdict(int)
    for sci, (groupe, n, _fr) in cl.items():
        obs[groupe] += n
        if any(x[0] == "PN" and x[1] == "FR" for x in especes.get(sci, [])):
            prot[groupe] += n
    part = {g: round(prot[g] / obs[g], 2) for g in obs if obs[g]}
    print("part protégée :", {g: p for g, p in sorted(part.items(), key=lambda x: -x[1]) if p})

    sortie = {"source": "INPN, Base de connaissance Statuts v18 (janvier 2025), PatriNat (OFB-MNHN), Licence Ouverte 2.0",
              "textes": liste_textes, "libelles": libelles, "zones": zones, "part_protegee": part, "especes": especes}
    with gzip.open(DATA / "statuts.json.gz", "wt", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, separators=(",", ":"))
    with gzip.open(DATA / "departements.bin.gz", "wb", compresslevel=9) as f:
        f.write(grille(geojson))
    for p in ("statuts.json.gz", "departements.bin.gz"):
        print("écrit", DATA / p, (DATA / p).stat().st_size, "octets")


if __name__ == "__main__":
    main(*sys.argv[1:4])
