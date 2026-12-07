"""Le téléphone, compagnon de balade (telephone/ à la racine du dépôt) : il enregistre la trace GPS, les photos,
les vidéos et les sons, sans réseau ; de retour à la maison, il envoie tout au PC par le Wi-Fi.

Ici, le côté PC. L'appli locale (appli.py) reste sur 127.0.0.1 ; ce petit serveur-ci écoute le réseau de la maison,
seulement quand on clique « Recevoir du téléphone », et ne fait qu'une chose : recevoir une balade. Il faut la clé que
le QR code donne au téléphone, et il ne garde que des photos, des sons, des vidéos et la fiche de la balade.

Il range ce qu'il reçoit en dossier de balade, comme celui qu'on glisserait dans la page :
    photos/    l'heure et la position du téléphone écrites dans l'EXIF de chaque photo
    sons/      des WAV dont le nom donne l'heure (20261207_101530.wav)
    videos/    gardées telles quelles ; leur son part dans sons/ et une image du milieu dans photos/
    trace.gpx  la trace GPS, que l'agent suit au lieu de reconstituer l'itinéraire
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import secrets
import socket
import subprocess
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# l'appli du téléphone, publiée avec le dépôt (GitHub Pages) : https est obligatoire pour le GPS et le micro
APPLI = os.environ.get("CARNET_APPLI_TELEPHONE", "https://swinn37.github.io/AACC_Carnet-de-terrain/telephone/")
PORT = 8766
CATEGORIES = {
    "photos": {".jpg", ".jpeg", ".png", ".heic", ".webp"},
    "sons": {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac"},
    "videos": {".mp4", ".mov", ".webm", ".3gp", ".mkv"},
}
FICHE = "balade.json"
RANGEE = ".rangee"  # posé quand la balade est complète et rangée
MAX_OCTETS = 4 << 30
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sans 0/O ni 1/I/L : la clé se recopie à la main si besoin


def adresse_locale() -> str | None:
    """L'adresse du PC sur le réseau de la maison (celle de la route par défaut) ; rien n'est envoyé."""
    for cible in ("192.168.1.1", "10.255.255.255", "8.8.8.8"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((cible, 9))
            ip = s.getsockname()[0]
        except OSError:
            continue
        finally:
            s.close()
        if ip and not ip.startswith(("127.", "169.254.", "0.")):
            return ip
    return None


def cle(dossier: pathlib.Path) -> str:
    """La clé du téléphone, gardée d'une fois sur l'autre : scanner le QR code une seule fois suffit."""
    f = pathlib.Path(dossier) / "telephone.json"
    try:
        k = json.loads(f.read_text(encoding="utf-8"))["cle"]
        if re.fullmatch(f"[{ALPHABET}]{{8}}", k):
            return k
    except Exception:
        pass
    k = "".join(secrets.choice(ALPHABET) for _ in range(8))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"cle": k}), encoding="utf-8")
    return k


def qr_svg(texte: str) -> str:
    import qrcode
    import qrcode.image.svg
    return qrcode.make(texte, image_factory=qrcode.image.svg.SvgPathImage, border=2).to_string(encoding="unicode")


def nom_dossier(id_: str) -> str:
    return "telephone-" + (re.sub(r"[^\w-]+", "-", str(id_), flags=re.A).strip("-")[:40] or "balade")


# --- le rangement : fiche du téléphone -> dossier de balade que l'agent sait lire -----------------------------------
def _heure(t_ms: float, tz_min: float | None) -> dt.datetime:
    """t en millisecondes ; tz comme getTimezoneOffset() en JavaScript (-60 pour UTC+1)."""
    fuseau = dt.timezone(dt.timedelta(minutes=-(tz_min or 0)))
    return dt.datetime.fromtimestamp(t_ms / 1000, fuseau)


def _dms(v: float) -> tuple:
    v = abs(v)
    d = int(v)
    m = int((v - d) * 60)
    s = round(((v - d) * 60 - m) * 60 * 10000)
    return ((d, 1), (m, 1), (s, 10000))


def ecrire_exif(photo: pathlib.Path, quand: dt.datetime, lat: float | None, lon: float | None):
    """Heure (si l'appareil ne l'a pas mise) et position (si on l'a) dans l'EXIF d'un JPEG, le reste intact."""
    import piexif
    if photo.suffix.lower() not in (".jpg", ".jpeg"):
        return
    try:
        exif = piexif.load(str(photo))
    except Exception:
        exif = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
    ex = exif.setdefault("Exif", {})
    if piexif.ExifIFD.DateTimeOriginal not in ex:
        ex[piexif.ExifIFD.DateTimeOriginal] = quand.strftime("%Y:%m:%d %H:%M:%S").encode()
    if 36881 not in ex:  # OffsetTimeOriginal
        off = quand.utcoffset() or dt.timedelta(0)
        signe, minutes = ("+" if off >= dt.timedelta(0) else "-"), abs(int(off.total_seconds())) // 60
        ex[36881] = f"{signe}{minutes // 60:02d}:{minutes % 60:02d}".encode()
    if lat is not None and lon is not None:
        exif["GPS"] = {piexif.GPSIFD.GPSLatitudeRef: b"N" if lat >= 0 else b"S", piexif.GPSIFD.GPSLatitude: _dms(lat),
                       piexif.GPSIFD.GPSLongitudeRef: b"E" if lon >= 0 else b"W", piexif.GPSIFD.GPSLongitude: _dms(lon)}
    try:
        octets = piexif.dump(exif)
    except Exception:  # une balise exotique de l'appareil : on ne garde que l'essentiel
        exif = {"0th": {k: v for k, v in exif.get("0th", {}).items() if k == piexif.ImageIFD.Orientation},
                "Exif": {k: v for k, v in ex.items() if k in (piexif.ExifIFD.DateTimeOriginal, 36881)},
                "GPS": exif.get("GPS", {}), "1st": {}, "thumbnail": None}
        octets = piexif.dump(exif)
    piexif.insert(octets, str(photo))


def ecrire_gpx(trace: list, dest: pathlib.Path, nom: str = "") -> int:
    """trace : [[t_ms, lat, lon, précision, altitude], ...] ; un segment neuf après plus de 2 minutes sans point."""
    pts = sorted((p for p in trace if len(p) >= 3 and p[1] is not None and p[2] is not None), key=lambda p: p[0])
    if not pts:
        return 0
    segs, prec = [[]], None
    for p in pts:
        if prec is not None and p[0] - prec > 120_000:
            segs.append([])
        segs[-1].append(p)
        prec = p[0]
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")  # noqa: E731
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<gpx version="1.1" creator="Carnet de terrain (téléphone)" xmlns="http://www.topografix.com/GPX/1/1">',
           f"<trk><name>{esc(nom or 'Balade')}</name>"]
    for seg in segs:
        out.append("<trkseg>")
        for p in seg:
            t = dt.datetime.fromtimestamp(p[0] / 1000, dt.timezone.utc).isoformat(timespec="milliseconds")[:-6] + "Z"
            ele = f"<ele>{float(p[4]):.1f}</ele>" if len(p) > 4 and p[4] is not None else ""
            out.append(f'<trkpt lat="{float(p[1]):.7f}" lon="{float(p[2]):.7f}">{ele}<time>{t}</time></trkpt>')
        out.append("</trkseg>")
    out.append("</trk></gpx>")
    dest.write_text("\n".join(out), encoding="utf-8")
    return len(pts)


