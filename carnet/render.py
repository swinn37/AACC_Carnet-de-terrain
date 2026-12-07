"""Lay out the notebook as one self-contained HTML page, and print it to an A4 PDF."""
from __future__ import annotations

import base64
import html
import io
import mimetypes
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import urllib.parse

from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import anglais, birds, decisions

HERE = pathlib.Path(__file__).parent
MIME = {".mp3": "audio/mpeg", ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".woff2": "font/woff2"}


def datauri(path: str | pathlib.Path, jpeg: bool = False) -> str:
    p = pathlib.Path(path)
    if jpeg and p.suffix == ".webp":
        # Chrome recopie un JPEG tel quel dans le PDF mais réencode un WebP sans perte (5 fois plus lourd).
        # Le JPEG n'a pas de transparence : on fait ici le « multiply » de l'écran, sur la couleur du papier (--paper).
        from PIL import Image, ImageChops
        im = Image.open(p).convert("RGBA")
        flat = Image.new("RGB", im.size, "white")
        flat.paste(im, mask=im.getchannel("A"))
        buf = io.BytesIO()
        ImageChops.multiply(flat, Image.new("RGB", im.size, (243, 234, 214))).save(buf, "JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    # types fixés ici : sous Windows, mimetypes lit le registre, qui peut dire audio/mp3 ou rien du tout
    mime = MIME.get(p.suffix.lower()) or mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def qr_svg(url: str) -> str:
    import qrcode
    import qrcode.image.svg
    return qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=0).to_string(encoding="unicode")


def render(c: dict, out_html: str, credits_html: str = "", pdf: bool = False, url_sons: str | None = None,
           carte_img: str = "", carte_seule: bool = False, langue: str | None = None) -> str:
    """pdf=True : version à imprimer (couverture illustrée, relevé, images JPEG, QR code des chants si url_sons).
    carte_img : la carte déjà peinte en image ; carte_seule : une page avec la carte seule, pour la photographier.
    Avec sa version anglaise (c["en"], carnet/anglais.py), la page porte les deux langues et un lien Français · English ;
    langue : une seule des deux (le PDF n'en imprime qu'une, le français par défaut)."""
    toutes = [("fr", c)] + ([("en", c["en"])] if c.get("en") else [])
    if langue or pdf:
        toutes = [x for x in toutes if x[0] == (langue or "fr")] or toutes[:1]
    versions = []
    for i, (L, cc) in enumerate(toutes):
        meme = i > 0  # la 2e langue reprend les images et les chants de la 1re : le fichier ne double pas
        for e in cc["entries"]:
            e["image_uri"] = datauri(e["image"], jpeg=pdf) if e.get("image") and not meme else ""
            e["audio_uri"] = datauri(e["audio"]) if e.get("audio") and not meme else ""
            e["voix_uri"] = datauri(e["voix"]) if e.get("voix") and not pdf else ""
            e["sonogram_uri"] = datauri(e["sonogram"]) if e.get("sonogram") and not meme else ""
            e["conf_class"] = {"sûr": "sur", "probable": "probable"}.get(e["confidence"], "aconfirmer")
            e["qr"] = ""
            if pdf and url_sons and e.get("bird"):
                # l'enregistrement d'où vient le chant, lu à partir du bon moment (#t= : plusieurs oiseaux par fichier)
                rec, s, _ = birds.best_window(e["bird"])
                e["qr"] = qr_svg(f"{url_sons.rstrip('/')}/{urllib.parse.quote(rec.path.name)}#t={max(0, int(s) - 1)}")
        voix = {} if pdf else {k: datauri(v) for k, v in cc.get("voix", {}).items()}  # le carnet lu à voix haute (voix.py)
        versions.append({"langue": L, "c": dict(cc, credits=credits_html), "tb": decisions.tableau(cc, L), "voix": voix,
                         "t": anglais.traducteur(L), "pre": f"{L}-" if i else "", "meme": meme})
    fonts = {k: datauri(HERE / "static" / "fonts" / f) for k, f in
             (("caveat", "caveat.woff2"), ("fell", "fell.woff2"), ("fell_italic", "fell-italic.woff2"))}
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html", "j2"]))
    v0 = versions[0]
    html = env.get_template("carnet.html.j2").render(versions=versions, c=v0["c"], fonts=fonts, pdf=pdf, voix=v0["voix"],
                                                     carte_img=carte_img, carte_seule=carte_seule, tb=v0["tb"])
    pathlib.Path(out_html).write_text(html, encoding="utf-8")
    return out_html


