"""Préparer le carnet à envoyer : un seul fichier, qui s'ouvre chez n'importe qui.

Le carnet écrit par l'agent est déjà une page autonome : les aquarelles, la carte, les chants, la voix
et les polices sont dans le fichier, rien n'est chargé ailleurs. Ce module en fait une copie prête à
partir : il enlève ce qui ne marche que chez son auteur (le lien vers sa collection), parle de lui à la
troisième personne, nomme le fichier avec le lieu et la date, et sait l'alléger pour une messagerie
qui limite les pièces jointes.

    python -m carnet.partage sortie/balade-fontainebleau [--sortie fichier.html] [--max 5] [--sans-voix]

Les chants et les sonogrammes ne sont jamais retouchés : ce sont les pièces du relevé.
"""
from __future__ import annotations

import argparse
import base64
import html as html_lib
import io
import pathlib
import re
import subprocess

AQUARELLE = re.compile(r"data:image/webp;base64,([A-Za-z0-9+/=]+)")
VOIX = re.compile(r'data-voix="data:audio/mpeg;base64,([A-Za-z0-9+/=]+)"')
ATTRIBUT_VOIX = re.compile(r'\sdata-voix="[^"]*"(?:\s+data-quoi="[^"]*")?')
COLLECTION = re.compile(r'<a class="stat col"([^>]*)>(.*?)</a>', re.S)
SAISONS = re.compile(r'<a class="stat saison"([^>]*)>(.*?)</a>', re.S)
MEME_ENDROIT = re.compile(r'<a class="meme-endroit"[^>]*>(.*?) →</a>', re.S)
SANS_LIEN = re.compile(r'\s(?:href|title)="[^"]*"')
LOCAL = re.compile(r'<div class="local">.*?</div>', re.S)
ECOUTER = re.compile(r'<button type="button" class="ecouter(?:-bilan)?">.*?</button>\s*', re.S)
LECTEUR = re.compile(r'<div class="lecteur"[^>]*>.*?</div>\s*', re.S)
TITRE = re.compile(r"<title>(.*?)</title>", re.S)
H1 = re.compile(r"<h1>(.*?)</h1>", re.S)
SUB = re.compile(r'<div class="sub">(.*?)</div>', re.S)
JOUR = re.compile(r"^(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\s+", re.I)

LOCAL_AMI = ('<div class="local">Les photos et les enregistrements n\'ont jamais quitté l\'ordinateur du promeneur : '
             "tous les modèles d'IA y tournent en local. La carte, les fiches et les portraits viennent d'un cache "
             "local, rempli une fois.</div>")
ENVOI = ('<div class="envoi" style="margin-bottom:10px">Tout ce carnet tient dans ce seul fichier : les aquarelles, '
         "la carte, les chants et la voix sont dedans. Il s'ouvre dans n'importe quel navigateur, même sans "
         "connexion, et ne demande rien à personne.</div>")
# la version anglaise du carnet (carnet/anglais.py), quand elle est dans le fichier
EN = re.compile(r'<main lang="en"')
LOCAL_AMI_EN = ('<div class="local">The walker\'s photos and recordings never left their computer: every AI model runs '
                "there, locally. The map, the species sheets and the portraits come from a local cache, filled once.</div>")
ENVOI_EN = ('<div class="envoi" style="margin-bottom:10px">This whole notebook fits in this single file: the watercolours, '
            "the map and the songs are inside. It opens in any browser, even offline, and asks nothing of anyone.</div>")

# Pour tenir dans la taille demandée, du moins abîmant au plus : d'abord les aquarelles (affichées sur 320 à
# 540 px, elles en font 880), puis la voix un peu plus sourde, puis la voix retirée.
# (voix : None pour n'y pas toucher, un débit en kb/s, ou 0 pour la retirer ; aquarelles : côté maximal, qualité)
PALIERS = [(None, (780, 76)), (None, (660, 72)), (32, (660, 72)), (24, (600, 68)), (0, (600, 68)), (0, (460, 58))]


