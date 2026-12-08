"""Assemble the demo video (1080p, with the real bird songs) from a real generated notebook.

    python tools/video/video.py --carnet sortie/carnet.html --balade demo/balade-fontainebleau \
        --machine "un PC avec une RTX 5080" --sortie exemple/video/demo.mp4

Everything shown comes from the notebook itself: the page is captured with Playwright (Node),
the agent's journal and its timings are read from the notebook, the songs are the clips the
agent cut. Needs node + playwright and ffmpeg (or the imageio-ffmpeg wheel).
"""
from __future__ import annotations

import argparse
import base64
import html as H
import json
import math
import os
import pathlib
import re
import subprocess
import sys
import tempfile

import numpy as np
from bs4 import BeautifulSoup
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from carnet.birds import ffmpeg_exe  # noqa: E402
from carnet.render import datauri  # noqa: E402

W, V, FPS, XF = 1920, 1080, 30, 0.5
FONTS = ROOT / "carnet" / "static" / "fonts"
CSS = f"""
@font-face{{font-family:"Caveat";src:url({datauri(FONTS / 'caveat.woff2')}) format("woff2");font-weight:400 700}}
@font-face{{font-family:"Fell";src:url({datauri(FONTS / 'fell.woff2')}) format("woff2")}}
@font-face{{font-family:"Fell";font-style:italic;src:url({datauri(FONTS / 'fell-italic.woff2')}) format("woff2")}}
*{{box-sizing:border-box}} html,body{{margin:0;width:{W}px;height:{V}px;overflow:hidden}}
body{{background:radial-gradient(ellipse at 50% 40%,#f6efdf 0%,#f0e5cc 70%,#e6d7b6 100%);color:#33271d;font-family:"Caveat",cursive}}
.k{{font-family:"Fell",serif;font-style:italic;color:#7a5c42}}
"""


def page(body: str, extra: str = "", transparent=False) -> str:
    bg = "html,body{background:transparent!important}" if transparent else ""
    return f"<!doctype html><html lang='fr'><head><meta charset='utf-8'><style>{CSS}{bg}{extra}</style></head><body>{body}</body></html>"