def _duree(video: pathlib.Path, ffmpeg: str) -> float:
    r = subprocess.run([ffmpeg, "-hide_banner", "-i", str(video)], capture_output=True, text=True, errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", r.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0


def extraire_video(video: pathlib.Path, dossier: pathlib.Path, quand: dt.datetime, lat, lon) -> list[str]:
    """Le son d'une vidéo devient un enregistrement (un oiseau chante peut-être derrière), son image du milieu une photo."""
    from .birds import ffmpeg_exe
    ffmpeg = ffmpeg_exe()
    base = quand.strftime("%Y%m%d_%H%M%S") + "-video"
    faits = []
    son = dossier / "sons" / f"{base}.wav"
    son.parent.mkdir(exist_ok=True)
    r = subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "48000", str(son)],
                       capture_output=True)
    if r.returncode == 0 and son.exists() and son.stat().st_size > 1000:
        faits.append(son.relative_to(dossier).as_posix())
    else:
        son.unlink(missing_ok=True)
    image = dossier / "photos" / f"{base}.jpg"
    image.parent.mkdir(exist_ok=True)
    milieu = _duree(video, ffmpeg) / 2
    r = subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-ss", f"{milieu:.2f}", "-i", str(video), "-frames:v", "1",
                        "-q:v", "2", str(image)], capture_output=True)
    if r.returncode == 0 and image.exists():
        ecrire_exif(image, quand, lat, lon)
        faits.append(image.relative_to(dossier).as_posix())
    return faits