def credits(balade) -> str:
    """Les auteurs des photos et des sons d'une balade de démonstration (son CREDITS.md), pour le pied du carnet."""
    f = pathlib.Path(balade) / "CREDITS.md"
    if not f.exists():
        return ""
    rows = [r for r in f.read_text(encoding="utf-8").splitlines() if r.startswith("| ") and "---" not in r and "Fichier" not in r]
    return "Balade de démonstration : " + " ; ".join(html.escape(re.sub(r"\s*\|\s*", " · ", r.strip("| "))) for r in rows)


def chromium() -> str | None:
    """Edge, Chrome ou Chromium déjà installé : Edge est toujours là sous Windows."""
    for name in ("msedge", "chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(name):
            return shutil.which(name)
    roots = [os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    paths = [pathlib.Path(r) / sub for r in roots if r for sub in
             (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe")]
    paths += [pathlib.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
              pathlib.Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    return next((str(p) for p in paths if p.exists()), None)


def _headless(exe: str, tmp: pathlib.Path, *args: str) -> bool:
    try:
        root = getattr(os, "geteuid", lambda: 1)() == 0  # Chrome refuse de tourner en root (conteneur Linux) sans --no-sandbox
        subprocess.run([exe, "--headless", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp / 'profil'}",
                        *(["--no-sandbox"] if root else []), *args],
                       capture_output=True, timeout=300)
        return True
    except (OSError, subprocess.TimeoutExpired):
        return False


def _carte_jpeg(exe: str, c: dict, tmp: pathlib.Path, width: int = 2400) -> str:
    """La carte photographiée en JPEG : imprimés tels quels, ses filtres aquarelle pèseraient près de 10 Mo dans le PDF."""
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', c["carte"]["svg"])
    if not vb:
        return ""
    page, png = tmp / "carte.html", tmp / "carte.png"
    render(c, str(page), carte_seule=True)
    height = round(width * float(vb[2]) / float(vb[1]))
    _headless(exe, tmp, "--hide-scrollbars", "--force-device-scale-factor=1", f"--window-size={width},{height}",
              f"--screenshot={png}", page.as_uri())
    if not png.exists():
        return ""
    from PIL import Image
    buf = io.BytesIO()
    Image.open(png).convert("RGB").save(buf, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def to_pdf(c: dict, pdf_path: str, credits_html: str = "", url_sons: str | None = None, langue: str = "fr") -> str | None:
    """Print the notebook to an A4 PDF with the browser already on this computer, offline. None if there is none.
    langue="en" : sa version anglaise (c["en"])."""
    exe = chromium()
    if not exe:
        return None
    pdf = pathlib.Path(pdf_path).resolve()
    pdf.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:  # Edge peut tenir son profil un instant
        tmp = pathlib.Path(d)
        page = tmp / "carnet-a-imprimer.html"
        carte = _carte_jpeg(exe, c["en"] if langue == "en" and c.get("en") else c, tmp)
        render(c, str(page), credits_html, pdf=True, url_sons=url_sons, carte_img=carte, langue=langue)
        _headless(exe, tmp, "--no-pdf-header-footer", f"--print-to-pdf={pdf}", page.as_uri())
    return str(pdf) if pdf.exists() and pdf.stat().st_size else None