# Les espèces à protéger (carnet/statuts.py, encadré data-sensible sur leur planche) : leur position ne part pas.
# Ce qui la dit : l'heure (la carte rejoue la balade minute par minute), le lieu-dit, le repère numéroté sur la carte,
# les phrases du récit qui les nomment, le moment fort du bilan, et la voix qui lit ces passages. L'itinéraire, lui,
# reste : elle a été vue quelque part le long de la balade, pas à tel endroit.
SENSIBLE = re.compile(r'data-sensible="(\d+)"')
PLANCHE = re.compile(r'<article class="plate[^"]*" id="(?:en-)?planche-(\d+)"[^>]*>.*?</article>', re.S)
QUAND = re.compile(r'<span class="when">([^<]*)(?:<br>[^<]*)?</span>')
NOM = re.compile(r'<div class="name">(.*?)</div>', re.S)
REPERE = re.compile(r'<g class="obs"[^>]*?data-n="([^"]*)".*?</g></g>', re.S)
RECIT = re.compile(r'(<p class="recit">)(.*?)(</p>)', re.S)
COUVERTURE_VOIX = re.compile(r'(<header class="cover")\s+data-voix="[^"]*"(?:\s+data-quoi="[^"]*")?')
DOSSIER = re.compile(r'<article class="dossier.*?</article>', re.S)
JOURNAL = re.compile(r'<section class="journal">.*?</section>', re.S)
QUESTIONS = re.compile(r'<ul class="questions">.*?</ul>', re.S)
MOMENT = re.compile(r'<(a|div) class="moment[^"]*"[^>]*>.*?</\1>', re.S)
BILAN_VOIX = re.compile(r'(<section class="bilan" id="(?:en-)?bilan")\s+data-voix="[^"]*"(?:\s+data-quoi="[^"]*")?')
ECOUTER_BILAN = re.compile(r'<button type="button" class="ecouter-bilan">.*?</button>\s*', re.S)
SECRET = {"fr": "lieu gardé secret", "en": "location kept secret"}
VAGUES = {"grand", "grande", "petit", "petite", "common", "great", "little", "lesser", "greater"}


def _noms(nom: str, en: bool) -> set[str]:
    """Le nom de la planche, et le mot qui la désigne seul dans un récit (« une huppe » pour Huppe fasciée, « the
    hoopoe » pour Eurasian Hoopoe) : le premier mot en français, le dernier en anglais."""
    mots = nom.split()
    tete = mots[-1] if en else mots[0]
    return {nom} | ({tete} if len(mots) > 1 and len(tete) >= 4 and tete.lower() not in VAGUES else set())


def _sans_heure(t: str, heures: set[str]) -> str:
    """« Entendue, son chant a été enregistré à 12 h 14. » -> « Entendue, son chant a été enregistré. »"""
    for h in heures:
        t = re.sub(rf"(?:\s*\b(?:à|vers|at|around)\s+)?{re.escape(h)}\b", "", t, flags=re.I)
    t = re.sub(r"\s+([.,;:!?])", r"\1", t)
    t = re.sub(r"(^|(?<=>))\s*,\s*(\w)", lambda m: m[1] + m[2].upper(), t)  # « À 12 h 14, son chant... »
    return t