def chemin_sur(dossier: pathlib.Path, rel: str) -> pathlib.Path | None:
    """Un fichier rangé dans une catégorie connue, sans sortir du dossier : photos/x.jpg, sons/x.wav, videos/x.mp4."""
    parts = rel.split("/")
    if len(parts) != 2 or parts[0] not in CATEGORIES or pathlib.Path(parts[1]).suffix.lower() not in CATEGORIES[parts[0]]:
        return None
    if parts[1] in ("", ".", "..") or re.search(r"[:\\]", parts[1]) or parts[1].startswith("."):
        return None
    return dossier / parts[0] / parts[1]


def deballer(archive: pathlib.Path, dest: pathlib.Path) -> int:
    """La copie .zip faite par le téléphone (sans Wi-Fi commun avec le PC) : on n'en sort que la balade."""
    import zipfile
    n = 0
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            parts = [x for x in info.filename.replace("\\", "/").split("/") if x]
            if info.is_dir() or not parts or any(x in (".", "..") or ":" in x for x in parts):
                continue
            if parts[0] not in CATEGORIES and parts[-1] != FICHE and len(parts) > 1:
                parts = parts[1:]  # un dossier englobant : balade-du-7-decembre/photos/...
            rel = "/".join(parts)
            cible = dest / FICHE if rel == FICHE else dest / "trace.gpx" if rel == "trace.gpx" else chemin_sur(dest, rel)
            if cible is None:
                continue
            cible.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, cible.open("wb") as f:
                while bloc := src.read(1 << 20):
                    f.write(bloc)
            n += 1
    archive.unlink()
    return n


def ranger(dossier: pathlib.Path) -> dict:
    """Après l'envoi (ou pour un dossier copié depuis le téléphone) : EXIF des photos, trace GPX, vidéos."""
    dossier = pathlib.Path(dossier)
    fiche = json.loads((dossier / FICHE).read_text(encoding="utf-8"))
    tz = fiche.get("tz")
    bilan = {"photos": 0, "sons": 0, "videos": 0, "points": 0, "manquants": []}
    for m in fiche.get("medias", []):
        p = chemin_sur(dossier, str(m.get("fichier", "")))
        if p is None:
            continue
        if not p.is_file():
            bilan["manquants"].append(m["fichier"])
            continue
        quand = _heure(m.get("t") or p.stat().st_mtime * 1000, m.get("tz", tz))
        os.utime(p, (quand.timestamp(), quand.timestamp()))  # l'heure des sons sans heure dans leur nom
        cat = m["fichier"].split("/")[0]
        if cat == "photos":
            # une photo prise de la galerie garde l'heure de son EXIF ; sa position vient alors de la trace
            ecrire_exif(p, quand, m.get("lat"), m.get("lon"))
            bilan["photos"] += 1
        elif cat == "sons":
            bilan["sons"] += 1
        else:
            bilan["videos"] += 1
            try:
                for f in extraire_video(p, dossier, quand, m.get("lat"), m.get("lon")):
                    bilan["photos" if f.startswith("photos/") else "sons"] += 1
            except Exception as ex:  # pas de ffmpeg, vidéo abîmée : la vidéo reste dans videos/
                print(f"[téléphone] vidéo {p.name} : {ex}", flush=True)
    bilan["points"] = ecrire_gpx(fiche.get("trace", []), dossier / "trace.gpx", fiche.get("nom", ""))
    (dossier / RANGEE).write_text(json.dumps(bilan, ensure_ascii=False), encoding="utf-8")
    return bilan


