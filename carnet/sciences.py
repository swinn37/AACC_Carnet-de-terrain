"""Partager avec les sciences participatives : les observations dont l'agent est sûr, prêtes à importer sur
iNaturalist, sur Faune-France ou dans tout outil qui lit le Darwin Core (GBIF, atlas, associations).

    python -m carnet.sciences sortie/                     (le dossier d'un carnet déjà écrit, qui contient carnet.json)
    python -m carnet.sciences exemple/pc-rtx5080/fontainebleau-8b.json --balade demo/balade-fontainebleau

Rien n'est envoyé : tout s'écrit dans sciences-participatives/, à côté du carnet, et c'est le promeneur qui choisit où
l'envoyer, avec son compte. Seul part ce que le carnet affirme sans doute : l'espèce quand elle est sûre, ou le genre
seul, signalé comme tel, quand l'agent s'y est arrêté avec assurance. Le reste est gardé, avec sa raison.

Une espèce à protéger (carnet/statuts.py : menacée, ou sur une liste d'espèces sensibles du SINP) part avec sa
position floutée là où elle serait publique : arrondie au dixième de degré dans le Darwin Core, et ses photos rangées
à part pour iNaturalist (inaturalist/a-masquer/), avec la marche à suivre pour en masquer la position.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import shutil
import sys
import zipfile
from xml.sax.saxutils import escape

DOSSIER = "sciences-participatives"
AU = {"famille": "à la famille", "ordre": "à l'ordre", "classe": "à la classe", "règne": "au règne"}
VEGETAUX = {"Plante": "Plantae", "Conifère": "Plantae", "Fougère": "Plantae", "Champignon": "Fungi", "Être vivant": ""}
GROUPES_NON_ANIMAUX = {"Plantae", "Fungi", "Chromista", "Protozoa", ""}  # le groupe de la liste des espèces de France
DWC = "http://rs.tdwg.org/dwc/terms/"
TERMES = ["occurrenceID", "basisOfRecord", "eventDate", "scientificName", "taxonRank", "kingdom", "vernacularName",
          "decimalLatitude", "decimalLongitude", "geodeticDatum", "georeferenceRemarks", "locality", "occurrenceStatus",
          "recordedBy", "identifiedBy", "identificationRemarks", "identificationVerificationStatus", "samplingProtocol",
          "associatedMedia", "occurrenceRemarks", "coordinateUncertaintyInMeters", "dataGeneralizations",
          "informationWithheld"]
A_MASQUER = "a-masquer"  # les photos et les chants des espèces à protéger, pour iNaturalist
FAUNE_FRANCE = ["Date", "Heure", "Espèce", "Nom français", "Nombre", "Latitude", "Longitude", "Lieu-dit", "Commentaire"]
XMP = b"http://ns.adobe.com/xap/1.0/\x00"


# --- les observations, depuis l'agent ou depuis un carnet.json --------------------------------------------------
def depuis_entrees(entries: list[dict]) -> list[dict]:
    """Les fiches telles que l'agent les a écrites (agent.run) : chacune garde ses fichiers, son heure et sa position."""
    obs = []
    for e in entries:
        m0 = next((m for m in e["media"] if m.lat is not None), e["media"][0])
        obs.append({"n": e["n"], "sci": e["sci"], "fr": e["fr"], "rank": e["rank"], "kind": e["kind"],
                    "confidence": e["confidence"], "how": e["how"], "near": e.get("near"), "piste": e.get("piste") or "",
                    "groupe": e.get("group", ""), "quand": e["time_dt"], "lat": m0.lat, "lon": m0.lon,
                    "fichiers": [m.path for m in e["media"]], "sensible": bool((e.get("statut") or {}).get("sensible"))})
    return obs


