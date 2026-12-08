"""Le carnet lu à voix haute, en local : Pocket TTS de Kyutai (variante française, voix « Estelle ») sur le processeur,
et Whisper qui réécoute chaque phrase (sur la carte graphique si elle est là, sinon sur le processeur).

Chaque phrase est relue jusqu'à VOIX_ESSAIS fois (4 par défaut) : on garde l'essai dont la transcription colle le mieux
au texte, et on recommence tant qu'un nom d'espèce ou de lieu n'est pas bien entendu.

    python -m carnet.voix textes.json dossier/      # {"nom": "texte", ...} -> dossier/nom.wav (voix off des vidéos)
"""
from __future__ import annotations

import concurrent.futures as cf
import difflib
import json
import multiprocessing
import os
import pathlib
import re
import subprocess
import sys
import time
import unicodedata
import wave

import numpy as np

SR = 24000  # Pocket TTS parle en 24 kHz
ESSAIS = int(os.environ.get("VOIX_ESSAIS", "4"))

# ce que le modèle lit mal tel quel, écrit comme ça se prononce
# (les noms d'espèces et de lieux : graphies retenues sur 6 essais réécoutés par Whisper, en fin et en milieu de phrase)
LEXIQUE = {"BirdNET": "Beurd-Nète", "Bird Net": "Beurd-Nète", "BioCLIP": "Bio Clip", "Ollama": "O lama", "UNESCO": "Unesco",
           "Cochevis": "Cochevi", "cochevis": "cochevi", "huppé": "hupé", "Rousserol": "Roussrol", "rousserol": "roussrol",
           "Branchipe": "Bran-chipe", "branchipe": "bran-chipe", "halime": "alime", "Mont Ussy": "Mont-Ussy",
           "Néouvielle": "Né-ou-vielle", "Pertuis": "Pertui"}
FEMININ = {"heure", "heures", "espèce", "espèces", "seconde", "secondes", "minute", "minutes", "fois"}
UNITES = ("zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize "
          "dix-sept dix-huit dix-neuf").split()
DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante", 8: "quatre-vingt"}


def lettres(n: int, feminin: bool = False) -> str:
    """Un nombre en toutes lettres : la voix lit mal les chiffres (« 18 mai 2023 » sort en bouillie)."""
    if n < 20:
        m = UNITES[n]
    elif n < 100:
        d, u = divmod(n, 10)
        if d in (7, 9):  # soixante-dix, quatre-vingt-dix
            d, u = d - 1, u + 10
        if u == 0:
            m = DIZAINES[d] + "s" * (d == 8)
        else:  # vingt et un, soixante et onze, mais quatre-vingt-un
            m = DIZAINES[d] + (" et " if u in (1, 11) and d != 8 else "-") + UNITES[u]
    elif n < 1000:
        c, r = divmod(n, 100)
        m = ("cent" if c == 1 else UNITES[c] + " cent" + ("s" if r == 0 else "")) + (" " + lettres(r) if r else "")
    elif n < 1_000_000:
        k, r = divmod(n, 1000)
        tete = "" if k == 1 else lettres(k)
        tete = tete[:-1] if tete.endswith(("cents", "vingts")) else tete  # deux cent mille
        m = (tete + " mille").strip() + (" " + lettres(r) if r else "")
    else:
        return str(n)
    return m[:-2] + "une" if feminin and m.endswith("un") else m


def latin(nom: str) -> str:
    """Un nom latin écrit pour être lu à la française, toutes lettres dites : Linum strictum -> Linomme strictomme."""
    def mot(w):
        for a, b in ((r"ae|oe", "é"), (r"ch", "k"), (r"w", "v"), (r"W", "V"), (r"y", "i"),
                     (r"e(?=[bcdfgklmnprstvz][aeiou])", "é"), (r"um$", "omme"), (r"(?<=[aeiou])([nr]?)s$", r"\1sse"), (r"x$", "xe")):
            w = re.sub(a, b, w)
        return w
    return " ".join(mot(w) for w in nom.split())