def masquer_sensibles(page: str) -> tuple[str, list[int]]:
    """La copie à envoyer, sans la position des espèces à protéger. Rend aussi leurs numéros de planche."""
    sens = sorted({int(n) for n in SENSIBLE.findall(page)})
    if not sens:
        return page, []
    heures, noms = set(), set()
    for m in PLANCHE.finditer(page):
        if int(m[1]) in sens:
            q, n = QUAND.search(m[0]), NOM.search(m[0])
            if q and q[1].strip():
                heures.add(q[1].strip())
            if n and n[1].strip():
                noms |= _noms(html_lib.unescape(n[1].strip()), ' id="en-planche-' in m[0][:200])

    def planche(m: re.Match) -> str:
        if int(m[1]) not in sens:
            return m[0]
        a = m[0]
        en = ' id="en-planche-' in a[:200]
        debut = a[:a.index(">") + 1]
        a = ATTRIBUT_VOIX.sub("", debut) + a[len(debut):]  # la voix lit l'heure et le lieu de la planche
        a = QUAND.sub(f'<span class="when">{SECRET["en" if en else "fr"]}</span>', a, count=1)
        return re.sub(r'(<p class="note">)(.*?)(</p>)', lambda x: x[1] + _sans_heure(x[2], heures) + x[3], a, flags=re.S)
    page = PLANCHE.sub(planche, page)

    def repere(m: re.Match) -> str:
        restent = [x for x in m[1].split("·") if not (x.isdigit() and int(x) in sens)]
        if not restent:
            return ""
        label = "·".join(restent)
        g = m[0].replace(f'data-n="{m[1]}"', f'data-n="{label}"', 1)
        return re.sub(r"(<text[^>]*>)[^<]*(</text></g></g>)$", lambda x: x[1] + label + x[2], g)
    page = REPERE.sub(repere, page)

    coupe = False

    def recit(m: re.Match) -> str:
        nonlocal coupe
        bouts = re.split(r"(?<=[.!?…])\s+", m[2])
        gardes = [b for b in bouts if not any(re.search(rf"(?<!\w){re.escape(html_lib.escape(n))}(?!\w)", b, re.I)
                                              or re.search(rf"(?<!\w){re.escape(n)}(?!\w)", b, re.I) for n in noms)]
        coupe = coupe or len(gardes) < len(bouts)
        return m[1] + " ".join(gardes) + m[3]
    page = RECIT.sub(recit, page)
    if coupe:  # la voix du récit le lit en entier : elle se tait
        page = COUVERTURE_VOIX.sub(r"\1", page)

    def dossier(m: re.Match) -> str:
        n = re.search(r'href="#(?:en-)?planche-(\d+)"|planche n°\s*(\d+)|plate no\.\s*(\d+)', m[0])
        if not n or int(next(x for x in n.groups() if x)) not in sens:
            return m[0]
        d = m[0]
        for h in heures:
            d = re.sub(rf"\s(?:de|at)\s{re.escape(h)}(?=</span>)", "", d)
        return d
    page = DOSSIER.sub(dossier, page)
    # le bilan : l'heure et le lieu-dit de son moment fort, et sa voix, qui les lit
    cache = False

    def moment(m: re.Match) -> str:
        nonlocal cache
        n = re.search(r'href="#(?:en-)?planche-(\d+)"', m[0])
        if not (n and int(n[1]) in sens):
            return m[0]
        cache = True
        en = 'href="#en-planche-' in m[0]
        return re.sub(r'<span class="quand">.*?</span>', f'<span class="quand">{SECRET["en" if en else "fr"]}</span>', m[0],
                      count=1, flags=re.S)
    page = MOMENT.sub(moment, page)
    if cache:
        page = ECOUTER_BILAN.sub("", BILAN_VOIX.sub(r"\1", page))

    def journal(m: re.Match) -> str:
        """Au journal, une enquête ou le bilan qui la nomme porte l'heure de la photo ou du chant : « Alouette lulu ?
        (12 h 14) · je conclus », « n° 3, 12 h 14 ; raisons... »."""
        def ligne(li: re.Match) -> str:
            t = li[0]
            for h in heures:
                t = t.replace(f" ({h})", "")
            if any(re.search(rf"(?<!\w){re.escape(html_lib.escape(x))}(?!\w)", t, re.I) for x in noms):
                for h in heures:
                    t = t.replace(h, "…")
            return t
        return re.sub(r"<li\b.*?</li>", ligne, m[0], flags=re.S)
    page = JOURNAL.sub(journal, page)
    for h in heures:
        page = QUESTIONS.sub(lambda m: m[0].replace(f"<li>{h}, ", "<li>"), page)
    return page, sens