def depuis_json(rows: list[dict], balade=None) -> list[dict]:
    """Les lignes d'un carnet.json. Un carnet écrit avant cet export n'y a ni l'heure complète ni la position :
    elles sont relues dans les fichiers de la balade (--balade), comme l'agent l'avait fait."""
    from . import ingest
    medias = {m.path.name: m for m in ingest.scan(balade).all} if balade else {}
    obs = []
    for r in rows:
        ms = [medias[f] for f in r.get("files", []) if f in medias]
        m0 = next((m for m in ms if m.lat is not None), ms[0] if ms else None)
        quand = dt.datetime.fromisoformat(r["date"]) if r.get("date") else m0.time if m0 else None
        lat, lon = (r["lat"], r["lon"]) if r.get("lat") is not None else (m0.lat, m0.lon) if m0 else (None, None)
        obs.append({"n": r["n"], "sci": r["sci"], "fr": r["fr"], "rank": r["rank"], "kind": r["kind"],
                    "confidence": r["confidence"], "how": r["how"], "near": r.get("near"), "piste": r.get("piste") or "",
                    "groupe": r.get("groupe", ""), "quand": quand, "lat": lat, "lon": lon,
                    "fichiers": [m.path for m in ms] or [pathlib.Path(f) for f in r.get("files", [])],
                    "sensible": r.get("sensible")})  # None : un carnet.json d'avant les statuts, relus à l'export
    return obs


def sensible(o: dict) -> bool:
    """Une espèce à protéger, dont la position précise ne se publie pas (carnet/statuts.py). Un carnet.json écrit
    avant les statuts ne le dit pas : ils sont relus ici, hors ligne."""
    if o.get("sensible") is not None:
        return bool(o["sensible"])
    from . import statuts
    sci = o["sci"] if o["rank"] == "espèce" else o.get("piste") if o["rank"] == "genre" else None
    if not sci or o["lat"] is None:
        return False
    s = statuts.statut(sci, o["lat"], o["lon"], o["quand"].month if o["quand"] else None)
    return bool(s and s["sensible"])


def flou(o: dict) -> tuple[str, str, int]:
    """La position arrondie au dixième de degré (une maille d'environ 11 km sur 8), et la distance qui peut la séparer
    du vrai point, en mètres (la demi-diagonale de la maille), pour coordinateUncertaintyInMeters."""
    import math
    la, lo = round(o["lat"], 1), round(o["lon"], 1)
    d = math.hypot(0.05 * 111_320, 0.05 * 111_320 * math.cos(math.radians(o["lat"])))
    return f"{la:.1f}", f"{lo:.1f}", int(math.ceil(d / 100) * 100)


def regne(o: dict) -> str:
    """Animalia, Plantae ou Fungi : d'après l'étiquette du carnet (Oiseau, Plante...) ou, pour un vieux carnet.json,
    d'après la liste des espèces de France."""
    if o.get("groupe"):
        return VEGETAUX.get(o["groupe"], "Animalia")
    if o["kind"] != "photo":
        return "Animalia"  # entendu : un oiseau (BirdNET)
    from . import checklist
    cl = checklist.load()
    ref = cl.get(o["sci"]) or cl.get(o["piste"] or "")
    groupe = (ref or {}).get("group", "")
    return {"Plantae": "Plantae", "Fungi": "Fungi"}.get(groupe, "" if groupe in GROUPES_NON_ANIMAUX else "Animalia")


def verdict(o: dict) -> tuple[str, str]:
    """« espèce » ou « genre » quand l'observation part ; sinon « » et la raison, dite au promeneur."""
    rang, conf = o["rank"], o["confidence"]
    if o["lat"] is None or o["quand"] is None:
        return "", "sans heure ni position, elle ne servirait à aucune carte"
    if conf == "sûr" and rang in ("espèce", "genre"):
        return rang, ""
    if rang == "espèce":
        return "", ("seulement probable" if conf == "probable" else conf) + " : je n'en suis pas sûr"
    if rang == "genre":
        return "", f"même le genre n'est que « {conf} »"
    return "", f"je m'arrête {AU.get(rang, 'plus haut')} : trop vague pour ces sites"


# --- ce qui accompagne chaque observation -------------------------------------------------------------------------
def outils(o: dict) -> str:
    """Qui a nommé l'espèce : le modèle, le promeneur qui l'a confirmé, ou le promeneur seul quand il l'a corrigé."""
    if "corrigé par toi" in o["how"]:
        return "l'observateur"
    qui = " ; ".join(x for x, k in (("BioCLIP 2", "photo"), ("BirdNET 2.4", "son")) if k in o["kind"])
    return qui + (", confirmé par l'observateur" if "confirmé par toi" in o["how"] else "")