# --- le serveur du réseau local ---------------------------------------------------------------------------------
class Reception:
    """Ce que le téléphone a envoyé, pour la page du PC qui affiche l'avancée et lance l'agent à la fin."""

    def __init__(self, envois: pathlib.Path, cle_: str, port: int = PORT, hote: str = "0.0.0.0"):
        self.envois, self.cle, self.port, self.hote = pathlib.Path(envois), cle_, port, hote
        self.srv: ThreadingHTTPServer | None = None
        self.balades: dict[str, dict] = {}
        self.verrou = threading.Lock()
        self.vu = 0.0  # dernier contact avec le téléphone

    def demarrer(self):
        if self.srv is None:
            self.srv = Serveur((self.hote, self.port), handler(self))
            self.port = self.srv.server_address[1]
            threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return self

    def arreter(self):
        if self.srv:
            self.srv.shutdown()
            self.srv.server_close()
            self.srv = None

    def etat(self) -> dict:
        ip = adresse_locale() if self.hote == "0.0.0.0" else self.hote
        adresse = f"{ip}:{self.port}" if ip else ""
        lien = f"{APPLI}#" + urllib.parse.urlencode({"pc": adresse, "cle": self.cle}) if adresse else ""
        with self.verrou:
            balades = [dict(b, id=k) for k, b in self.balades.items()]
        return {"actif": self.srv is not None, "adresse": adresse, "cle": self.cle, "lien": lien,
                "qr": qr_svg(lien) if lien else "", "balades": balades,
                "contact": round(self.vu, 1)}

    def noter(self, dossier: str, **k):
        self.vu = time.time()
        with self.verrou:
            self.balades.setdefault(dossier, {"recus": 0, "octets": 0, "total": 0, "fini": False, "nom": "", "bilan": None})
            b = self.balades[dossier]
            for cle_, v in k.items():
                b[cle_] = b[cle_] + v if cle_ in ("recus", "octets") else v