def _texte(m: re.Match | None) -> str:
    return html_lib.unescape(re.sub(r"<[^>]+>", "", m[1])).strip() if m else ""


def infos(page: str) -> dict:
    """Le titre, le lieu et la date écrits dans le carnet (« Jeudi 18 mai 2023 · Forêt de Fontainebleau »)."""
    bouts = [b.strip() for b in _texte(SUB.search(page)).split("·")]
    date = bouts[0] if bouts else ""
    return {"titre": _texte(H1.search(page)), "date": date, "lieu": bouts[1] if len(bouts) > 1 else ""}


def nom_fichier(info: dict) -> str:
    """« Carnet de terrain - Forêt de Fontainebleau - 18 mai 2023.html » : lisible dans une boîte aux lettres."""
    date = JOUR.sub("", info.get("date", "")).strip()  # le jour de la semaine n'aide pas dans un nom de fichier
    nom = " - ".join(b for b in ("Carnet de terrain", info.get("lieu", ""), date) if b)
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", nom).strip()[:120] + ".html"


def pour_un_ami(page: str) -> tuple[str, list[str]]:
    """La copie à envoyer : plus rien qui ne marche que chez l'auteur du carnet (dans ses deux langues, s'il en a deux)."""
    page, sens = masquer_sensibles(page)
    m = EN.search(page)
    fr, en = (page[:m.start()], page[m.start():]) if m else (page, "")
    notes = []
    if sens:
        notes.append(f"position des espèces à protéger gardée secrète (planche{'s' * (len(sens) > 1)} n° "
                     f"{', '.join(map(str, sens))}) : heure, lieu-dit, repère sur la carte, phrases du récit qui les nomment")

    def _collection(m: re.Match) -> str:
        # le lien ouvre un fichier qui n'existe que chez l'auteur : le compte d'espèces reste, le lien part
        attrs = re.sub(r'\s(?:href|title)="[^"]*"', "", m[1])
        return f'<span class="stat col"{attrs}>{m[2].replace("ta collection", "sa collection")}</span>'

    fr, n = COLLECTION.subn(_collection, fr)
    if n:
        notes.append("lien vers « ma collection » enlevé : il ne mène à rien ailleurs")
    # la page des deux saisons est elle aussi à côté du carnet, chez son auteur : le tampon reste, sans lien
    fr, n = SAISONS.subn(lambda m: f'<span class="stat saison"{SANS_LIEN.sub("", m[1])}>{m[2]}</span>', fr)
    fr, n2 = MEME_ENDROIT.subn(lambda m: f'<p class="meme-endroit">{m[1]}</p>', fr)
    if n or n2:
        notes.append("liens vers la page des deux saisons enlevés : elle reste chez l'auteur")
    fr, n = LOCAL.subn(lambda m: LOCAL_AMI, fr)
    fr, n2 = re.subn("lu sur cet ordinateur", "lu sur l'ordinateur du promeneur", fr)
    if n or n2:
        notes.append("le carnet parle de son auteur à la troisième personne")
    fr, n = re.subn(r"<footer>", "<footer>\n  " + ENVOI, fr, count=1)
    if n:
        notes.append("mot pour celui qui le reçoit ajouté au pied du carnet")
    info = infos(fr)
    if info["lieu"]:  # le lieu dans l'onglet et dans le nom du fichier joint
        fr = TITRE.sub(lambda m: f"<title>Carnet de terrain · {html_lib.escape(info['lieu'])} · "
                                 f"{html_lib.escape(info['date'].lower())}</title>", fr, count=1)
    if en:
        en = _pour_un_ami_en(en, info["lieu"])
        notes.append("même chose dans la version anglaise")
    return fr + en, notes


