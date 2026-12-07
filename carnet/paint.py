"""Turn a field photo into a watercolor plate.

With an NVIDIA graphics card, `Painter` has a local diffusion model, FLUX.2 [klein] 4B,
repaint the photo as a watercolor while keeping its drawing: same framing, same subject.
Without one, `watercolor()` does it with classic image processing only: flat washes
(mean-shift), pigment pooling at the edges of each wash, paper granulation, a light
ink line, and an organic vignette that fades into the paper around the subject,
like a naturalist's sketchbook.
"""
from __future__ import annotations

import json
import os
import pathlib
import time
import urllib.request

import cv2
import numpy as np
from PIL import Image, ImageOps


def fbm(h: int, w: int, rng: np.random.Generator, octaves=(4, 8, 16, 32, 64), falloff=0.55) -> np.ndarray:
    """Fractal value noise in [0, 1]."""
    acc = np.zeros((h, w), np.float32)
    amp, total = 1.0, 0.0
    for o in octaves:
        g = rng.random((max(2, h * o // max(h, w)), max(2, w * o // max(h, w)))).astype(np.float32)
        acc += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        total += amp
        amp *= falloff
    acc /= total
    return (acc - acc.min()) / (np.ptp(acc) + 1e-6)


def saliency(img: np.ndarray) -> np.ndarray:
    """Where the subject probably is: colour contrast against the surroundings + centre prior."""
    h, w = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    local = cv2.GaussianBlur(lab, (0, 0), 3)
    bg = cv2.GaussianBlur(lab, (0, 0), max(h, w) / 6)
    d = np.linalg.norm(local - bg, axis=2)
    # chroma: flowers and insects are usually more saturated or less green than the background
    a, b = lab[..., 1] - 128, lab[..., 2] - 128
    notgreen = np.clip((a + 8) / 30, 0, 1)
    d = d * (0.6 + 0.8 * notgreen)
    d = cv2.GaussianBlur(d, (0, 0), max(h, w) / 40)
    d /= d.max() + 1e-6
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    centre = np.exp(-(((xx - w / 2) / (0.42 * w)) ** 2 + ((yy - h / 2) / (0.42 * h)) ** 2))
    s = 0.55 * d + 0.45 * centre
    return s / s.max()


def vignette_mask(img: np.ndarray, rng: np.random.Generator, sal: np.ndarray | None = None) -> np.ndarray:
    h, w = img.shape[:2]
    s = saliency(img) if sal is None else sal
    n = fbm(h, w, rng, octaves=(3, 6, 12, 24, 48))
    m = 0.75 * s + 0.30 * (n - 0.5)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    border = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / (0.10 * min(h, w))
    m = m * np.clip(border, 0, 1)  # never touch the photo frame
    thr = np.quantile(m, 0.52)
    core = (m > thr).astype(np.uint8)
    # one single blob, no islands, no holes
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
    core = cv2.morphologyEx(core, cv2.MORPH_CLOSE, k)
    nlab, lab, stats, _ = cv2.connectedComponentsWithStats(core)
    if nlab > 1:
        core = (lab == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    cnts, _ = cv2.findContours(core, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    core = np.zeros_like(core); cv2.drawContours(core, cnts, -1, 1, -1)
    # soft, ragged fade: distance from the blob edge, modulated by noise
    dist = cv2.distanceTransform(core, cv2.DIST_L2, 5) / (0.08 * min(h, w))
    soft = np.clip(dist * (0.7 + 0.6 * fbm(h, w, rng, octaves=(8, 16, 32))), 0, 1)
    soft = cv2.GaussianBlur(soft.astype(np.float32), (0, 0), 1.5)
    return soft.astype(np.float32)


def xdog(gray: np.ndarray, sigma=0.9, k=1.6, p=22.0, eps=-0.04, phi=10.0) -> np.ndarray:
    g = gray.astype(np.float32) / 255.0
    g1 = cv2.GaussianBlur(g, (0, 0), sigma)
    g2 = cv2.GaussianBlur(g, (0, 0), sigma * k)
    d = (1 + p) * g1 - p * g2
    e = np.where(d >= eps, 1.0, 1.0 + np.tanh(phi * (d - eps)))
    return np.clip(e, 0, 1)


def watercolor(path: str, out_path: str, seed: int = 0, max_side: int = 880) -> str:
    rng = np.random.default_rng(seed)
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    h, w = img.shape[:2]
    sc = max_side / max(h, w)
    img = cv2.resize(img, (int(w * sc), int(h * sc)), interpolation=cv2.INTER_AREA)
    h, w = img.shape[:2]

    # 1. washes: flatten colours into soft regions
    wash = cv2.pyrMeanShiftFiltering(img, sp=10, sr=26, maxLevel=1)
    wash = cv2.edgePreservingFilter(wash, flags=cv2.RECURS_FILTER, sigma_s=40, sigma_r=0.35)

    # 2. transparent pigment: lift values, keep hue, a little more chroma
    hsv = cv2.cvtColor(wash, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.12, 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * 0.80 + 52, 0, 255)
    wash = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32) / 255.0

    # 2b. loose background: the subject stays detailed, the rest is a light wet wash
    sal = saliency(img)
    focus = np.clip((sal - np.quantile(sal, 0.45)) / 0.25, 0, 1)
    focus = cv2.GaussianBlur(focus, (0, 0), 6)[..., None]
    loose = cv2.GaussianBlur(wash, (0, 0), 5) * 0.72 + 0.28
    wash = wash * focus + loose * (1 - focus)

    # 3. wobble, so that nothing is pixel-perfect
    dx = (fbm(h, w, rng, octaves=(6, 12, 24)) - 0.5) * 6
    dy = (fbm(h, w, rng, octaves=(6, 12, 24)) - 0.5) * 6
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wash = cv2.remap(wash, xx + dx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    # 4. pigment pooling at the edges of each wash
    gray = cv2.cvtColor((wash * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    gx, gy = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    edge = np.sqrt(gx ** 2 + gy ** 2)
    edge = cv2.GaussianBlur(edge, (0, 0), 1.4)
    edge = np.clip(edge / (np.quantile(edge, 0.98) + 1e-6), 0, 1)
    wash = wash * (1 - 0.22 * edge[..., None])

    # 5. granulation and uneven wetness
    gran = fbm(h, w, rng, octaves=(64, 128, 256), falloff=0.7)
    wet = fbm(h, w, rng, octaves=(3, 6, 12))
    wash = wash * (1 - 0.10 * gran[..., None]) * (1 - 0.10 * (wet[..., None] - 0.5))
    # a little colour bleeding
    bleed = cv2.GaussianBlur(wash, (0, 0), 3)
    wmix = (fbm(h, w, rng, octaves=(4, 8)) > 0.55).astype(np.float32)
    wmix = cv2.GaussianBlur(wmix, (0, 0), 8)[..., None]
    wash = wash * (1 - 0.6 * wmix) + bleed * 0.6 * wmix

    # 6. fine sepia ink line, broken in places
    line = xdog(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    line = 1 - (1 - line) * (fbm(h, w, rng, octaves=(8, 16)) > 0.35)
    ink = np.array([38, 52, 74], np.float32) / 255.0  # BGR sepia
    a_ink = (1 - line)[..., None] * 0.55 * (0.35 + 0.65 * focus)
    paint = wash * (1 - a_ink) + ink * a_ink

    # 7. organic vignette fading into the paper
    mask = vignette_mask(img, rng, sal)
    rim = np.clip(cv2.GaussianBlur(mask, (0, 0), 1.2) - cv2.GaussianBlur(mask, (0, 0), 6), 0, 1)
    paint = paint * (1 - 0.35 * rim[..., None])
    rgba = np.dstack([paint[..., ::-1], mask])
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA").save(out_path, quality=86, method=5)
    return out_path


MODEL = "black-forest-labs/FLUX.2-klein-4B"  # Black Forest Labs, Apache 2.0
# "true colors" or "as vivid as" let the model paint the species from memory (an orange cap on a stilt):
# it is told to copy the photo instead
PROMPT = ("Repaint this photo as a watercolor plate from a naturalist's field sketchbook. It is a faithful copy: same "
          "framing, same subject with the same shape, pose and proportions, and exactly the same colors and markings as "
          "in the photo, hue for hue, at full strength on the subject. Do not add, remove or recolor anything. Layered "
          "transparent watercolor washes, a fine sepia pencil outline on the subject, the background simplified into pale "
          "washes on white cotton paper.")
# The prompt never changes, so it is encoded once and shipped: no need to download and load the
# model's 7.5 GB text encoder (Qwen3 4B) at each run.
EMBEDS = pathlib.Path(__file__).parent / "data" / "aquarelle_prompt.safetensors"
AREA = 1024 * 768  # pixels painted; the plate is then reduced to max_side
VRAM = 9.5 * 2**30  # measured peak at AREA, weights included


def prompt_embeds():
    import torch
    from safetensors import safe_open
    from safetensors.torch import save_file
    if EMBEDS.exists():
        with safe_open(str(EMBEDS), "pt") as f:
            if f.metadata().get("prompt") == PROMPT:
                return f.get_tensor("embeds")
    from diffusers import Flux2KleinPipeline  # the prompt changed: encode it again, with the text encoder this time
    pipe = Flux2KleinPipeline.from_pretrained(MODEL, transformer=None, vae=None, torch_dtype=torch.bfloat16)
    pipe.text_encoder.to("cuda")
    with torch.no_grad():
        emb = pipe.encode_prompt(PROMPT, device="cuda")[0].cpu().contiguous()
    del pipe
    torch.cuda.empty_cache()
    save_file({"embeds": emb}, str(EMBEDS), metadata={"prompt": PROMPT})
    return emb


def free_ollama():
    """Ollama keeps its last model in VRAM for 5 minutes: ask it to let go (it reloads it when needed)."""
    host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
    host = host if host.startswith("http") else "http://" + host
    try:
        with urllib.request.urlopen(host + "/api/ps", timeout=5) as r:
            for m in json.load(r).get("models", []):
                body = json.dumps({"model": m["name"], "keep_alive": 0}).encode()
                urllib.request.urlopen(urllib.request.Request(host + "/api/generate", body, {"Content-Type": "application/json"}),
                                       timeout=60).read()
    except OSError:
        pass


def recolor(photo: np.ndarray, painting: np.ndarray) -> np.ndarray:
    """Bring the painting's colours back to the photo's, where there is pigment.

    The model tends to fade or warm up the colours (a blue columbine turns pink, a blue sky beige). Only the
    local mean colour (a and b in Lab) moves; the brushwork and the values stay those of the painting, and
    white paper stays white."""
    h, w = painting.shape[:2]
    lp = cv2.cvtColor(cv2.resize(photo, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2LAB).astype(np.float32)
    lw = cv2.cvtColor(painting, cv2.COLOR_RGB2LAB).astype(np.float32)
    s = 0.006 * max(h, w)
    pigment = np.clip((250 - lw[..., 0]) / 70, 0, 1)
    mean_w = cv2.GaussianBlur(lw[..., 1:] * pigment[..., None], (0, 0), s) / (cv2.GaussianBlur(pigment, (0, 0), s)[..., None] + 1e-3)
    lw[..., 1:] += pigment[..., None] * (cv2.GaussianBlur(lp[..., 1:], (0, 0), s) - mean_w)
    return cv2.cvtColor(np.clip(lw, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


class Painter:
    """Paints the plates of a walk. mode "auto": FLUX.2 [klein] 4B if an NVIDIA card has room for it, else the
    OpenCV filter; "ia": the model or an error; "opencv": the filter only."""

    def __init__(self, mode: str = "auto"):
        self.pipe, self.name, self.why = None, "OpenCV", ""
        if mode == "opencv":
            return
        try:
            self._load()
        except Exception as ex:
            if mode == "ia":
                raise
            self.why = str(ex).splitlines()[0][:160]

    def _load(self):
        import torch
        if not torch.cuda.is_available():
            raise RuntimeError("pas de carte graphique NVIDIA")
        if torch.cuda.mem_get_info()[0] < VRAM:
            free_ollama()
            for _ in range(30):  # Ollama rend la mémoire quelques secondes après avoir répondu
                if torch.cuda.mem_get_info()[0] >= VRAM:
                    break
                time.sleep(0.5)
        free = torch.cuda.mem_get_info()[0]
        if free < VRAM:
            raise RuntimeError(f"carte graphique occupée : {free / 2**30:.1f} Go libres sur {VRAM / 2**30:.1f} nécessaires")
        try:
            from diffusers import Flux2KleinPipeline
            from huggingface_hub import snapshot_download
        except ImportError:
            raise RuntimeError("diffusers n'est pas installé (pip install -r requirements.txt)") from None
        self.emb = prompt_embeds().to("cuda")
        local = snapshot_download(MODEL, allow_patterns=["model_index.json", "scheduler/*", "transformer/*", "vae/*"])
        self.pipe = Flux2KleinPipeline.from_pretrained(local, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16)
        self.pipe.to("cuda")
        self.pipe.set_progress_bar_config(disable=True)
        self.name = "FLUX.2 [klein] 4B, " + torch.cuda.get_device_name(0)

    def paint(self, path: str, out_path: str, seed: int = 0, max_side: int = 880, check=None) -> str:
        """check(image) -> bool says whether the species can still be recognised on the painting: if it cannot,
        the painting is redone once with another seed, then the OpenCV filter takes over."""
        if self.pipe is None:
            return watercolor(path, out_path, seed, max_side)
        import torch
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        w, h = im.size
        s = (AREA / (w * h)) ** 0.5
        W, H = round(w * s / 16) * 16, round(h * s / 16) * 16  # the model works on 16-pixel patches
        ref = im.resize((W, H), Image.LANCZOS)
        for attempt in range(2):
            out = self.pipe(image=ref, prompt_embeds=self.emb, height=H, width=W, num_inference_steps=4,
                            guidance_scale=1.0, generator=torch.Generator("cuda").manual_seed(seed + 1000 * attempt)).images[0]
            # each photo size leaves its own blocks in PyTorch's cache; on Windows the card then spills into
            # system memory instead of failing, and a plate takes minutes instead of seconds
            torch.cuda.empty_cache()
            out = Image.fromarray(recolor(np.asarray(ref), np.asarray(out)))
            if check is None or check(out):
                break
        else:
            return watercolor(path, out_path, seed, max_side)
        sc = max_side / max(W, H)
        out = np.asarray(out.resize((round(W * sc), round(H * sc)), Image.LANCZOS), np.float32) / 255
        # the model already leaves white paper around the subject (the page blends it with mix-blend-mode:
        # multiply); only soften the frame, so that no straight edge shows
        h, w = out.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        edge = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / (0.08 * min(h, w))
        alpha = np.clip(edge * (0.6 + 0.8 * fbm(h, w, np.random.default_rng(seed), octaves=(4, 8, 16, 32))) - 0.1, 0, 1)
        rgba = np.dstack([out, cv2.GaussianBlur(alpha, (0, 0), 1.5)])
        Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").save(out_path, quality=86, method=5)
        return out_path

    def close(self):
        """Give the VRAM back before the writer model (Ollama) needs it."""
        if self.pipe is not None:
            import gc
            import torch
            self.pipe = None
            gc.collect()
            torch.cuda.empty_cache()


if __name__ == "__main__":
    import sys
    for i, p in enumerate(sys.argv[1:-1]):
        import os
        watercolor(p, os.path.join(sys.argv[-1], os.path.basename(p).rsplit(".", 1)[0] + ".webp"), seed=i)