class Serveur(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"


def origine_permise(origine: str) -> bool:
    if not origine:
        return True  # pas un navigateur (curl, tests) : la clé suffit
    o = urllib.parse.urlsplit(origine)
    a = urllib.parse.urlsplit(APPLI)
    return (o.scheme, o.netloc) == (a.scheme, a.netloc) or o.hostname in ("localhost", "127.0.0.1")


def handler(rec: Reception):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _cors(self):
            origine = self.headers.get("Origin", "")
            if origine and origine_permise(origine):
                self.send_header("Access-Control-Allow-Origin", origine)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Private-Network", "true")  # anciens Chrome (Private Network Access)

        def _json(self, obj, code=200):
            corps = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def _vider(self):
            n = int(self.headers.get("Content-Length") or 0)
            while n > 0:
                bloc = self.rfile.read(min(1 << 20, n))
                if not bloc:
                    break
                n -= len(bloc)

        def _autorise(self) -> bool:
            if not origine_permise(self.headers.get("Origin", "")):
                self._vider()
                self._json({"ok": False, "raison": "origine refusée"}, 403)
                return False
            if not secrets.compare_digest(self.headers.get("X-Cle", ""), rec.cle):
                self._vider()
                self._json({"ok": False, "raison": "Ce téléphone n'est pas relié à ce PC : scanne son QR code."}, 403)
                return False
            return True

        def _route(self) -> list[str]:
            chemin = urllib.parse.urlsplit(self.path).path
            if not chemin.startswith("/telephone/"):
                return []
            return [urllib.parse.unquote(x) for x in chemin.split("/")[2:]]

        def do_OPTIONS(self):
            self.send_response(204 if origine_permise(self.headers.get("Origin", "")) else 403)
            self._cors()
            self.send_header("Access-Control-Allow-Methods", "GET, PUT, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "X-Cle, Content-Type")
            self.send_header("Access-Control-Max-Age", "600")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            r = self._route()
            if r[:1] != ["bonjour"]:
                return self._json({"ok": False}, 404)
            if self._autorise():
                rec.vu = time.time()
                self._json({"ok": True, "appli": "carnet-de-terrain", "version": 1})

        def do_PUT(self):
            """/telephone/envoi/<balade>/balade.json, ou /telephone/envoi/<balade>/<photos|sons|videos>/<fichier>."""
            r = self._route()
            if len(r) < 3 or r[0] != "envoi":
                self._vider()
                return self._json({"ok": False}, 404)
            if not self._autorise():
                return
            nom = nom_dossier(r[1])
            dossier = rec.envois / nom
            rel = "/".join(r[2:])
            dest = dossier / FICHE if rel == FICHE else chemin_sur(dossier, rel)
            n = int(self.headers.get("Content-Length") or 0)
            if dest is None or n > MAX_OCTETS:
                self._vider()
                return self._json({"ok": False, "raison": "fichier ignoré"}, 400)
            dest.parent.mkdir(parents=True, exist_ok=True)
            part = dest.with_name(dest.name + ".part")
            recu = 0
            with part.open("wb") as f:
                while recu < n:
                    bloc = self.rfile.read(min(1 << 20, n - recu))
                    if not bloc:
                        break
                    f.write(bloc)
                    recu += len(bloc)
            if recu != n:
                part.unlink(missing_ok=True)
                return self._json({"ok": False, "raison": "envoi coupé"}, 400)
            os.replace(part, dest)
            (dossier / RANGEE).unlink(missing_ok=True)
            if rel == FICHE:
                try:
                    fiche = json.loads(dest.read_text(encoding="utf-8"))
                except Exception:
                    dest.unlink(missing_ok=True)
                    return self._json({"ok": False, "raison": "fiche illisible"}, 400)
                rec.noter(nom, total=len(fiche.get("medias", [])), nom=str(fiche.get("nom", ""))[:80], fini=False,
                          debut=fiche.get("debut"))
            else:
                rec.noter(nom, recus=1, octets=n)
            self._json({"ok": True, "octets": n})

        def do_POST(self):
            """/telephone/fin/<balade> : tout est arrivé, on range ; la page du PC lance alors l'agent."""
            r = self._route()
            self._vider()
            if len(r) != 2 or r[0] != "fin":
                return self._json({"ok": False}, 404)
            if not self._autorise():
                return
            nom = nom_dossier(r[1])
            dossier = rec.envois / nom
            if not (dossier / FICHE).is_file():
                return self._json({"ok": False, "raison": "Je n'ai pas reçu la fiche de la balade."}, 400)
            try:
                bilan = ranger(dossier)
            except Exception as ex:
                return self._json({"ok": False, "raison": f"rangement impossible : {ex}"}, 500)
            if bilan["manquants"]:
                return self._json({"ok": False, "raison": "fichiers manquants", "manquants": bilan["manquants"]}, 409)
            rec.noter(nom, fini=True, bilan=bilan)
            self._json({"ok": True, "dossier": nom, **bilan})

    return H