def _pour_un_ami_en(page: str, lieu: str = "") -> str:
    """La version anglaise (carnet/anglais.py) : le même ménage, en anglais."""
    def _collection(m: re.Match) -> str:
        attrs = re.sub(r'\s(?:href|title)="[^"]*"', "", m[1])
        return f'<span class="stat col"{attrs}>{m[2].replace("your collection", "their collection")}</span>'
    page = COLLECTION.sub(_collection, page)
    page = SAISONS.sub(lambda m: f'<span class="stat saison"{SANS_LIEN.sub("", m[1])}>{m[2]}</span>', page)
    page = MEME_ENDROIT.sub(lambda m: f'<p class="meme-endroit">{m[1]}</p>', page)
    page = LOCAL.sub(lambda m: LOCAL_AMI_EN, page)
    page = re.sub(r"<footer>", "<footer>\n  " + ENVOI_EN, page, count=1)
    if lieu:  # l'onglet, quand on passe en anglais : « Field notebook · lieu · date »
        page = re.sub(r'(<main lang="en"[^>]*data-titre="[^"·]*·)\s*', lambda m: f"{m[1]} {html_lib.escape(lieu)} · ", page,
                      count=1)
    return page


def retirer_voix(page: str) -> tuple[str, int]:
    """Enlève le carnet lu à voix haute (le plus lourd après les aquarelles) : le script se tait de lui-même."""
    n = len(VOIX.findall(page))
    page = ATTRIBUT_VOIX.sub("", page)
    page = ECOUTER.sub("", page)
    page = LECTEUR.sub("", page)
    return page, n


def _ffmpeg(data: bytes, kbps: int) -> bytes | None:
    from .birds import ffmpeg_exe
    try:
        r = subprocess.run([ffmpeg_exe(), "-loglevel", "error", "-i", "pipe:0", "-ac", "1", "-b:a", f"{kbps}k",
                            "-f", "mp3", "pipe:1"], input=data, capture_output=True, check=True)
        return r.stdout or None
    except (OSError, SystemExit, subprocess.CalledProcessError):
        return None


def voix_plus_sourde(page: str, kbps: int) -> dict[str, str]:
    """La voix réencodée moins fine : {ancien base64 -> nouveau}. Vide si ffmpeg manque."""
    out = {}
    for b64 in dict.fromkeys(VOIX.findall(page)):
        mp3 = _ffmpeg(base64.b64decode(b64), kbps)
        neuf = base64.b64encode(mp3).decode() if mp3 else b64
        if len(neuf) < len(b64):
            out[b64] = neuf
    return out


def aquarelles_plus_petites(page: str, cote: int, qualite: int) -> dict[str, str]:
    """Les aquarelles réduites et réencodées : {ancien base64 -> nouveau}. Les sonogrammes restent intacts."""
    from PIL import Image
    out = {}
    for b64 in dict.fromkeys(AQUARELLE.findall(page)):
        try:
            im = Image.open(io.BytesIO(base64.b64decode(b64)))
            im.load()
        except Exception:
            continue
        if max(im.size) > cote:
            im.thumbnail((cote, cote))
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=qualite, method=4)  # RGBA : la transparence du papier est gardée
        # (method=6 gagne 7 % de plus, mais 3,6 s par aquarelle au lieu de 0,15 s)
        neuf = base64.b64encode(buf.getvalue()).decode()
        if len(neuf) < len(b64):
            out[b64] = neuf
    return out


def _applique(page: str, remplacements: dict[str, str]) -> str:
    for vieux, neuf in remplacements.items():
        page = page.replace(vieux, neuf)
    return page


def taille(page: str) -> int:
    return len(page.encode("utf-8"))


