"""Lay out the notebook as one self-contained HTML page (and optionally a PDF)."""
from __future__ import annotations

import base64
import mimetypes
import pathlib

from jinja2 import Environment, FileSystemLoader, select_autoescape

HERE = pathlib.Path(__file__).parent


def datauri(path: str | pathlib.Path) -> str:
    p = pathlib.Path(path)
    mime = mimetypes.guess_type(p.name)[0] or {"webp": "image/webp", "woff2": "font/woff2"}.get(p.suffix[1:], "application/octet-stream")
    if p.suffix == ".woff2":
        mime = "font/woff2"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def render(c: dict, out_html: str, credits_html: str = "") -> str:
    for e in c["entries"]:
        e["image_uri"] = datauri(e["image"]) if e.get("image") else ""
        e["audio_uri"] = datauri(e["audio"]) if e.get("audio") else ""
        e["sonogram_uri"] = datauri(e["sonogram"]) if e.get("sonogram") else ""
        e["conf_class"] = {"sûr": "sur", "probable": "probable"}.get(e["confidence"], "aconfirmer")
    fonts = {k: datauri(HERE / "static" / "fonts" / f) for k, f in
             (("caveat", "caveat.woff2"), ("fell", "fell.woff2"), ("fell_italic", "fell-italic.woff2"))}
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html", "j2"]))
    html = env.get_template("carnet.html.j2").render(c=dict(c, credits=credits_html), fonts=fonts)
    pathlib.Path(out_html).write_text(html, encoding="utf-8")
    return out_html


def to_pdf(html_path: str, pdf_path: str) -> str | None:
    """Print the notebook to A4 PDF with a headless Chromium, if Playwright is installed."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(pathlib.Path(html_path).resolve().as_uri())
        pg.wait_for_timeout(600)
        pg.pdf(path=pdf_path, format="A4", print_background=True, margin={"top": "12mm", "bottom": "12mm", "left": "12mm", "right": "12mm"})
        b.close()
    return pdf_path