def remarque(o: dict) -> str:
    """Comment l'agent l'a reconnue, et, au genre, que l'espèce n'est pas affirmée."""
    how = o["how"].replace("par toi", "par l'observateur")
    if o["export"] == "genre":
        return (f"Identifié au genre seulement : l'espèce n'est pas sûre"
                + (f" (piste : {o['piste']})" if o["piste"] else "") + f". {how}.")
    return how + "."


def description(o: dict) -> str:
    """Ce qu'iNaturalist met dans la description de l'observation : en clair, au promeneur qui l'envoie."""
    how = re.sub(r" ; (confirmé|corrigé) par toi le [^;(]+", r" ; \1 par moi", o["how"])
    if o["export"] == "genre":
        return (f"Nommé au genre seulement, l'espèce n'est pas sûre" + (f" (piste : {o['piste']})" if o["piste"] else "")
                + f". Reconnu sur mon ordinateur : {how}.")
    return f"Reconnu sur mon ordinateur : {how}."


def identifiant(o: dict) -> str:
    """Le même à chaque export d'une même observation : un atlas qui la reçoit deux fois la reconnaît."""
    cle = f"{o['quand'].isoformat()}|{o['sci']}|{o['fichiers'][0].name if o['fichiers'] else ''}"
    return "carnet-de-terrain:" + hashlib.sha1(cle.encode()).hexdigest()[:16]


def nom_export(o: dict) -> str:
    return o["sci"] + (" sp." if o["export"] == "genre" else "")


def position(o: dict) -> str:
    return f"{o['lat']:.6f}, {o['lon']:.6f}"


# --- iNaturalist : les photos et les chants, nommés ---------------------------------------------------------------
def avec_xmp(jpeg: bytes, sujet: str, texte: str) -> bytes:
    """Le JPEG tel quel (son EXIF garde l'heure et la position), avec le nom de l'espèce en mot-clé XMP (dc:subject)
    et la description (dc:description), qu'iNaturalist lit en recevant la photo. Rien n'est réencodé."""
    if jpeg[:2] != b"\xff\xd8":
        return jpeg
    paquet = ('<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
              '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
              '<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">'
              f'<dc:subject><rdf:Bag><rdf:li>{escape(sujet)}</rdf:li></rdf:Bag></dc:subject>'
              f'<dc:description><rdf:Alt><rdf:li xml:lang="x-default">{escape(texte)}</rdf:li></rdf:Alt></dc:description>'
              '</rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>').encode()
    xmp = b"\xff\xe1" + (len(XMP) + len(paquet) + 2).to_bytes(2, "big") + XMP + paquet
    i, tete, apres = 2, [], 0
    while i + 4 <= len(jpeg) and jpeg[i] == 0xFF and (0xE0 <= jpeg[i + 1] <= 0xEF or jpeg[i + 1] == 0xFE):
        n = int.from_bytes(jpeg[i + 2:i + 4], "big")
        seg = jpeg[i:i + 2 + n]
        if not seg[4:].startswith(XMP):  # un XMP déjà là (celui du téléphone) est remplacé
            tete.append(seg)
            if seg[1] == 0xE0 or seg[4:10] == b"Exif\x00\x00":
                apres = len(tete)  # le nôtre vient après JFIF et EXIF, comme le veut la norme
        i += 2 + n
    return b"\xff\xd8" + b"".join(tete[:apres]) + xmp + b"".join(tete[apres:]) + jpeg[i:]