def alleger(page: str, max_octets: int) -> tuple[str, list[str]]:
    """Descend sous max_octets en abîmant le moins possible. Le carnet d'origine sert à chaque essai :
    rien n'est réencodé deux fois. Si le but n'est pas atteignable, rend le plus léger obtenu."""
    if taille(page) <= max_octets:
        return page, []
    memo_voix: dict[int, dict[str, str]] = {}
    memo_img: dict[tuple, dict[str, str]] = {}
    sans_ffmpeg = False
    essai, notes = page, []

    def fini(essai: str, notes: list[str]) -> tuple[str, list[str]]:
        if sans_ffmpeg and VOIX.search(essai):
            notes.append("voix laissée telle quelle : ffmpeg introuvable")
        return essai, notes

    for kbps, img in PALIERS:
        notes = []
        essai = page
        if kbps == 0:
            essai, n = retirer_voix(essai)
            if n:
                notes.append(f"carnet lu à voix haute retiré ({n} passages)")
        elif kbps:
            r = memo_voix.setdefault(kbps, voix_plus_sourde(page, kbps))
            essai = _applique(essai, r)
            if r:
                notes.append(f"voix réencodée à {kbps} kb/s")
            elif VOIX.search(page):
                sans_ffmpeg = True
        if img:
            r = memo_img.setdefault(img, aquarelles_plus_petites(page, *img))
            essai = _applique(essai, r)
            if r:
                notes.append(f"aquarelles réduites à {img[0]} px (qualité {img[1]})")
        if taille(essai) <= max_octets:
            return fini(essai, notes)
    notes.append("je n'ai pas pu descendre plus bas sans abîmer les chants : ils restent intacts")
    return fini(essai, notes)


def mo(octets: int) -> str:
    if octets < 950_000:
        return f"{round(octets / 1000)} ko"
    return f"{octets / 1e6:.1f} Mo".replace(".", ",")


def partager(source, sortie=None, max_mo: float | None = None, avec_voix: bool = True) -> dict:
    """Écrit la copie à envoyer et dit ce qu'elle contient. source : un carnet.html ou son dossier."""
    src = pathlib.Path(source)
    if src.is_dir():
        src = src / "carnet.html"
    if not src.is_file():
        raise SystemExit(f"Je ne trouve pas le carnet : {src}")
    page = src.read_text(encoding="utf-8")
    avant = taille(page)
    page, notes = pour_un_ami(page)
    if not avec_voix:
        page, n = retirer_voix(page)
        if n:
            notes.append(f"carnet lu à voix haute retiré ({n} passages)")
    if max_mo:
        page, notes_legeres = alleger(page, int(max_mo * 1e6))
        notes += notes_legeres
    dest = pathlib.Path(sortie) if sortie else src.parent
    if dest.is_dir() or not dest.suffix:
        dest = dest / nom_fichier(infos(page))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page, encoding="utf-8")
    return {"chemin": str(dest), "nom": dest.name, "octets": taille(page), "avant": avant, "notes": notes,
            "chants": len(re.findall(r'data-src="data:audio', page)), "voix": len(VOIX.findall(page))}


def main():
    ap = argparse.ArgumentParser(prog="carnet.partage",
                                 description="Prépare le carnet à envoyer : un seul fichier, qui s'ouvre chez n'importe qui.")
    ap.add_argument("carnet", help="le carnet.html à partager, ou son dossier")
    ap.add_argument("--sortie", default=None, help="fichier ou dossier à écrire (défaut : à côté du carnet, « Carnet de terrain - lieu - date.html »)")
    ap.add_argument("--max", type=float, default=None, metavar="MO",
                    help="taille à ne pas dépasser, en Mo : voix un peu plus sourde et aquarelles plus petites s'il le faut (les chants restent intacts)")
    ap.add_argument("--sans-voix", action="store_true", help="ne pas envoyer le carnet lu à voix haute (bien plus léger)")
    a = ap.parse_args()
    r = partager(a.carnet, a.sortie, a.max, avec_voix=not a.sans_voix)
    for n in r["notes"]:
        print(" ·", n)
    print(f"\nCarnet prêt à envoyer : {r['chemin']}  ({mo(r['octets'])}"
          + (f", {mo(r['avant'])} avant" if r["avant"] - r["octets"] > 50_000 else "") + ")")
    print("Un seul fichier : tout est dedans, il s'ouvre dans n'importe quel navigateur, même sans connexion.")


if __name__ == "__main__":
    main()