def smooth(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


class Clip:
    def __init__(self, dur, frame):
        self.dur, self.frame = dur, frame


def still(img: np.ndarray, dur: float) -> Clip:
    return Clip(dur, lambda t: img)


def load(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"))


def overlay(base: np.ndarray, rgba: np.ndarray, x: int, y: int, alpha: float = 1.0) -> np.ndarray:
    if alpha <= 0:
        return base
    h, w = rgba.shape[:2]
    out = base.copy()
    a = rgba[:, :, 3:4].astype(np.float32) / 255 * alpha
    region = out[y:y + h, x:x + w].astype(np.float32)
    out[y:y + h, x:x + w] = (region * (1 - a) + rgba[:, :, :3] * a).astype(np.uint8)
    return out


def waveform_svg(mp3: pathlib.Path, w=240, h=56) -> str:
    raw = subprocess.run([ffmpeg_exe(), "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.abs(np.frombuffer(raw, np.int16).astype(np.float32))
    env = np.array([c.max() if len(c) else 0 for c in np.array_split(x, 90)])
    env = env / (env.max() or 1)
    bars = "".join(f"<rect x='{i * w / 90:.1f}' y='{h / 2 - v * h / 2:.1f}' width='{w / 90 * .6:.1f}' height='{max(1, v * h):.1f}'/>"
                   for i, v in enumerate(env))
    return f"<svg width='{w}' height='{h}' fill='#2f5d8a'>{bars}</svg>"


MAX_MO = 9.5  # une vidéo jointe doit rester sous 10 Mo
ARTICLES = {"massif": "le", "forêt": "la", "bois": "le", "parc": "le", "vallée": "la", "marais": "le", "plateau": "le", "réserve": "la"}


def dans(lieu: str) -> str:
    """« en Camargue », mais « dans la forêt de Fontainebleau », « dans le massif du Néouvielle »."""
    mot, _, reste = lieu.partition(" ")
    art = ARTICLES.get(mot.lower())
    # ponytail: une poignée de noms communs ; un lieu qui n'y est pas garde « en »
    return f"dans {art} {mot.lower()} {reste}".strip() if art else f"en {lieu}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--carnet", required=True)
    ap.add_argument("--balade", required=True)
    ap.add_argument("--machine", default="ce PC")
    ap.add_argument("--chants", default="", help="numéros des espèces dont on joue le chant, ex. 2,8")
    ap.add_argument("--voix", action="store_true", help="voix off générée en local (Pocket TTS de Kyutai, voir carnet/voix.py)")
    ap.add_argument("--partie", choices=["tout", "presentation", "exemple"], default="tout",
                    help="presentation : le projet seul ; exemple : la balade seule, sans la présentation")
    ap.add_argument("--machine-dite", default=None, help="la machine, écrite comme elle se prononce (voix off)")
    ap.add_argument("--sortie", required=True)
    a = ap.parse_args()
    work = pathlib.Path(tempfile.mkdtemp(prefix="carnet-video-"))
    out = pathlib.Path(a.sortie); out.parent.mkdir(parents=True, exist_ok=True)

    # 1. the real notebook: capture it, read its journal, its title and its songs
    run(["node", str(ROOT / "tools/video/captures.js"), a.carnet, str(work / "cap")])
    rep = json.loads((work / "cap" / "_reperes.json").read_text())
    bands = [load(b) for b in rep["bands"]]
    pg = np.concatenate(bands, axis=0)
    PH = pg.shape[0]
    soup = BeautifulSoup(pathlib.Path(a.carnet).read_text(encoding="utf-8"), "html.parser")
    for m in soup.select("main[hidden]"):  # carnet fait avec --anglais : la version anglaise est cachée dans la page
        m.decompose()
    titre = soup.select_one("header.cover h1").get_text(strip=True)
    sous_titre = soup.select_one("header.cover .sub").get_text(strip=True)
    steps = []
    for li in soup.select("section.journal li"):
        for lien in li.select("a"):  # « les dossiers d'enquête ↑ » : un lien dans la page, pas un mot du journal
            lien.decompose()  # (pas « a » : c'est le nom des arguments)
        sec = float(li.select_one(".s").get_text().replace(",", ".").replace("s", "").strip())
        t = li.select_one(".t").get_text(strip=True)
        tool = li.select_one(".tool")
        tool = tool.get_text(strip=True) if tool else ""
        detail = li.get_text(" ", strip=True)
        detail = detail[detail.find(t) + len(t):].strip()
        if tool and detail.endswith(tool):
            detail = detail[:-len(tool)].rstrip(" ·")
        steps.append({"s": sec, "t": t, "d": detail, "tool": tool})
    total = sum(s["s"] for s in steps)
    clips = []
    for i, el in enumerate(soup.select(".song")):
        f = work / f"chant_{i}.mp3"
        f.write_bytes(base64.b64decode(el["data-src"].split(",", 1)[1]))
        clips.append(f)

    balade = pathlib.Path(a.balade)
    photos = sorted((balade / "photos").glob("*.jpg"))
    sons = sorted((balade / "sons").glob("*.mp3"))
    credits = (balade / "CREDITS.md").read_text(encoding="utf-8") if (balade / "CREDITS.md").exists() else ""
    auteurs_ph = sorted({r.split("|")[2].strip() for r in credits.splitlines() if r.startswith("| photos/")})
    auteurs_so = sorted({r.split("|")[2].strip() for r in credits.splitlines() if r.startswith("| sons/")})

    # voice-over, generated locally with Pocket TTS (optional)
    mins_dit = (f"{int(total // 60)} minute{'s' if total >= 120 else ''}" + (f" {int(total % 60)}" if total % 60 >= 10 else "")) if total >= 60 else f"{total:.0f} secondes"
    NARR = {
        "titre": "Voici Carnet de terrain. Tu rentres de balade avec des photos et des enregistrements sur ton téléphone. "
                 "Un agent d'intelligence artificielle en fait un carnet naturaliste illustré, et tes photos ne quittent jamais ton ordinateur.",
        "entree": f"Au départ, il n'y a que ça : {len(photos)} photos, avec l'heure et la position, et {len(sons)} enregistrements. "
                  "Aucun nom d'espèce.",
        "journal": f"L'agent se met au travail, sur {a.machine_dite or a.machine}. Bird Net écoute les chants. Bio Clip 2 regarde chaque photo, "
                   "parmi neuf cent cinquante mille espèces, et l'agent écarte celles qui ne vivent pas en France. "
                   f"Puis il dessine la carte, peint les planches, et Ministral écrit le carnet. En tout : {mins_dit}.",
        "cover": "Et voilà le carnet. Un titre, le récit de la journée, et les chiffres de la balade.",
        "map": "L'itinéraire est reconstitué sur les vrais sentiers, puis peint à l'aquarelle, chaque observation à sa place.",
        "plates": "Chaque espèce a sa planche, peinte d'après ta photo. Et l'agent dit toujours s'il est sûr, "
                  "s'il hésite, ou s'il faut confirmer.",
        "song": "Les oiseaux entendus ont leur sonogramme, à l'encre. Écoute.",
        "mot": "À la fin, un mot pour la prochaine sortie, avec un petit défi.",
        "journal2": "Et le journal de l'agent garde chaque étape et chaque outil. Tout a tourné en local.",
        "fin": "Carnet de terrain. Six modèles d'intelligence artificielle, tous sur ton ordinateur.",
    }
    if a.partie == "presentation":
        NARR = {"titre": NARR["titre"] + " L'agent écoute les chants avec Bird Net, reconnaît chaque espèce sur les photos avec Bio Clip 2, "
                         "et Ministral enquête sur ses doutes. Puis il dessine la carte de ta balade, peint les planches à l'aquarelle, "
                         "écrit le carnet, et te le lit à voix haute. "
                         "Dans les vidéos suivantes, trois vraies balades : la forêt de Fontainebleau, la Camargue, et le massif du Néouvielle, dans les Pyrénées.",
                "fin": NARR["fin"]}
    elif a.partie == "exemple":  # le carnet seul, comme le reçoit l'utilisateur : rien sur le projet ni la machine
        NARR = {k: v for k, v in NARR.items() if k in ("cover", "map", "plates", "song", "mot")}
        lieu = sous_titre.split("·")[-1].strip()  # ne pas redire « balade » ni le lieu s'ils sont déjà dans le titre
        NARR["cover"] = (("Voici le carnet" if titre.lower().startswith("balade") else "Voici le carnet de la balade") + f" : {titre}"
                         + ("" if lieu.lower() in titre.lower() else f", {dans(lieu)}")
                         + ". Il s'ouvre sur le récit de la journée, et les chiffres de la balade.")
    voice = {}
    if a.voix:
        (work / "narr.json").write_text(json.dumps(NARR, ensure_ascii=False), encoding="utf-8")
        try:  # l'environnement du carnet a déjà la voix, et Whisper y trouve la carte graphique
            import faster_whisper, pocket_tts  # noqa: F401
            py = [sys.executable]
        except ImportError:
            py = ["uv", "run", "--python", "3.12", "--with", "pocket-tts", "--with", "faster-whisper", "python"]
        subprocess.run(py + ["-m", "carnet.voix", str(work / "narr.json"), str(work / "voix")], check=True, cwd=ROOT)
        for k in NARR:
            f = work / "voix" / f"{k}.wav"
            with __import__("wave").open(str(f)) as w:
                voice[k] = (f, w.getnframes() / w.getframerate())
    need = lambda k: voice[k][1] if k in voice else 0.0

    # 2. cards (HTML -> PNG)
    jobs = []

    def card(name, body, extra="", transparent=False, w=W, h=V):
        f = work / f"{name}.html"
        f.write_text(page(body, extra, transparent), encoding="utf-8")
        jobs.append({"html": str(f), "png": str(work / f"{name}.png"), "w": w, "h": h, "transparent": transparent})
        return work / f"{name}.png"

    c_title = card("titre", f"""
      <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center">
        <div class="k" style="font-size:40px;letter-spacing:.04em">un agent d'IA qui tourne sur ton ordinateur</div>
        <div style="font-size:190px;font-weight:700;line-height:1;margin:18px 0 10px">Carnet de terrain</div>
        <div style="font-size:62px">Ta balade devient un carnet naturaliste illustré.</div>
        <div class="k" style="font-size:36px;margin-top:46px">{"Exemples réels : forêt de Fontainebleau, Camargue et massif du Néouvielle" if a.partie == "presentation" else f"Exemple réel : {H.escape(titre)} · {H.escape(sous_titre)}"}</div>
      </div>""")
    cols = min(7, math.ceil(len(photos) / 2))
    tiles = "".join(f"<figure><img src='{p.resolve().as_uri()}'><figcaption>{p.name}</figcaption></figure>" for p in photos)
    stiles = "".join(f"<figure class='snd'><div class='wf'>{waveform_svg(s)}</div><figcaption>{s.name}</figcaption></figure>" for s in sons)
    c_in = card("entree", f"""
      <div style="padding:60px 90px">
        <div style="font-size:84px;font-weight:700">Ce que tu rapportes de ta balade</div>
        <div class="k" style="font-size:34px;margin:4px 0 30px">{len(photos)} photos (l'heure et la position GPS sont dans le fichier) et {len(sons)} enregistrements faits au téléphone. Rien d'autre.</div>
        <div class="g">{tiles}</div><div class="g s">{stiles}</div>
      </div>""", f""".g{{display:grid;grid-template-columns:repeat({cols},1fr);gap:16px 18px}} .g.s{{grid-template-columns:repeat(6,1fr);margin-top:26px}}
      figure{{margin:0;background:#fffaf0;padding:8px 8px 4px;box-shadow:0 2px 6px rgba(60,40,20,.18)}}
      figure img{{width:100%;height:{int(210 * 7 / cols)}px;object-fit:cover;display:block}}
      .wf{{height:76px;display:flex;align-items:center;justify-content:center;background:#eef2f5}}
      figcaption{{font:15px "DejaVu Sans Mono",monospace;color:#5b4a3a;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}""")
    mins = f"{int(total // 60)} min {int(total % 60):02d} s" if total >= 60 else f"{total:.0f} s"
    jcss = """.term{position:absolute;left:90px;right:90px;top:200px;bottom:70px;background:#1f1a16;border-radius:14px;padding:34px 40px;
      box-shadow:0 10px 30px rgba(40,25,10,.35);font:22px/1.36 "DejaVu Sans Mono",monospace;color:#e9dfc9;overflow:hidden}
      .l{margin-bottom:12px} .s{color:#9fc29a;display:inline-block;width:120px} .t{color:#f3d58a;font-weight:bold}
      .d{color:#d8ccb4} .tool{color:#8fb3d9;font-style:italic} .cur{display:inline-block;width:14px;height:26px;background:#e9dfc9;vertical-align:-4px}"""
    c_jour = []
    for n in range(len(steps) + 1):
        lines = "".join(
            f"<div class='l'><span class='s'>{s['s']:6.1f} s</span><span class='t'>{H.escape(s['t'])}</span>"
            f"<br><span style='display:inline-block;width:120px'></span><span class='d'>{H.escape(s['d'][:118] + ('…' if len(s['d']) > 118 else ''))}</span>"
            f"{' · <span class=tool>' + H.escape(s['tool']) + '</span>' if s['tool'] else ''}</div>"
            for s in steps[max(0, n - 7):n]) + ("<span class='cur'></span>" if n < len(steps) else
                                              f"<div class='l' style='color:#9fc29a'>Carnet écrit. {mins} au total.</div>")
        c_jour.append(card(f"journal_{n}", f"""
          <div style="padding:58px 90px 0"><div style="font-size:84px;font-weight:700;line-height:1">L'agent se met au travail</div>
          <div class="k" style="font-size:34px;margin-top:8px">sur {H.escape(a.machine)}, sans rien envoyer en ligne : {mins} en tout (ici en accéléré)</div></div>
          <div class="term">{lines}</div>""", jcss))
    caps = {}
    for key, txt in {"cover": "Le carnet est prêt : titre, récit de la journée, chiffres de la balade",
                     "map": "L'itinéraire, reconstitué sur les sentiers et peint à l'aquarelle",
                     "plates": "Une planche par espèce, peinte d'après tes photos, avec son degré de certitude",
                     "song": "Le chant enregistré pendant la balade, et son sonogramme à l'encre",
                     "mot": "Le mot du carnet, et un défi pour la prochaine balade",
                     "journal": "Le journal de l'agent : chaque étape, chaque outil"}.items():
        caps[key] = card(f"cap_{key}", f"""<div style="position:absolute;left:0;right:0;bottom:0;display:flex;justify-content:center">
            <div style="background:rgba(51,39,29,.86);color:#f6efdf;font-size:46px;padding:10px 34px 14px;border-radius:40px;
            box-shadow:0 4px 14px rgba(0,0,0,.25)">{H.escape(txt)}</div></div>""", transparent=True, w=W, h=110)
    modeles = [("BirdNET 2.4", "écoute les chants", "Cornell Lab · Chemnitz"),
               ("BioCLIP 2", "reconnaît les espèces des photos", "Imageomics"),
               ("Ministral 3", "enquête sur ses doutes et écrit", "Mistral AI, via Ollama"),
               ("FLUX.2 [klein] 4B", "peint les aquarelles", "Black Forest Labs"),
               ("Pocket TTS", "lit le carnet à voix haute", "Kyutai"),
               ("Whisper", "réécoute chaque phrase lue", "OpenAI, via faster-whisper")]
    mods = "".join(f"<div class='m'><b>{n}</b><span>{r}</span><i>{o}</i></div>" for n, r, o in modeles)
    cred = []
    if auteurs_ph:
        cred.append("Photos de la balade : " + ", ".join(auteurs_ph) + " (iNaturalist, CC BY)")
    if auteurs_so:
        cred.append("Chants : " + ", ".join(auteurs_so) + " (iNaturalist, CC BY / CC0)")
    cred.append("Carte : © OpenStreetMap (OpenFreeMap) · Fiches : Wikipédia · Portraits d'oiseaux : iNaturalist (CC)")
    c_end = card("fin", f"""
      <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center">
        <div style="font-size:120px;font-weight:700;line-height:1">Carnet de terrain</div>
        <div style="font-size:54px;margin:14px 0 44px">Six modèles d'IA, tous sur ton ordinateur. Tes photos ne le quittent jamais.</div>
        <div style="display:flex;flex-wrap:wrap;justify-content:center;gap:28px 40px;max-width:1520px">{mods}</div>
        <div class="k" style="font-size:24px;margin-top:50px;max-width:1500px;line-height:1.5">{'<br>'.join(H.escape(c) for c in cred)}</div>
      </div>""", """.m{width:470px;background:#fffaf0;padding:20px 20px;box-shadow:0 3px 10px rgba(60,40,20,.18);display:flex;flex-direction:column;gap:4px}
      .m b{font-size:52px} .m span{font-size:34px} .m i{font-family:"Fell",serif;font-size:24px;color:#7a5c42}""")
    (work / "jobs.json").write_text(json.dumps(jobs))
    run(["node", str(ROOT / "tools/video/html2png.js"), str(work / "jobs.json")])
    cap = {k: np.asarray(Image.open(v).convert("RGBA")) for k, v in caps.items()}

    # 3. the notebook clip: a camera path over the real page, with captions, voice-over and the songs
    sc = rep["scale"]
    clampy = lambda y: int(min(max(0, y), PH - V))
    kf = []  # (time, y, caption)
    tl = 0.0
    events = []  # songs: (local time, clip index, duration, song box)
    says = []  # voice-over inside the notebook clip: (local time, key)
    key_start = {}

    def hold(y, d, capkey):
        nonlocal tl
        kf.append((tl, clampy(y), capkey)); tl += d; kf.append((tl, clampy(y), capkey))

    def move(y, capkey, speed=1500):
        nonlocal tl
        y0 = kf[-1][1] if kf else 0
        if capkey not in key_start:
            key_start[capkey] = tl
            if capkey + "_v" in voice or capkey in voice:
                says.append((tl + 0.3, capkey))
        tl += min(3.0, max(1.2, abs(clampy(y) - y0) / speed))
        kf.append((tl, clampy(y), capkey))

    def settle(y, capkey, vkey=None):
        """stay long enough for the voice-over of this part to end"""
        left = key_start[capkey] + 0.3 + need(vkey or capkey) + 0.5 - tl
        if left > 0:
            hold(y, left, capkey)

    key_start["cover"] = 0.0
    if "cover" in voice:
        says.append((0.4, "cover"))
    hold(0, 4.5, "cover"); settle(0, "cover")
    carte = rep["carte"]
    y = carte["y"] * sc - 30
    move(y, "map"); hold(y, 2.5, "map")
    extra = carte["height"] * sc + 60 - V
    if extra > 0:
        move(y + extra, "map", speed=220); y += extra; hold(y, 1.0, "map")
    settle(y, "map")
    vus = rep["vus"]
    y = vus["y"] * sc - 20
    move(y, "plates"); hold(y, 2.5, "plates")
    move(y + 1450, "plates", speed=260); y += 1450; hold(y, 1.0, "plates"); settle(y, "plates")
    songs = rep["songs"]
    wanted = [n.strip() for n in a.chants.split(",") if n.strip()]
    if wanted:
        chosen = [i for i, s in enumerate(songs) if s["n"] in wanted]
    else:
        chosen = ([i for i, s in enumerate(songs) if not s["son"]][:1] + [i for i, s in enumerate(songs) if s["son"]])[:2]
    for i in chosen:
        s = songs[i]
        y = s["y"] * sc - 0.66 * V
        move(y, "song")
        dur = float(subprocess.run([ffmpeg_exe(), "-i", str(clips[i])], capture_output=True, text=True).stderr
                    .split("Duration: ")[1].split(",")[0].split(":")[-1])
        hold(y, 0.4, "song"); settle(y, "song")
        events.append((tl, i, dur, s))
        hold(y, dur + 0.6, "song")
    mot = rep["mot"]
    if mot:
        y = mot["y"] * sc - 0.35 * V
        move(y, "mot"); hold(y, 3.5, "mot"); settle(y, "mot")
    j = rep["journal"]
    if a.partie != "exemple":  # l'exemple s'arrête sur le carnet : le journal parle de la machine
        y = j["y"] * sc - 40
        move(y, "journal"); hold(y, 3.0, "journal")
        if j["height"] * sc + 80 > V:
            move(y + j["height"] * sc + 80 - V, "journal", speed=240); y += j["height"] * sc + 80 - V; hold(y, 2.0, "journal")
        settle(y, "journal", "journal2")
    else:
        hold(kf[-1][1], 1.5, kf[-1][2])
    says = [(t, "journal2" if k == "journal" else k) for t, k in says]
    D = tl

    segs, run_start, prev = [], 0.0, None  # (t0, t1, y0, y1, caption, start of that caption)
    for (t0, y0, c0), (t1, y1, c1) in zip(kf, kf[1:]):
        if t1 > t0:
            if c1 != prev:
                run_start, prev = t0, c1
            segs.append((t0, t1, y0, y1, c1, run_start))

    def carnet_frame(t):
        t0, t1, y0, y1, ck, cs = next((g for g in segs if g[0] <= t <= g[1]), segs[-1])
        y = int(round(y0 + (y1 - y0) * smooth((t - t0) / (t1 - t0))))
        fr = pg[y:y + V]
        for (e0, i, dur, s) in events:
            if e0 <= t <= e0 + dur:
                fr = fr.copy()
                x = int((s["x"] + s["w"] * (t - e0) / dur) * sc)
                top = int(s["y"] * sc) - y
                fr[max(0, top):max(0, top + int(s["h"] * sc)), x:x + 3] = (163, 51, 61)
        return overlay(fr, cap[ck], 0, V - 130, alpha=smooth((t - cs) / 0.35))

    jimgs = [load(p) for p in c_jour]
    jd = max(1.05 * len(steps) + 2.8, need("journal") + 1.2)
    per = (jd - 2.8) / max(1, len(steps))
    timeline = [still(load(c_title), max(4.0, need("titre") + 1.0)), still(load(c_in), max(6.5, need("entree") + 1.2)),
                Clip(jd, lambda t: jimgs[min(len(steps), int(t / per))]), Clip(D, carnet_frame),
                still(load(c_end), max(6.0, need("fin") + 1.5))]
    keys = ["titre", "entree", "journal", None, "fin"]
    keep = {"presentation": [0, 4], "exemple": [3]}.get(a.partie, [0, 1, 2, 3, 4])
    timeline, keys = [timeline[i] for i in keep], [keys[i] for i in keep]
    starts, t = [], 0.0
    for c in timeline:
        starts.append(t); t += c.dur - XF
    total_v = t + XF
    sounds = []  # (global time, file)
    for i, k in enumerate(keys):
        if k in voice:
            sounds.append((starts[i] + (0.5 if i else 0.3), voice[k][0]))
    if None in keys:
        carnet_start = starts[keys.index(None)]
        for t0, k in says:
            if k in voice:
                sounds.append((carnet_start + t0, voice[k][0]))
        for (t0, i, dur, s) in events:
            sounds.append((carnet_start + t0, clips[i]))

    # 4. encode
    vid, master = work / "video.mp4", work / "master.mp4"
    enc = subprocess.Popen([ffmpeg_exe(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{V}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "14",
                            "-pix_fmt", "yuv420p", str(master)], stdin=subprocess.PIPE)
    n = int(total_v * FPS)
    for k in range(n):
        t = k / FPS
        act = [(i, c) for i, c in enumerate(timeline) if starts[i] <= t < starts[i] + c.dur]
        if len(act) == 1:
            i, c = act[0]
            fr = c.frame(t - starts[i])
        else:
            (i, c), (i2, c2) = act[0], act[-1]
            al = smooth((t - starts[i2]) / XF)
            fr = (c.frame(t - starts[i]).astype(np.float32) * (1 - al) + c2.frame(t - starts[i2]).astype(np.float32) * al).astype(np.uint8)
        enc.stdin.write(np.ascontiguousarray(fr).tobytes())
    enc.stdin.close(); enc.wait()
    # le grain du papier des aquarelles se compresse mal : deux passes à débit fixe, pour rester sous MAX_MO avec le son
    # tout en donnant plus de bits aux défilements qu'aux plans fixes
    kbps = int(MAX_MO * 8e3 / total_v) - 180
    x264 = ["-c:v", "libx264", "-preset", "medium", "-b:v", f"{kbps}k", "-pix_fmt", "yuv420p", "-passlogfile", str(work / "x264")]
    run([ffmpeg_exe(), "-y", "-v", "error", "-i", str(master), *x264, "-pass", "1", "-an", "-f", "null", os.devnull])
    run([ffmpeg_exe(), "-y", "-v", "error", "-i", str(master), *x264, "-pass", "2", str(vid)])

    # 5. sound: the voice-over and the songs, each at its moment
    cmd = [ffmpeg_exe(), "-y", "-v", "error", "-i", str(vid)]
    flt = []
    for k, (t0, f) in enumerate(sounds):
        cmd += ["-i", str(f)]
        ms = int(t0 * 1000)
        flt.append(f"[{k + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{k}]")
    if sounds:
        mix = "".join(f"[a{k}]" for k in range(len(sounds)))
        flt.append(f"{mix}amix=inputs={len(sounds)}:normalize=0,apad,atrim=0:{total_v:.2f}[a]")
        cmd += ["-filter_complex", ";".join(flt), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k"]
    else:
        cmd += ["-c", "copy"]
    run(cmd + ["-movflags", "+faststart", "-shortest", str(out)])
    print(f"vidéo : {out} ({total_v:.0f} s, {out.stat().st_size / 1e6:.1f} Mo)")


if __name__ == "__main__":
    main()