def inaturalist(obs: list[dict], dossier: pathlib.Path) -> list[pathlib.Path]:
    """Une photo ou un chant par fichier, nommé « Nom scientifique - date heure.jpg » : iNaturalist reconnaît le nom
    du taxon dans le nom du fichier (et, pour une photo, dans ses mots-clés), l'heure et la position dans l'EXIF."""
    if dossier.exists():
        shutil.rmtree(dossier)  # refait à chaque export
    dossier.mkdir(parents=True)
    faits = []
    for o in obs:
        ici = dossier / A_MASQUER if o.get("sensible") else dossier  # à envoyer à part, position masquée
        ici.mkdir(exist_ok=True)
        for f in o["fichiers"]:
            f = pathlib.Path(f)
            if not f.is_file():
                continue
            quand = o["quand"] if f == pathlib.Path(o["fichiers"][0]) else _heure_du_fichier(f, o["quand"])
            base = f"{o['sci']} - {quand:%Y-%m-%d %Hh%M}"
            cible, k = ici / f"{base}{f.suffix.lower()}", 2
            while cible.exists():
                cible, k = ici / f"{base} ({k}){f.suffix.lower()}", k + 1
            if f.suffix.lower() in (".jpg", ".jpeg"):
                cible.write_bytes(avec_xmp(f.read_bytes(), o["sci"], description(o)))
            else:  # un chant, ou une photo HEIC, PNG... : son nom suffit
                shutil.copy2(f, cible)
            faits.append(cible)
    return faits


def _heure_du_fichier(f: pathlib.Path, defaut: dt.datetime) -> dt.datetime:
    """Une fiche « photo+son » : le chant a sa propre heure, lue dans son nom comme le fait la lecture de la balade."""
    from .ingest import TIME_IN_NAME
    m = TIME_IN_NAME.search(f.stem)
    return dt.datetime(*map(int, m.groups()), tzinfo=defaut.tzinfo) if m else defaut


# --- Faune-France : un tableur, les animaux seulement --------------------------------------------------------------
def xlsx(chemin: pathlib.Path, entetes: list[str], lignes: list[list], largeurs: list[int]):
    """Un classeur .xlsx minimal (une feuille, textes et nombres), sans bibliothèque : Excel, LibreOffice et l'import
    des sites Biolovision le lisent."""
    def col(i):
        return chr(65 + i)

    def cellule(ref, v):
        if isinstance(v, (int, float)):
            return f'<c r="{ref}"><v>{v}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>'
    rangs = "".join(f'<row r="{r}">' + "".join(cellule(f"{col(i)}{r}", v) for i, v in enumerate(ligne) if v not in ("", None))
                    + "</row>" for r, ligne in enumerate([entetes] + lignes, 1))
    cols = "".join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>' for i, w in enumerate(largeurs))
    entete = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ct = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    parties = {
        "[Content_Types].xml": entete + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f'<Override PartName="/xl/workbook.xml" ContentType="{ct}.sheet.main+xml"/>'
        f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{ct}.worksheet+xml"/></Types>',
        "_rels/.rels": entete + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": entete + '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'xmlns:r="{rel}"><sheets><sheet name="Observations" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": entete + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml": entete + '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<cols>{cols}</cols><sheetData>{rangs}</sheetData></worksheet>',
    }
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, xml in parties.items():
            z.writestr(nom, xml)


def faune_france(obs: list[dict], chemin: pathlib.Path) -> int:
    """Faune-France ne prend que les animaux. Date et heure aux formats que propose son import (jj.mm.aaaa, HH:mm),
    position en WGS84 décimal ; le nombre d'individus n'est pas compté : la case reste vide, à remplir."""
    animaux = [o for o in obs if o["regne"] == "Animalia"]
    lignes = [[f"{o['quand']:%d.%m.%Y}", f"{o['quand']:%H:%M}", nom_export(o), o["fr"] if o["export"] == "espèce" else "",
               "", round(o["lat"], 6), round(o["lon"], 6), o["near"] or "", remarque(o)] for o in animaux]
    xlsx(chemin, FAUNE_FRANCE, lignes, [11, 7, 28, 26, 8, 11, 11, 22, 70])
    return len(animaux)