def dit(t: str, latins=()) -> str:
    """Le texte écrit comme il se prononce : chiffres, heures, abréviations, noms latins (latins : ceux du carnet)
    et familles latines (Laridae -> Laridés)."""
    for a, b in LEXIQUE.items():
        t = t.replace(a, b)
    for n in sorted(latins, key=len, reverse=True):
        t = t.replace(n, latin(n))
    t = re.sub(r"[«»“”\"]", "", t)
    t = re.sub(r"(?<=\d)[   ](?=\d{3}\b)", "", t)  # 950 000 -> 950000
    t = re.sub(r"\b(\d{1,2}) h(?: (\d{2}))?\b",
               lambda m: f"{m[1]} heure{'s' * (int(m[1]) > 1)}" + (f" {int(m[2])}" if m[2] and int(m[2]) else ""), t)
    t = re.sub(r"\b(\d+),(\d+)\b", lambda m: f"{m[1]} virgule " + "zéro " * (len(m[2]) - len(m[2].lstrip("0")))
               + (m[2].lstrip("0") or ""), t)
    t = re.sub(r"\s*%", " pour cent", t)
    t = re.sub(r"\bkm\b", "kilomètres", t)
    t = re.sub(r"\bn°\s*", "numéro ", t)
    t = re.sub(r"\b1(er|re)\b", lambda m: "premier" if m[1] == "er" else "première", t)
    t = re.sub(r"\b([A-Z][a-z]+?)(idae|inae|aceae)\b",
               lambda m: m[1].replace("ae", "é") + {"idae": "idés", "inae": "inés", "aceae": "acées"}[m[2]], t)
    t = re.sub(r"\b(\d+)\b(?=\s*([\w-]*))", lambda m: lettres(int(m[1]), m[2].lower() in FEMININ), t)
    return " ".join(t.split())


def norm(t: str) -> str:
    """Pour comparer un texte à ce que Whisper a entendu : sans accents, sans espaces, heures et unités abrégées."""
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"\bheures?\b", "h", t)
    t = re.sub(r"\bpour ?cent\b|%|\bvirgule\b", "", t)
    t = re.sub(r"\bkilometres?\b", "km", t)
    return re.sub(r"[^a-z0-9]+", "", t)


# une clé phonétique grossière, mot par mot : Whisper écrit « saut de Salomon » ou « pique et pêche » pour un nom bien dit.
# é, è, ê (3) restent distincts du e muet : « huppé » lu « up » ne passe pas.
PHON = [(r"(?<=..)(?:er|ez|et)$", "3"), (r"ph", "f"), (r"th", "t"), (r"sch|ch|sh", "x"), (r"(?<![cs])h", ""), (r"qu|ck|q", "k"),
        (r"c(?=[eiy3])", "s"), (r"c", "k"), (r"gu(?=[eiy3])", "g"), (r"g(?=[eiy3])", "j"), (r"(?<=[aeiouy3])s(?=[aeiouy3])", "z"),
        (r"ill", "y"), (r"eau|au", "o"), (r"oi|oy", "wa"), (r"ou", "U"), (r"oeu|œu|eu|œ", "9"), (r"ai|ei", "3"),
        (r"(?:ain|ein|aim|in|im|un|um|yn)(?![aeiouy3n])", "1"), (r"(?:an|am|en|em)(?![aeiouy3n])", "A"),
        (r"(?:on|om)(?![aeiouy3n])", "O"), (r"y", "i"), (r"(?<=.)[stxdpz]$", ""), (r"(?<=.)[stxdpz]$", ""), (r"(?<=..)e$", ""),
        (r"(.)\1+", r"\1")]


def phon(t: str) -> str:
    t = re.sub(r"[éèêë]", "3", t.lower())
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    out = []
    for m in re.findall(r"[a-zœ3]+", t):
        for a, b in PHON:
            m = re.sub(a, b, m)
        out.append(m)
    return "".join(out)


def proche(terme: str, lu: str) -> float:
    """À quel point un nom se retrouve dans la transcription (1 : mot pour mot ; Whisper peut l'écrire à une lettre près,
    mais une syllabe avalée, « huppé » lu « up », ne passe pas)."""
    if not terme or terme in lu:
        return 1.0
    best = 0.0
    for n in {len(terme) - 1, len(terme), len(terme) + 1}:
        for i in range(max(1, len(lu) - n + 1)):
            best = max(best, difflib.SequenceMatcher(None, terme, lu[i:i + n]).ratio())
    return best


