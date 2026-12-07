"""La vidéo de l'appli locale, à partir du tournage de tools/video/appli.js.

    python tools/video/video_appli.py --film sortie/_film --balade demo/balade-camargue \
        --machine "un PC avec une RTX 5080" --voix --sortie exemple/video/carnet-de-terrain-appli.mp4

Les images sont celles de l'écran pendant la vraie balade ; on y dessine la souris (Playwright ne la montre pas),
on accélère l'attente (et on le dit à l'écran), et la voix off arrive à chaque moment clé.
"""
from __future__ import annotations

import argparse
import bisect
import html as H
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from video import FPS, MAX_MO, ROOT, V, W, ffmpeg_exe, overlay, page, run, smooth  # noqa: E402
from carnet.voix import lettres  # noqa: E402

FENETRE = 1600  # largeur de la fenêtre filmée par appli.js, en pixels CSS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--balade", required=True, help="la balade d'origine, pour ses crédits (CREDITS.md)")
    ap.add_argument("--machine", default="ce PC")
    ap.add_argument("--dossier", default="Camargue", help="le nom du dossier glissé (appli.js : le dernier dossier de son chemin)")
    ap.add_argument("--voix", action="store_true")
    ap.add_argument("--voix-dossier", default=None, help="garde les prises de voix ici ; une prise déjà là n'est pas refaite (effacer la mal dite)")
    ap.add_argument("--sortie", required=True)
    a = ap.parse_args()
    film_dir = pathlib.Path(a.film)
    film = json.loads((film_dir / "film.json").read_text(encoding="utf-8"))
    work = pathlib.Path(tempfile.mkdtemp(prefix="carnet-appli-"))
    out = pathlib.Path(a.sortie); out.parent.mkdir(parents=True, exist_ok=True)

    imgs = film["images"]
    OW, OV = Image.open(film_dir / "images" / imgs[0]["f"]).size  # la vidéo garde la taille du tournage
    K, ECHELLE = OW / W, OW / FENETRE  # les cartes sont dessinées pour du 1920 x 1080
    ts = [i["t"] for i in imgs]
    souris = film["souris"]
    st = [s["t"] for s in souris]
    m = {}
    for x in film["moments"]:
        m.setdefault(x["nom"], []).append(x["t"])
    qs = film["questions"]
    q1 = qs[0] if qs else None
    duree_agent = m["carnet"][0] - m["atelier"][0]
    balade = pathlib.Path(a.balade)
    photos = len(list((balade / "photos").glob("*.jpg")))
    sons = len(list((balade / "sons").glob("*.mp3")))

    # 1. la voix off, un morceau par moment
    mins = round(duree_agent / 60)
    NARR = {
        "intro": "Voici l'appli de Carnet de terrain. Elle s'ouvre dans ton navigateur, mais tout tourne sur ton ordinateur. "
                 "Tu écris le lieu de ta balade.",
        "depot": f"Puis tu glisses le dossier : {photos} photos et {sons} enregistrements, tels qu'ils sortent du téléphone.",
        "travail": "L'agent se met au travail, et tu le vois faire, étape par étape. Bird Net écoute les chants, "
                   "et Bio Clip 2 regarde chaque photo.",
        "enquete": "Puis Ministral mène l'enquête sur ses doutes. Chaque vérification qu'il choisit s'inscrit sur la photo, "
                   "et le tableau de bord les compte.",
        "question": "Quand il hésite, il te demande. " + (
            "Ici, Bio Clip 2 n'est pas sûr de cette photo." if not q1 or q1["genre"] == "photo" else
            f"Ici, Bird Net hésite sur ce chant : {q1['fr'] or q1['sci']}, à {lettres(q1['pourcent'])} pour cent seulement. Écoute."),
        "retient": "Tu réponds d'un clic, et il retient ta réponse pour tes prochaines balades.",
        "peinture": "Ensuite, l'agent peint chaque planche à l'aquarelle, d'après tes photos. Puis Ministral rédige le carnet.",
        "carnet": f"Et voilà ton carnet, {mins} minute{'s' * (mins > 1)} plus tard : le récit de la journée, la carte de la balade, "
                  "une planche par espèce. Tu peux l'imprimer, ou te le faire lire à voix haute.",
        "fin": "Carnet de terrain. Tes photos ne quittent jamais ton ordinateur.",
    }
    if not q1:
        NARR.pop("question"); NARR.pop("retient")
    chant = None  # une question sur un chant : on l'entend dans la vidéo, là où l'agent a un doute
    if q1 and q1["genre"] == "son":
        chant = work / "chant.wav"
        run([ffmpeg_exe(), "-y", "-v", "error", "-ss", str(q1["debut"]), "-t", "4.5", "-i", str(balade / "sons" / q1["fichier"].split("/")[-1]),
             "-af", "afade=t=in:d=0.2,afade=t=out:st=3.8:d=0.7", str(chant)])
    voice = {}
    if a.voix:
        vd = pathlib.Path(a.voix_dossier).resolve() if a.voix_dossier else work / "voix"
        # on garde les prises déjà réécoutées, si elles disent toujours le même texte
        manque = {k: v for k, v in NARR.items()
                  if not (vd / f"{k}.wav").exists() or not (vd / f"{k}.txt").exists() or (vd / f"{k}.txt").read_text(encoding="utf-8") != v}
        if manque:
            (work / "narr.json").write_text(json.dumps(manque, ensure_ascii=False), encoding="utf-8")
            subprocess.run([sys.executable, "-m", "carnet.voix", str(work / "narr.json"), str(vd)], check=True, cwd=ROOT)
            for k, v in manque.items():
                (vd / f"{k}.txt").write_text(v, encoding="utf-8")
        for k in NARR:
            f = vd / f"{k}.wav"
            with wave.open(str(f)) as w:
                voice[k] = (f, w.getnframes() / w.getframerate())
    need = lambda k: voice[k][1] + 0.8 if k in voice else 3.0

    # 2. le montage : (début, fin dans le tournage, vitesse) ; une vitesse 0 fige l'image pendant `fin` secondes
    segs = []  # (r0, r1, vitesse, légende, voix)

    def morceau(r0, r1, voix_k=None, legende=None, mini=0.0, maxi_vitesse=12.0):
        """r0 -> r1 joué assez lentement pour la voix (ou au moins `mini` s), jamais plus vite que maxi_vitesse"""
        d = max(need(voix_k) if voix_k else 0, mini)
        v = min(maxi_vitesse, max(1.0, (r1 - r0) / d)) if d else 1.0
        segs.append((r0, r1, v, legende, voix_k))
        reste = d - (r1 - r0) / v
        if reste > 0.05:  # le tournage est plus court que la voix : on fige la dernière image
            segs.append((r1, reste, 0, legende, None))

    t0 = m["accueil"][0]
    morceau(t0, m["glisse"][0], "intro")
    morceau(m["glisse"][0], m["atelier"][0] + 1.5, "depot")
    if q1:
        tq = m["question"][0]
        if "enquete" in m and m["enquete"][0] < tq:  # l'écoute et les photos, puis l'enquête, moins accélérée
            morceau(m["atelier"][0] + 1.5, m["enquete"][0], "travail", "travail")
            morceau(m["enquete"][0], tq + 0.6, "enquete", "enquete", maxi_vitesse=4)
        else:
            morceau(m["atelier"][0] + 1.5, tq + 0.6, "travail", "travail")
        # la question : on la lit le temps de la voix (et du chant), puis on répond en vrai
        segs.append((tq + 0.6, need("question") + (4.8 if chant else 0), 0, "question", "question"))
        morceau(m["reponse"][0] - 1.6, m["reponse"][0] + 1.0, "retient", "question")
        r_fin = m["reponse"][-1] + 1.0
        if len(qs) > 1:
            morceau(m["reponse"][0] + 1.0, r_fin, None, "questions", mini=(r_fin - m["reponse"][0]) / 6)
        debut_peinture = r_fin
    else:
        debut_peinture = m["atelier"][0] + 1.5
    morceau(debut_peinture, m["carnet"][0], "peinture", "peinture", maxi_vitesse=14)
    fin_carnet = min(m["fin"][0], m["carnet"][0] + (need("carnet") + 3) * 1.6)  # on feuillette le temps de la voix, pas plus
    morceau(m["carnet"][0], fin_carnet, "carnet", "carnet", maxi_vitesse=1.6)

    # 3. ce qu'on dessine par-dessus : souris, dossier glissé, légendes, « en accéléré », carte de fin
    jobs = []

    def card(name, body, extra="", transparent=False, w=W, h=V):
        f = work / f"{name}.html"
        f.write_text(page(body, extra, transparent), encoding="utf-8")
        jobs.append({"html": str(f), "png": str(work / f"{name}.png"), "w": w, "h": h, "transparent": transparent})
        return work / f"{name}.png"

    p_souris = card("souris", """<svg width="40" height="56" viewBox="0 0 20 28"><path d="M1.5 1.5v21.5l5.2-5.1 3.6 8.4 3.4-1.5-3.6-8.2h7.4z"
        fill="#fff" stroke="#1d1712" stroke-width="1.6" stroke-linejoin="round"/></svg>""", transparent=True, w=40, h=56)
    p_dossier = card("dossier", f"""<div style="width:230px;padding:14px 16px;background:rgba(251,246,234,.92);border-radius:6px;
        box-shadow:0 12px 30px rgba(40,30,20,.35);display:flex;gap:14px;align-items:center">
        <div style="position:relative;width:70px;height:52px;background:#d9b15f;border-radius:3px 6px 6px 6px;margin-top:8px">
          <div style="position:absolute;top:-9px;left:0;width:30px;height:12px;background:#c99b45;border-radius:4px 4px 0 0"></div></div>
        <div><div style="font-size:34px;font-weight:700;line-height:1">{H.escape(a.dossier)}</div>
        <div class="k" style="font-size:18px">{photos} photos, {sons} sons</div></div></div>""", transparent=True, w=270, h=110)
    legendes = {"travail": "L'agent travaille sous tes yeux : son journal, à gauche, garde chaque étape",
                "enquete": "Chaque vérification choisie par le modèle s'inscrit sur la photo examinée",
                "question": "Il doute ? Il te demande, et retient ta réponse",
                "questions": "Ses autres questions",
                "peinture": "Les planches se peignent, d'après tes photos",
                "carnet": "Le carnet est prêt, dans l'appli"}
    caps = {k: card(f"cap_{k}", f"""<div style="position:absolute;left:0;right:0;bottom:0;display:flex;justify-content:center">
        <div style="background:rgba(51,39,29,.86);color:#f6efdf;font-size:42px;padding:8px 30px 12px;border-radius:40px;
        box-shadow:0 4px 14px rgba(0,0,0,.25)">{H.escape(t)}</div></div>""", transparent=True, w=W, h=100) for k, t in legendes.items()}
    vitesses = sorted({round(v) for _, _, v, _, _ in segs if v >= 2.5})
    badges = {v: card(f"x{v}", f"""<div style="display:inline-block;background:rgba(71,71,138,.9);color:#fbf6ea;font-size:34px;
        padding:4px 20px 8px;border-radius:30px">en accéléré ×{v}</div>""", transparent=True, w=300, h=64) for v in vitesses}
    credits = (balade / "CREDITS.md").read_text(encoding="utf-8") if (balade / "CREDITS.md").exists() else ""
    auteurs_ph = sorted({r.split("|")[2].strip() for r in credits.splitlines() if r.startswith("| photos/")})
    auteurs_so = sorted({r.split("|")[2].strip() for r in credits.splitlines() if r.startswith("| sons/")})
    cred = []
    if auteurs_ph:
        cred.append("Photos de la balade : " + ", ".join(auteurs_ph) + " (iNaturalist, CC BY)")
    if auteurs_so:
        cred.append("Chants : " + ", ".join(auteurs_so) + " (iNaturalist, CC BY / CC0)")
    cred.append("Carte : © OpenStreetMap (OpenFreeMap) · Fiches : Wikipédia · Portraits d'oiseaux : iNaturalist (CC)")
    p_fin = card("fin", f"""
      <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center">
        <div style="font-size:130px;font-weight:700;line-height:1">Carnet de terrain</div>
        <div style="font-size:56px;margin:16px 0 10px">L'appli locale : tu glisses ta balade, tu réponds à ses doutes, ton carnet arrive.</div>
        <div class="k" style="font-size:34px;margin-bottom:46px">Ici sur {H.escape(a.machine)}, sans rien envoyer en ligne : {round(duree_agent / 60)} min de travail de l'agent.</div>
        <div class="k" style="font-size:24px;max-width:1500px;line-height:1.5">{'<br>'.join(H.escape(c) for c in cred)}</div>
      </div>""")
    (work / "jobs.json").write_text(json.dumps(jobs))
    run(["node", str(ROOT / "tools/video/html2png.js"), str(work / "jobs.json")])
    def rgba(p):
        im = Image.open(p).convert("RGBA")
        return np.asarray(im.resize((max(1, round(im.width * K)), max(1, round(im.height * K))), Image.LANCZOS))
    i_souris, i_dossier = rgba(p_souris), rgba(p_dossier)
    i_fin = np.asarray(Image.open(p_fin).convert("RGB").resize((OW, OV), Image.LANCZOS))
    i_caps = {k: rgba(v) for k, v in caps.items()}
    i_badges = {k: rgba(v) for k, v in badges.items()}

    # temps de la vidéo -> temps du tournage
    plan, t = [], 0.0  # (début dans la vidéo, durée, r0, vitesse, légende, voix)
    for r0, r1, v, leg, vk in segs:
        d = r1 if v == 0 else (r1 - r0) / v
        plan.append((t, d, r0, v, leg, vk)); t += d
    D_app = t
    D_fin = max(5.5, need("fin") + 1.2)
    total = D_app + D_fin

    def image(r):
        return Image.open(film_dir / "images" / imgs[max(0, bisect.bisect_right(ts, r) - 1)]["f"]).convert("RGB")

    def ou_souris(r):
        k = bisect.bisect_right(st, r) - 1
        if k < 0:
            return None
        s0 = souris[k]
        if k + 1 < len(souris) and souris[k + 1]["t"] - s0["t"] < 0.5:
            s1 = souris[k + 1]
            u = (r - s0["t"]) / max(1e-6, s1["t"] - s0["t"])
            return s0["x"] + (s1["x"] - s0["x"]) * u, s0["y"] + (s1["y"] - s0["y"]) * u, s0.get("dossier", False)
        return s0["x"], s0["y"], s0.get("dossier", False)

    clics = [s["t"] for s in souris if s.get("clic")]

    def frame(tv):
        if tv >= D_app:  # la carte de fin, en fondu depuis la dernière image de l'appli
            al = smooth((tv - D_app) / 0.5)
            last = np.asarray(image(plan[-1][2] + (plan[-1][1] * plan[-1][3] if plan[-1][3] else 0)))
            return (last * (1 - al) + i_fin * al).astype(np.uint8)
        t0, d, r0, v, leg, _ = next((p for p in plan if p[0] <= tv < p[0] + p[1]), plan[-1])
        r = r0 if v == 0 else r0 + (tv - t0) * v
        fr = np.asarray(image(r))
        pos = ou_souris(r)
        if pos and pos[1] < 900:
            x, y = int(pos[0] * ECHELLE), int(pos[1] * ECHELLE)
            if pos[2]:
                fr = overlay(fr, i_dossier, min(OW - i_dossier.shape[1], max(0, x - 30)), min(OV - i_dossier.shape[0], max(0, y + 10)))
            ring = [c for c in clics if 0 <= r - c < 0.35]
            if ring:
                from PIL import ImageDraw
                im = Image.fromarray(fr); dr = ImageDraw.Draw(im)
                rr = 10 + 60 * (r - ring[0])
                dr.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(71, 71, 138), width=4)
                fr = np.asarray(im)
            if 0 <= x < OW - i_souris.shape[1] and 0 <= y < OV - i_souris.shape[0]:
                fr = overlay(fr, i_souris, x - 3, y - 2)
        if leg:  # la légende apparaît en fondu au début de sa partie
            debut = min(p[0] for p in plan if p[4] == leg)
            fr = overlay(fr, i_caps[leg], 0, OV - i_caps[leg].shape[0] - int(18 * K), alpha=smooth((tv - debut) / 0.4))
        if v >= 2.5:
            b = i_badges[round(v)]
            fr = overlay(fr, b, OW - b.shape[1] - int(24 * K), int(18 * K))
        return fr

    # 4. l'image, en deux passes à débit fixe pour rester sous MAX_MO
    master, vid = work / "master.mp4", work / "video.mp4"
    enc = subprocess.Popen([ffmpeg_exe(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OV}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "14",
                            "-pix_fmt", "yuv420p", str(master)], stdin=subprocess.PIPE)
    for k in range(int(total * FPS)):
        enc.stdin.write(np.ascontiguousarray(frame(k / FPS)).tobytes())
    enc.stdin.close(); enc.wait()
    kbps = int(MAX_MO * 8e3 / total) - 180
    x264 = ["-c:v", "libx264", "-preset", "medium", "-b:v", f"{kbps}k", "-pix_fmt", "yuv420p", "-passlogfile", str(work / "x264")]
    run([ffmpeg_exe(), "-y", "-v", "error", "-i", str(master), *x264, "-pass", "1", "-an", "-f", "null", os.devnull])
    run([ffmpeg_exe(), "-y", "-v", "error", "-i", str(master), *x264, "-pass", "2", str(vid)])

    # 5. le son : chaque morceau de voix au début de sa partie
    sounds = [(p[0] + 0.3, voice[p[5]][0]) for p in plan if p[5] in voice and p[5] not in {q[5] for q in plan[:plan.index(p)]}]
    if chant:  # le chant juste après « Écoute »
        tq0 = next(p[0] for p in plan if p[5] == "question")
        sounds.append((tq0 + 0.3 + voice.get("question", (None, 3.0))[1] + 0.3, chant))
    if "fin" in voice:
        sounds.append((D_app + 0.6, voice["fin"][0]))
    cmd = [ffmpeg_exe(), "-y", "-v", "error", "-i", str(vid)]
    flt = []
    for k, (t0, f) in enumerate(sounds):
        cmd += ["-i", str(f)]
        ms = int(t0 * 1000)
        flt.append(f"[{k + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{k}]")
    if sounds:
        mix = "".join(f"[a{k}]" for k in range(len(sounds)))
        flt.append(f"{mix}amix=inputs={len(sounds)}:normalize=0,apad,atrim=0:{total:.2f}[a]")
        cmd += ["-filter_complex", ";".join(flt), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k"]
    else:
        cmd += ["-c", "copy"]
    run(cmd + ["-movflags", "+faststart", "-shortest", str(out)])
    print(f"vidéo : {out} ({total:.0f} s, {out.stat().st_size / 1e6:.1f} Mo)")
    for p in plan:
        print(f"  {p[0]:5.1f} s  +{p[1]:4.1f} s  x{p[3]:.1f}  {p[4] or ''}  {p[5] or ''}")


if __name__ == "__main__":
    main()