# --- Darwin Core : le format d'échange du GBIF et des atlas ---------------------------------------------------------
def darwin_core(obs: list[dict], chemin: pathlib.Path, lieu: str = ""):
    """Une archive Darwin Core (occurrence.txt + meta.xml), le format que lisent le GBIF, l'INPN et les outils d'atlas.
    recordedBy (l'observateur) reste vide : c'est toi qui choisis sous quel nom tes données circulent."""
    def propre(v) -> str:
        return re.sub(r"[\t\r\n]+", " ", str(v if v is not None else "")).strip()
    lignes = ["\t".join(TERMES)]
    for o in obs:
        cache = bool(o.get("sensible"))  # espèce à protéger : position arrondie, lieu-dit retenu
        lieudit = ", ".join(x for x in (None if cache else o["near"], lieu) if x)
        la, lo, rayon = flou(o) if cache else (f"{o['lat']:.6f}", f"{o['lon']:.6f}", "")
        protocole = " ; ".join(x for x, k in (("photographie", "photo"), ("enregistrement sonore", "son")) if k in o["kind"])
        v = {"occurrenceID": identifiant(o), "basisOfRecord": "HumanObservation",
             "eventDate": o["quand"].isoformat(timespec="seconds"), "scientificName": o["sci"],
             "taxonRank": {"espèce": "species", "genre": "genus"}[o["export"]], "kingdom": o["regne"],
             "vernacularName": o["fr"] if o["export"] == "espèce" else "", "decimalLatitude": la,
             "decimalLongitude": lo, "geodeticDatum": "WGS84",
             "georeferenceRemarks": "position arrondie au dixième de degré" if cache else "position GPS de la photo"
             if o["kind"] != "son" else "position estimée à l'heure de l'enregistrement (trace GPS ou photos voisines)",
             "locality": lieudit, "occurrenceStatus": "present", "recordedBy": "", "identifiedBy": outils(o),
             "identificationRemarks": remarque(o), "identificationVerificationStatus": "unverified",
             "samplingProtocol": protocole, "associatedMedia": " | ".join(pathlib.Path(f).name for f in o["fichiers"]),
             "occurrenceRemarks": f"n° {o['n']} du carnet de terrain", "coordinateUncertaintyInMeters": rayon,
             "dataGeneralizations": "coordonnées arrondies à 0,1° (environ 10 km)" if cache else "",
             "informationWithheld": "position précise et lieu-dit : espèce menacée ou sensible (INPN, base Statuts v18), "
                                    "sur demande à l'observateur" if cache else ""}
        lignes.append("\t".join(propre(v[t]) for t in TERMES))
    meta = ('<?xml version="1.0" encoding="UTF-8"?>\n<archive xmlns="http://rs.tdwg.org/dwc/text/">\n'
            '  <core encoding="UTF-8" fieldsTerminatedBy="\\t" linesTerminatedBy="\\n" fieldsEnclosedBy="" '
            f'ignoreHeaderLines="1" rowType="{DWC}Occurrence">\n    <files><location>occurrence.txt</location></files>\n'
            '    <id index="0"/>\n'
            + "".join(f'    <field index="{i}" term="{DWC}{t}"/>\n' for i, t in enumerate(TERMES))
            + "  </core>\n</archive>\n")
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("occurrence.txt", "\n".join(lignes) + "\n")
        z.writestr("meta.xml", meta)


# --- le mode d'emploi -----------------------------------------------------------------------------------------------
def _ligne(o: dict) -> str:
    nom = f"{o['fr']} ({o['sci']})" if o["fr"] and o["fr"] != o["sci"] else o["sci"]
    return f"  n° {o['n']:<3} {_hhmm(o['quand'])}  {nom}"


def _hhmm(t) -> str:
    return f"{t.hour} h {t.minute:02d}" if t else "     "