def phrases(texte: str, mini: int = 7) -> list[str]:
    """Le texte en morceaux d'au moins quelques mots : la voix avale parfois une phrase trop courte, seule."""
    out = []
    for s in re.split(r"(?<=[.!?…])\s+", texte.strip()):
        if out and len(out[-1].split()) < mini:
            out[-1] += " " + s
        elif s:
            out.append(s)
    if len(out) > 1 and len(out[-1].split()) < mini:
        fin = out.pop()
        out[-1] += " " + fin
    return out


# --- Pocket TTS, dans des processus à part : il n'occupe qu'un cœur, quatre processus lisent deux fois plus vite

_tts = {}


def _init():
    import torch
    from pocket_tts import TTSModel
    torch.set_num_threads(2)
    _tts["m"] = TTSModel.load_model(language="french_24l")
    _tts["v"] = _tts["m"].get_state_for_audio_prompt(os.environ.get("VOIX_OFF", "estelle"))  # ou hf://kyutai/tts-voices/<fichier>.wav


def _parle(texte: str) -> np.ndarray:
    return _tts["m"].generate_audio(_tts["v"], texte).clamp(-1, 1).numpy().astype(np.float32)


def _whisper():
    """Whisper large-v3-turbo sur la carte graphique, sinon small sur le processeur ; None s'il n'est pas installé."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None, ""
    essais = [("cuda", "float16", "large-v3-turbo"), ("cpu", "int8", "small")]
    try:
        import torch  # charge les DLL CUDA (cuBLAS, cuDNN) livrées avec torch
        if not torch.cuda.is_available():
            essais = essais[1:]
    except ImportError:
        essais = essais[1:]
    for device, calcul, nom in essais:
        nom = os.environ.get("VOIX_WHISPER", nom)
        try:
            asr = WhisperModel(nom, device=device, compute_type=calcul)
            list(asr.transcribe(np.zeros(16000, np.float32), language="fr")[0])  # échoue ici s'il manque une DLL
            return asr, f"Whisper {nom}"
        except Exception:
            continue
    return None, ""


class Lecteur:
    def __init__(self, essais: int = ESSAIS):
        # « spawn » partout, comme sous Windows : sous Linux, un processus copié (fork) d'un parent qui a déjà fait
        # tourner torch et Whisper peut rester bloqué pour toujours en chargeant Pocket TTS
        self.pool = cf.ProcessPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 4)), initializer=_init,
                                           mp_context=multiprocessing.get_context("spawn"))
        self.asr, self.asr_nom = _whisper() if essais > 1 else (None, "")
        self.essais = essais if self.asr else 1
        self.relus = set()   # morceaux lus plus d'une fois
        self.douteux = []    # noms encore mal entendus après tous les essais
        self.latins = ()     # les noms latins du carnet, lus à la française

    def ecoute(self, audio: np.ndarray) -> str:
        x = np.interp(np.arange(0, len(audio), SR / 16000), np.arange(len(audio)), audio).astype(np.float32)
        return " ".join(s.text for s in self.asr.transcribe(x, language="fr", condition_on_previous_text=False)[0])

    def note(self, texte: str, termes: list[str], audio: np.ndarray) -> dict:
        """Fidélité du morceau entier, et du nom le moins bien entendu (1 : mot pour mot ou à l'oreille)."""
        brut = self.ecoute(audio)
        lu, son = norm(brut), phon(brut)  # mot pour mot, et à l'oreille : Whisper écrit « saut » pour « sceau »
        dits = lambda x: dit(x, self.latins)  # noqa: E731
        g = max([difflib.SequenceMatcher(None, norm(v), lu).ratio() for v in (texte, dits(texte))]
                + [difflib.SequenceMatcher(None, phon(dits(texte)), son).ratio()])
        t, nom = min(((max(proche(norm(x), lu), proche(norm(dits(x)), lu), proche(phon(dits(x)), son)), x) for x in termes),
                     default=(1.0, ""))
        return {"g": g, "t": t, "nom": nom, "lu": brut, "audio": audio}

    def lire(self, passages: dict[str, tuple[str, list[str]]], latins=()) -> dict[str, np.ndarray]:
        """{clé: (texte, noms à bien prononcer)} -> {clé: audio 24 kHz}, chaque morceau réécouté par Whisper."""
        self.latins = tuple(latins)
        morceaux = [(k, p, [t for t in termes if norm(t) and norm(t) in norm(p)])
                    for k, (texte, termes) in passages.items() for p in phrases(texte)]
        self.notes: dict[int, dict] = {}
        bon = lambda n: n["g"] >= 0.92 and n["t"] >= 0.85
        todo = list(range(len(morceaux)))
        for essai in range(self.essais):
            futs = {self.pool.submit(_parle, dit(morceaux[j][1], self.latins)): j for j in todo}
            for f in cf.as_completed(futs):
                j = futs[f]
                n = self.note(*morceaux[j][1:], f.result()) if self.asr else {"g": 1.0, "t": 1.0, "nom": "", "audio": f.result()}
                if j not in self.notes or min(n["g"], n["t"]) > min(self.notes[j]["g"], self.notes[j]["t"]):
                    self.notes[j] = n
            todo = [j for j in todo if not bon(self.notes[j])]
            if not todo or essai == self.essais - 1:
                break
            self.relus |= set(todo)
        self.douteux += [self.notes[j]["nom"] for j in todo if self.notes[j]["t"] < 0.85]
        self.fidelite = float(np.mean([min(n["g"], n["t"]) for n in self.notes.values()])) if self.notes else 1.0
        self.morceaux = morceaux
        pause = np.zeros(int(0.3 * SR), np.float32)
        out: dict[str, list] = {}
        for j, (k, _, _) in enumerate(morceaux):
            out.setdefault(k, []).extend([self.notes[j]["audio"], pause])
        return {k: np.concatenate(v) for k, v in out.items()}

    def close(self):
        self.pool.shutdown()
        self.asr = None


def ecrit(audio: np.ndarray, dst: pathlib.Path) -> pathlib.Path:
    """WAV, ou MP3 (40 kb/s : la voix seule) pour le glisser dans la page."""
    pcm = (audio * 32767).astype(np.int16).tobytes()
    if dst.suffix == ".mp3":
        from .birds import ffmpeg_exe
        subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-b:a", "40k", str(dst)], input=pcm, check=True)
    else:
        with wave.open(str(dst), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm)
    return dst


def latins(c: dict) -> set[str]:
    """Les noms scientifiques du carnet : espèces, pistes et autres possibles."""
    return {n for e in c["entries"] for n in (e["sci"], e.get("piste"), *e.get("alternatives", [])) if n}


def sans_latin(t: str) -> str:
    return re.sub(r"\s*\([A-Z][a-z]+(?: [a-z-]+){0,2}\)", "", t)


def passages(c: dict) -> dict[str, tuple[str, list[str]]]:
    """Ce que dit la voix : la couverture et le récit, chaque planche dans l'ordre de la page, le mot de ton carnet,
    puis le bilan de la balade et ses moments forts.
    Le nom latin entre parenthèses après un nom français (« violette des chiens (Viola canina) ») n'est pas lu."""
    noms = [c.get("lieu")] + list(latins(c))
    for e in c["entries"]:
        noms += [e["fr"], e.get("near")]
        for m in re.findall(r"(?:aussi être|Sans doute|peut-être|plutôt) ([^.;:,]+)", sans_latin(e.get("doute", ""))):
            noms += m.split(" ou ")  # les autres espèces possibles
    noms = sorted({n.strip() for n in noms if n and n.strip()}, key=len, reverse=True)

    def avec_noms(texte):
        texte = sans_latin(texte)
        return texte, [n for n in noms if n.lower() in texte.lower()]

    pl = lambda n, mot: f"{n} {mot}{'s' * (n > 1)}"
    km = f"{c['km']:.1f}".replace(".", ",")
    out = {"couverture": avec_noms(
        f"Voici le carnet de terrain : {c['titre']}. {c['date'][:1].upper()}{c['date'][1:]}" + (f", {c['lieu']}" if c.get("lieu") else "")
        + f". {c['duree']} de balade, {km} km de sentiers, {pl(c['n_photo'], 'espèce')} vue{'s' * (c['n_photo'] > 1)}"
        + f" et {c['n_son']} entendue{'s' * (c['n_son'] > 1)}. {c.get('recit', '')}")}
    vus = [e for e in c["entries"] if e["kind"] != "son"]
    for titre, groupe in (("Ce que j'ai vu.", vus), ("Ce que j'ai entendu.", [e for e in c["entries"] if e["kind"] == "son"])):
        for i, e in enumerate(groupe):
            out[e["n"]] = avec_noms(
                (titre + " " if i == 0 else "") + f"Numéro {e['n']}, {e['time']}" + (f", {e['near']}" if e.get("near") else "")
                + f" : {e['fr']}. {e['note']}" + (f" {e['doute']}" if e.get("doute") else "")
                + (" Écoute son chant." if e.get("audio") else ""))
    if c.get("mot"):
        out["mot"] = avec_noms("Le mot de ton carnet. " + c["mot"])
    if (c.get("bilan") or {}).get("texte"):  # le bilan et ses moments forts (carnet/bilan.py) : la voix finit par lui
        out["bilan"] = avec_noms(c["bilan"]["texte"])
    return out


def lire_carnet(c: dict, dossier: str | pathlib.Path) -> bool:
    """Lit le carnet à voix haute : c["voix"] (couverture, mot, bilan) et e["voix"] (chaque planche) deviennent des MP3.
    Ajoute l'étape au journal de l'agent. False si Pocket TTS n'est pas installé."""
    try:
        import pocket_tts  # noqa: F401
    except ImportError:
        print("Pas de lecture à voix haute : pip install pocket-tts faster-whisper", flush=True)
        return False
    t = time.time()
    dossier = pathlib.Path(dossier)
    lecteur = Lecteur()
    try:
        audio = lecteur.lire(passages(c), latins(c))
    finally:
        lecteur.close()
    c["voix"] = {}
    for k, a in audio.items():
        f = ecrit(a, dossier / f"voix_{k}.mp3")
        if isinstance(k, int):
            next(e for e in c["entries"] if e["n"] == k)["voix"] = str(f)
        else:
            c["voix"][k] = str(f)
    duree = sum(len(a) for a in audio.values()) / SR
    c["voix_min"] = max(1, round(duree / 60))
    c.setdefault("modeles", {})["voix"] = "Pocket TTS (Kyutai), voix Estelle" + (f", {lecteur.asr_nom} (OpenAI)" if lecteur.asr_nom else "")
    n = len(lecteur.relus)
    detail = (f"{len(audio)} passages, {c['voix_min']} min d'écoute"
              + (f" ; Whisper réécoute chaque phrase (fidélité {lecteur.fidelite:.2f}), {n} relue{'s' * (n > 1)} pour mieux "
                 "les dire".replace(".", ",") if lecteur.asr_nom else "")
              + (f" ; encore incertain{'s' * (len(lecteur.douteux) > 1)} : {', '.join(dict.fromkeys(lecteur.douteux))}" if lecteur.douteux else ""))
    if lecteur.asr_nom:  # pour le tableau de bord : Whisper a réécouté chaque phrase
        c.setdefault("decisions", {}).update(voix_relues=n, voix_douteux=len(dict.fromkeys(lecteur.douteux)))
    c["journal"].append({"title": "Je lis le carnet à voix haute", "detail": detail, "seconds": round(time.time() - t, 1),
                         "tool": "Pocket TTS (Kyutai), voix Estelle, sur le processeur" + (f" + {lecteur.asr_nom}" if lecteur.asr_nom else "")})
    from . import evenements
    evenements.emettre("etape", **c["journal"][-1])  # l'appli locale l'affiche aussi
    print(f"[{time.time() - t:>6.1f} s] Je lis le carnet à voix haute — {detail}", flush=True)
    return True


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    textes = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    lecteur = Lecteur()
    for nom, a in lecteur.lire({k: (v, []) for k, v in textes.items()}).items():
        ecrit(a[:-int(0.3 * SR)], out / f"{nom}.wav")
        print(nom, f"{len(a) / SR:.1f} s", flush=True)
    print(f"fidélité moyenne {lecteur.fidelite:.2f}, {lecteur.relus} morceau(x) relu(s)")
    lecteur.close()