def lisez_moi(pretes, gardees, lieu: str, date: str, demo: bool, n_faune: int, n_medias: int) -> str:
    sens = [o for o in pretes if o.get("sensible")]
    n_esp = sum(o["export"] == "espèce" for o in pretes)
    n_genre = len(pretes) - n_esp
    titre = " · ".join(x for x in (lieu, date) if x)
    t = ["Tes observations pour les sciences participatives", titre, "=" * max(48, len(titre)), ""]
    if demo:
        t += ["ATTENTION, BALADE DE DÉMONSTRATION : ces photos et ces sons viennent d'autres naturalistes (voir",
              "CREDITS.md) et les sons ont été recalés sur l'horaire de la balade. N'envoie rien en ton nom :",
              "ce dossier montre seulement ce que tu obtiendras avec ta propre balade.", ""]
    if pretes:
        t.append(f"{len(pretes)} observation(s) prête(s) à partager : {n_esp} nommée(s) à l'espèce"
                 + (f", {n_genre} au genre seulement (signalé dans chaque fichier)." if n_genre else "."))
    else:
        t.append("Aucune observation n'est assez sûre pour être partagée.")
    if gardees:
        t.append(f"{len(gardees)} gardée(s) pour toi : je n'en suis pas assez sûr pour les signer à ta place (liste en bas).")
    t += ["Rien n'est envoyé : c'est toi qui choisis où, avec ton compte.", ""]
    if pretes:
        t += ["1. iNaturalist (tout le vivant, ouvert à tous)",
              f"   Le dossier inaturalist/ ({n_medias} fichier(s)) : une photo ou un chant par fichier, le nom de",
              "   l'espèce dans le nom du fichier. Sur iNaturalist, choisis « Envoyer » et glisse-y ces fichiers :",
              "   pour une photo, l'espèce, l'heure et le lieu se remplissent seuls. Vérifie-les avant d'envoyer.",
              "   Un chant : iNaturalist ne lit ni son heure ni son lieu ; ils sont dans la liste ci-dessous.",
              "   Une photo et un chant de la même espèce : glisse l'un sur l'autre pour n'en faire qu'une observation.",
              "   La communauté relit chaque observation : ce sont ses avis qui la feront passer « de recherche ».", ""]
        if sens:
            t += [f"   Le sous-dossier {A_MASQUER}/ : {len(sens)} espèce(s) à protéger (menacée(s) ou sensible(s), voir le",
                  "   carnet). Envoie ces fichiers à part et, avant de publier, règle la « Géoconfidentialité »",
                  "   (Geoprivacy) de chaque observation sur « Masquée » (Obscured) : le public ne verra qu'une zone",
                  "   d'une vingtaine de kilomètres. iNaturalist le fait déjà seul pour beaucoup d'espèces menacées,",
                  "   pas pour toutes.", ""]
        t += [
              "2. Faune-France (les animaux)",
              f"   faune-france.xlsx : {n_faune} animal(aux), une ligne par observation. L'import de fichier",
              "   (Participer > Importer un fichier) n'est ouvert qu'aux comptes qui en ont reçu le droit ; sinon,",
              "   saisis-les sur le site ou dans NaturaList avec ce tableau sous les yeux. Le nombre d'individus",
              "   n'a pas été compté : remplis-le."]
        if sens and any(o["regne"] == "Animalia" for o in sens):
            t += ["   Ce tableau garde la position exacte des espèces à protéger (l'atlas en a besoin pour les",
                  "   suivre) : ne le donne qu'à l'atlas."]
        t += ["",
              "3. GBIF, atlas, associations : darwin-core.zip",
              "   Le format d'échange des données de biodiversité (Darwin Core), que lisent le GBIF, l'INPN et la",
              "   plupart des outils d'atlas : à donner à une association ou à un atlas local qui le demande.",
              "   L'observateur (recordedBy) est laissé vide : c'est toi qui choisis sous quel nom tes données circulent."]
        if sens:
            t += ["   Les espèces à protéger y sont à une dizaine de kilomètres près (position arrondie au dixième",
                  "   de degré, lieu-dit retiré) : la position précise reste chez toi, à donner sur demande."]
        t += ["",
              "Prêtes à partager", "-----------------"]
        for o in pretes:
            t.append(_ligne(o) + ("  · au genre seulement" if o["export"] == "genre" else "")
                     + ("  · espèce à protéger (voir plus haut)" if o.get("sensible") else ""))
            t.append(f"         {'vu' if 'photo' in o['kind'] else 'entendu'}"
                     + (f" à {o['near']}" if o["near"] else "") + f" · {position(o)} · {outils(o)}")
        t.append("")
    if gardees:
        t += ["Gardées pour toi", "----------------"]
        for o in gardees:
            t.append(_ligne(o) + f"  · {o['raison']}")
        t += ["", "Si tu sais ce que c'est, relance le carnet et réponds à mes questions : ce que tu confirmes partira",
              "avec les autres."]
    return "\n".join(t) + "\n"


# --- l'export ------------------------------------------------------------------------------------------------------
def exporter(obs: list[dict], dossier, lieu: str = "", date: str = "", balade=None, medias: bool = True) -> dict:
    """Écrit le dossier sciences-participatives : inaturalist/ (photos et chants nommés), faune-france.xlsx,
    darwin-core.zip et LISEZ-MOI.txt. Instantané : ni modèle, ni connexion."""
    d = pathlib.Path(dossier)
    d.mkdir(parents=True, exist_ok=True)
    pretes, gardees = [], []
    for o in obs:
        rang, raison = verdict(o)
        (pretes if rang else gardees).append(dict(o, export=rang, raison=raison))
    for o in pretes:
        o["regne"] = regne(o)
        o["sensible"] = sensible(o)
    quand = next((o["quand"] for o in pretes + gardees if o["quand"]), None)
    if not date and quand:
        from .agent import date_fr
        date = date_fr(quand)
    copies = inaturalist(pretes, d / "inaturalist") if medias else []
    n_faune = faune_france(pretes, d / "faune-france.xlsx")
    darwin_core(pretes, d / "darwin-core.zip", lieu)
    demo = bool(balade) and (pathlib.Path(balade) / "CREDITS.md").exists()
    texte = lisez_moi(pretes, gardees, lieu, date, demo, n_faune, len(copies))
    (d / "LISEZ-MOI.txt").write_bytes(("\ufeff" + texte).encode("utf-8"))  # le BOM : le Bloc-notes et le navigateur lisent l'UTF-8
    return {"dossier": d, "pretes": len(pretes), "espece": sum(o["export"] == "espèce" for o in pretes),
            "genre": sum(o["export"] == "genre" for o in pretes), "gardees": len(gardees), "faune_france": n_faune,
            "medias": len(copies), "demo": demo, "sensibles": sum(bool(o["sensible"]) for o in pretes),
            "gardees_detail": [{"n": o["n"], "nom": o["fr"] or o["sci"], "raison": o["raison"]} for o in gardees]}


def exporter_carnet(carnet_json, sortie=None, balade=None, lieu: str = "", date: str = "") -> dict:
    """Depuis un carnet.json déjà écrit (l'appli, ou un carnet d'avant cet export) : à côté de lui par défaut."""
    carnet_json = pathlib.Path(carnet_json)
    rows = json.loads(carnet_json.read_text(encoding="utf-8"))
    if rows and not balade and "date" not in rows[0]:
        raise ValueError("Ce carnet a été écrit avant l'export : donne aussi le dossier de la balade (--balade), "
                         "j'y relirai l'heure et la position de chaque observation.")
    return exporter(depuis_json(rows, balade), sortie or carnet_json.parent / DOSSIER, lieu, date, balade)


def resume(r: dict) -> str:
    return (f"{r['pretes']} observation(s) prête(s) pour iNaturalist, Faune-France et le GBIF"
            + (f" (dont {r['genre']} au genre seulement)" if r["genre"] else "")
            + (f", {r['sensibles']} à protéger, position masquée" if r.get("sensibles") else "")
            + f", {r['gardees']} gardée(s) pour toi : {r['dossier']}")


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(prog="carnet.sciences", description="Les observations sûres d'un carnet, prêtes à importer "
                                 "sur iNaturalist, Faune-France ou au format Darwin Core (GBIF). Rien n'est envoyé.")
    ap.add_argument("carnet", help="le dossier d'un carnet écrit (avec carnet.json), ou le fichier .json lui-même")
    ap.add_argument("--balade", default=None, help="le dossier de la balade : ses photos et ses chants vont dans inaturalist/ "
                    "(sans lui : les tableaux seulement, si le carnet.json a l'heure et la position de chaque observation)")
    ap.add_argument("--sortie", default=None, help=f"où écrire (défaut : {DOSSIER}/ à côté du carnet)")
    ap.add_argument("--lieu", default="", help="le nom du lieu, pour le mode d'emploi et la colonne locality")
    a = ap.parse_args()
    src = pathlib.Path(a.carnet)
    src = src / "carnet.json" if src.is_dir() else src
    if not src.is_file():
        sys.exit(f"Je ne trouve pas {src}")
    try:
        print(resume(exporter_carnet(src, a.sortie, a.balade, a.lieu)))
    except ValueError as ex:
        sys.exit(str(ex))


if __name__ == "__main__":
    main()
