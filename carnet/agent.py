"""The agent: plans the work on a walk folder, calls each local tool, cross-checks
the results, then writes and lays out the notebook. Every step is logged in the
"journal de l'agent" printed at the end of the notebook."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import time

from . import birds, checklist, evenements, ingest, mapping, paint, sonogram
from .fiches import Encyclopedia
from .llm import LLM
from .refs import Portraits

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

SYSTEM = (
    "Tu es « Carnet de terrain », un assistant naturaliste qui tourne entièrement sur l'ordinateur du promeneur. "
    "Tu rédiges son carnet de balade illustré, en français, avec un ton chaleureux et précis, comme un naturaliste "
    "qui note sur le vif. Règles strictes : tu n'utilises QUE les faits fournis (observation et fiche encyclopédique). "
    "Tu n'inventes aucun lieu, aucune date, aucun chiffre, aucun comportement absent des faits. "
    "Pas de titre, pas de liste, pas de markdown, pas d'emoji."
)


def hhmm(t: dt.datetime) -> str:
    return f"{t.hour} h {t.minute:02d}"  # « 0 h 40 » pour un hibou après minuit, pas « h 40 »


def date_fr(t: dt.datetime) -> str:
    return f"{JOURS[t.weekday()]} {t.day} {MOIS[t.month - 1]} {t.year}"


def group_label(c: dict) -> str:
    k, cl, o = c.get("group", ""), c.get("class", ""), c.get("order", "")
    if cl == "Aves":
        return "Oiseau"
    if o == "Lepidoptera":
        return "Papillon"
    if o == "Coleoptera":
        return "Coléoptère"
    if cl == "Insecta":
        return "Insecte"
    if cl in ("Branchiopoda", "Malacostraca", "Maxillopoda"):
        return "Crustacé"
    if cl == "Arachnida":
        return "Araignée"
    if k == "Fungi":
        return "Champignon"
    if cl == "Pinopsida":
        return "Conifère"
    if cl in ("Polypodiopsida",):
        return "Fougère"
    if k == "Plantae":
        return "Plante"
    return "Être vivant"


def clean(text: str) -> str:
    text = re.sub(r"[*_#`]+", "", text)
    text = re.sub(r"\s*\n\s*\n\s*", " ", text)
    text = re.sub(r"^\s*(note|observation)\s*[:\-–]\s*", "", text, flags=re.I)
    return text.strip().strip("«»\"' ")


def guard(text: str, facts: str) -> tuple[str, int]:
    """Drop every sentence that quotes a number found nowhere in the facts (a typical invention)."""
    if not text:
        return text, 0
    known = set(re.findall(r"\d+", facts))
    sentences = re.split(r"(?<=[.!?…])\s+", text.replace("\n", " "))
    kept = [x for x in sentences if not (set(re.findall(r"\d+", x)) - known)]
    return " ".join(kept).strip(), len(sentences) - len(kept)


class Journal:
    def __init__(self):
        self.steps: list[dict] = []
        self._t = time.time()

    def log(self, title: str, detail: str, tool: str = "", **extra):
        """extra : niveau=2 pour une décision de l'enquête, sous l'étape « J'enquête sur mes doutes »."""
        now = time.time()
        self.steps.append({"title": title, "detail": detail, "tool": tool, "seconds": round(now - self._t, 1), **extra})
        self._t = now
        print(f"[{self.steps[-1]['seconds']:>6.1f} s] " + "    " * (extra.get("niveau", 1) - 1) + f"{title} — {detail}"
              + (f" [{tool}]" if tool else ""), flush=True)
        evenements.emettre("etape", **self.steps[-1])


def trace_de(walk, minuit: dt.datetime | None = None) -> list[tuple] | None:
    """La trace GPS du téléphone, telle quelle ; une photo ou un son ne s'y ajoute que là où elle a un trou
    (plus d'une minute sans point) : ailleurs, ils sont déjà sur le chemin. Avec minuit, chaque point garde
    aussi son heure, en secondes depuis minuit (pour rejouer la balade sur la carte)."""
    if not walk.track:
        return None
    import bisect
    temps = [t for t, _, _ in walk.track]

    def isole(m):
        i = bisect.bisect_left(temps, m.time)
        return all(abs((t - m.time).total_seconds()) > 60 for t in temps[max(0, i - 1):i + 1])
    suite = sorted(walk.track + [(m.time, m.lat, m.lon) for m in walk.all if m.lat is not None and isole(m)], key=lambda x: x[0])
    if minuit is not None:
        return [(la, lo, (t - minuit).total_seconds()) for t, la, lo in suite]
    return [(la, lo) for _, la, lo in suite]


def _position(e: dict) -> dict:
    m = next((m for m in e["media"] if m.lat is not None), None)
    return {"lat": round(m.lat, 6), "lon": round(m.lon, 6)} if m else {"lat": None, "lon": None}


def run(folder: str, out_dir: str, llm_spec: str = "none", lieu: str | None = None, cache_dir: str | None = None,
        online: bool = True, vision_check: str | None = None, poser: bool = False, peinture: str = "auto",
        collection_dir: str | None = None, preparation: str | None = None) -> dict:
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    work = out / "_atelier"; work.mkdir(exist_ok=True)
    cache = pathlib.Path(cache_dir or (pathlib.Path.home() / ".cache" / "carnet-de-terrain"))
    J = Journal()

    # 1. read the walk
    walk = ingest.scan(folder)
    if not walk.photos and not walk.sounds:
        raise SystemExit("Aucune photo ni aucun son trouvé dans " + folder)
    lat, lon = walk.centre
    J.log("Je lis ta balade", f"{len(walk.photos)} photos, {len(walk.sounds)} enregistrements, "
          f"de {hhmm(walk.start)} à {hhmm(walk.end)}, "
          + (f"trace GPS du téléphone ({len(walk.track)} points)" if walk.track else "position GPS lue dans les photos"),
          "EXIF + horodatage" + (" + trace GPX" if walk.track else ""))

    cl = checklist.load()
    J.log("J'ouvre la liste des espèces de France", f"{len(cl.species):,} espèces connues".replace(",", "\u202f") + ", hors-ligne",
          "liste régionale (iNaturalist)")

    # 2. listen
    listener = birds.BirdListener()
    import contextlib, io as _io
    with contextlib.redirect_stdout(_io.StringIO()):
        heard = listener.listen(walk.sounds, lat, lon, walk.start.replace(tzinfo=None), min_conf=0.25)
    J.log("J'écoute les enregistrements", f"{len(heard)} espèces d'oiseaux reconnues au chant : " +
          ", ".join(h["sci"] for h in heard), "BirdNET 2.4 (TFLite, CPU)")

    # 3. look
    from .vision import PhotoIdentifier
    pid = PhotoIdentifier()
    seen = []
    removed = []
    renamed = []
    for m in walk.photos:
        d = pid.identify(m.path, cl, m.lat if m.lat is not None else lat, m.lon if m.lon is not None else lon, m.time.date())
        d["media"] = m
        seen.append(d)
        removed += [f"{c['sci']}" for c in d["rejected_out_of_range"]]
        renamed += [f"{c['sci']} = {pid.renamed[c['sci']]}" for c in d["raw_top"][:1] if pid.renamed.get(c["sci"]) == d.get("piste", d["sci"])]
    J.log("Je regarde les photos", f"{len(seen)} photos analysées parmi 950 000 espèces du vivant", f"BioCLIP 2 (ViT-L/14, {pid.device})")
    J.log("Je vérifie que chaque espèce vit bien en France",
          f"{len(removed)} propositions écartées car absentes de France (ex. : {', '.join(removed[:3])}) ; "
          f"je favorise les espèces souvent vues dans la région en {MOIS[walk.start.month - 1]}"
          + (f" ; genre renommé reconnu : {', '.join(dict.fromkeys(renamed))}" if renamed else ""),
          "liste régionale + fréquences par lieu et par mois")

    n_affirmes = sum(d["rank"] == "espèce" for d in seen)
    J.log("Je n'affirme que ce que je mesure", f"{n_affirmes} photo(s) nommée(s) à l'espèce ; pour les {len(seen) - n_affirmes} autre(s), "
          "l'espèce n'atteint pas 70 % : je m'arrête au genre, à la famille ou plus haut, et je garde l'espèce comme piste",
          "BioCLIP 2, probabilités regroupées par genre, famille, ordre")

    # 3 bis. the doubtful ones: Ministral chooses its tools to investigate each of them; the fixed rule otherwise
    from .vlm import VisionChecker
    vc = VisionChecker(vision_check, cache) if vision_check else None
    enquete = False
    # ce que l'agent a décidé, en chiffres : le tableau de bord du carnet (carnet/decisions.py) ; le détail de
    # chaque enquête est dans le journal, une étape par outil choisi
    decisions = {"doutes": sum(d["confidence"] != "sûr" for d in seen) + sum(h["confidence"] != "sûr" for h in heard),
                 "enquete": "règle", "hors_france": len(removed), "renommes": len(dict.fromkeys(renamed))}
    if llm_spec.startswith("ollama:"):
        from .enquete import Repli, enqueter
        try:
            J.log(*enqueter(seen, heard, cl, pid, listener, LLM(llm_spec, cache), J, poser, vc,
                            (lat, lon, walk.start.replace(tzinfo=None))), "vision.trancher + BirdNET")
            enquete = True
            decisions["enquete"] = "modèle"
        except Repli as err:
            modele = llm_spec.partition(":")[2]
            pourquoi = (f"{modele} n'est pas dans Ollama ({err}) : ollama pull {modele}" if str(err).startswith("HTTP 404") else
                        f"{llm_spec} ne sait pas appeler d'outils ({err})" if str(err).startswith("HTTP") else
                        f"Ollama ne répond pas ({err})")
            J.log("Je reviens à mon ordre fixe", pourquoi, "repli")
            decisions["enquete"] = "repli"
    if vc and not enquete:
        fixed = vc.check_all(seen, cl, pid)
        J.log("Je relis les photos douteuses avec mes propres yeux", fixed, vc.name)
    del vc
    import gc; gc.collect()

    # 3 ter. when in doubt, ask the walker; remember the answers for the next walks
    from . import questions
    decisions["questions"] = {}
    titre_q, detail_q = questions.relire(seen, heard, cl, cache, poser, decisions["questions"])
    J.log(titre_q, detail_q, "toi + ma mémoire locale (memoire.json)")

    # 4. build the entries (one per species)
    entries: dict[str, dict] = {}
    for d in seen:
        sci = d["sci"]
        piste = d.get("piste") if d["rank"] != "espèce" and d.get("piste") else None
        if d["rank"] == "espèce":
            fr = cl.french(sci)
        elif d["rank"] == "genre":  # le genre prend le premier mot du nom de son espèce la plus probable (Violette)
            fr = (cl.french(piste or "") or cl.french(next((a for a in d["alternatives"] if a.startswith(sci + " ")), ""))).split(" ")[0]
        elif d["rank"] == "règne":
            fr = {"Plantae": "Plante", "Animalia": "Animal", "Fungi": "Champignon"}.get(sci, "Être vivant")
        else:
            fr = group_label(d)
        e = entries.setdefault(sci, {"sci": sci, "fr": fr, "rank": d["rank"], "kind": "photo",
                                     "group": fr if d["rank"] == "règne" else group_label(d),
                                     "confidence": d["confidence"], "how": f"BioCLIP 2, score {d['score']:.2f}".replace(".", ",") + d.get("toi", ""),
                                     "time_dt": d["media"].time, "media": [], "alternatives": d["alternatives"], "piste": piste,
                                     "autre_regne": d.get("autre_regne")})
        e["media"].append(d["media"])
    for h in heard:
        e = entries.get(h["sci"])
        how = f"BirdNET, confiance {round(h['best'] * 100)} %" + h.get("toi", "")
        if e:
            e["kind"] = "photo+son"; e["how"] += " ; " + how; e["bird"] = h
            e["media"].append(h["media"])  # l'enregistrement aussi : carte numérotée et carnet.json complet
            continue
        entries[h["sci"]] = {"sci": h["sci"], "fr": cl.french(h["sci"]) or h["en"], "rank": "espèce", "kind": "son",
                             "group": "Oiseau", "confidence": h["confidence"], "how": how, "time_dt": h["time"],
                             "media": [h["media"]], "bird": h, "alternatives": []}
    ordered = sorted(entries.values(), key=lambda e: e["time_dt"])
    for i, e in enumerate(ordered, 1):
        e["n"] = i
        e["time"] = hhmm(e["time_dt"])
        e["fr"] = (e["fr"] or e["sci"])[:1].upper() + (e["fr"] or e["sci"])[1:]
        nom = lambda a: f"{cl.french(a)[:1].lower() + cl.french(a)[1:]} ({a})" if cl.french(a) else a  # noqa: E731
        if e.get("piste"):  # arrêté au genre, à la famille... : on le dit, avec la piste
            from .enquete import AU
            alts = [nom(a) for a in e["alternatives"] if a != e["piste"]][:2]
            e["doute"] = (f"Je m'arrête {AU[e['rank']]} : l'espèce n'est pas sûre. Sans doute {nom(e['piste'])}"
                          + (f", peut-être {' ou '.join(alts)}" if alts else "") + "."
                          + (f" Un deuxième avis y voit plutôt {e['autre_regne']}." if e.get("autre_regne") else ""))
        elif e["confidence"] != "sûr":
            alts = [(cl.french(a)[:1].lower() + cl.french(a)[1:]) if cl.french(a) else a
                    for a in e["alternatives"][:2] if a != e["sci"]]
            if alts:
                why = f"ce pourrait aussi être {' ou '.join(alts)}."
            elif "bird" in e:
                why = f"BirdNET n'en est sûr qu'à {round(e['bird']['best'] * 100)} %."
            else:
                why = "la photo ne suffit pas à trancher."
            e["doute"] = ("À confirmer : " if e["confidence"] == "à confirmer" else "Probable : ") + why

    # 5. map (also gives the nearest named place of each observation)
    media_n: dict[str, list[int]] = {}
    for e in ordered:
        for m in e["media"]:
            media_n.setdefault(str(m.path), []).append(e["n"])
    minuit = walk.start.replace(hour=0, minute=0, second=0, microsecond=0)  # l'horloge de la balade rejouée sur la carte
    pts = [{"lat": m.lat, "lon": m.lon, "kind": m.kind, "time": hhmm(m.time), "t": (m.time - minuit).total_seconds(),
            "n": "·".join(map(str, media_n.get(str(m.path), []))) or None, "path": str(m.path)} for m in walk.all]
    trace = trace_de(walk, minuit)
    carte = mapping.build_map(pts, cache, online=online, trace=trace, heures=(hhmm(walk.start), hhmm(walk.end)))
    near = {p["path"]: p.get("near") for p in pts}
    pos = {p["path"]: (p["lat"], p["lon"]) for p in pts}
    for e in ordered:
        e["near"] = near.get(str(e["media"][0].path))
        e["lat"], e["lon"] = pos.get(str(e["media"][0].path), (None, None))
    J.log("Je dessine la carte", (f"itinéraire suivi par le GPS du téléphone : {carte['km']:.1f} km" if trace else
                                  f"itinéraire reconstitué sur les sentiers : {carte['km']:.1f} km").replace(".", ","),
          "OpenStreetMap hors-ligne + aquarelle SVG")

    # 5 bis. the species to protect: what the law and the red lists say, where each one was seen (offline, statuts.py)
    from . import statuts
    proteger = statuts.pour_le_carnet(ordered, lat, lon, walk.start.month)
    J.log("Je vérifie les espèces protégées", statuts.bilan(ordered, proteger), statuts.OUTIL, proteger=proteger)

    # 6. paint, then have BioCLIP reread each painting: the genus seen on the photo must still be recognisable
    def recognisable(e):
        taxon = (e.get("piste") or e["sci"]).split()[0]  # genus of the best lead, even when only its family is affirmed

        def check(img):
            from bioclip import Rank
            def genera(p):  # BioCLIP's genus, and today's when it still uses an old name (Sylvia for Curruca)
                sci = f"{p['genus']} {p['species_epithet']}"
                return {p["genus"], p.get("family"), ((cl.get(sci) or {}).get("sci") or pid.renamed.get(sci, sci)).split()[0]}
            ok = any(taxon in genera(p) for p in pid.clf.predict([img], Rank.SPECIES, k=10))
            e["ratees"] = e.get("ratees", 0) + (not ok)  # 1: painted again, 2: back to the OpenCV filter
            return ok
        return check

    painter = paint.Painter(peinture)
    if painter.why:
        J.log("Je prépare mes pinceaux", "pas d'aquarelle par IA : " + painter.why + " ; je peins avec le filtre classique", "OpenCV")
    for e in ordered:
        if "photo" in e["kind"]:
            m = e["media"][0]
            e["image"] = painter.paint(str(m.path), str(work / f"planche_{e['n']:02d}.webp"), seed=e["n"], check=recognisable(e))
        if "bird" in e:
            src, s, t = birds.best_window(e["bird"])
            clip = birds.extract_clip(src.path, s, t, work / f"chant_{e['n']:02d}.mp3")
            e["audio"] = clip
            e["sonogram"] = sonogram.sonogram(clip, str(work / f"sonogramme_{e['n']:02d}.png"))
        if e.get("image") or e.get("audio"):
            evenements.planche(e)
    portraits = Portraits(cache, online)
    n_port = 0
    for e in ordered:
        if e["kind"] == "son":
            ref = portraits.get(e["sci"])
            if ref:
                e["image"] = painter.paint(ref["photo"], str(work / f"portrait_{e['n']:02d}.webp"), seed=100 + e["n"],
                                           check=recognisable(e))
                e["image_credit"] = "Portrait peint d'après une photo de référence : " + ref["credit"]
                evenements.planche(e)
                n_port += 1
    painter.close()
    J.log("Je peins les planches", f"{sum(1 for e in ordered if 'photo' in e['kind'])} aquarelles d'après tes photos, "
          f"{n_port} portraits d'oiseaux, {sum(1 for e in ordered if 'audio' in e)} sonogrammes à l'encre", painter.name + " + librosa")
    relues = [e for e in ordered if "ratees" in e]
    if relues:
        again = [e["fr"] for e in relues if e["ratees"] == 1]
        lost = [e["fr"] for e in relues if e["ratees"] == 2]
        J.log("Je vérifie mes aquarelles", f"BioCLIP relit chaque aquarelle : {len(relues) - len(lost)} sur {len(relues)} gardées"
              + (f" (repeinte{'s' if len(again) > 1 else ''} une deuxième fois : {', '.join(again)})" if again else "")
              + (f" ; l'espèce n'était plus reconnaissable sur {', '.join(lost)} : peinte au filtre classique" if lost else ""),
              "BioCLIP 2")

    # 7. read the encyclopedia
    enc = Encyclopedia(cache, online)
    for e in ordered:
        names = [e["sci"]] if e["rank"] == "espèce" else [f"{e['sci']} (plante)", f"{e['sci']} (genre)", e["sci"]]
        e["fiche"] = enc.lookup(names)
    J.log("Je consulte l'encyclopédie", f"{sum(1 for e in ordered if e['fiche'].get('extract'))} fiches trouvées sur "
          f"{len(ordered)}", "Wikipédia FR (cache local)")

    # 8. write, from facts only, then check what was written
    llm = LLM(llm_spec, cache)
    removed_sentences = 0
    for e in ordered:
        how_seen = "vue et photographiée" if "photo" in e["kind"] else "entendue, son chant a été enregistré"
        fiche = e["fiche"].get("extract", "")[:700]
        facts = (f"Observation n°{e['n']} : {e['fr']} ({e['sci']}), {e['group'].lower()}, {how_seen} à {e['time']}"
                 + (f", près du lieu-dit « {e['near']} »" if e.get("near") else "") + ".\n"
                 f"Fiche encyclopédique : « {fiche or 'aucune fiche disponible'} »")
        # time and place are already written on the card by the agent itself, so the model only
        # retells one fact from the encyclopedia: nothing to invent about the scene
        ask = ("\n\nÉcris la note de carnet : UNE seule phrase de 30 mots au maximum qui reformule fidèlement le fait le plus "
               "étonnant de la fiche. Commence directement par le fait. N'ajoute rien qui ne soit pas écrit dans la fiche : "
               "ni lieu, ni heure, ni couleur, ni taille, ni chiffre, ni impression personnelle.")
        # sans fiche, rien à reformuler : le modèle écrirait une phrase sur « l'absence de données »
        note = clean(llm.chat(SYSTEM, facts + ask, max_tokens=70, temperature=0.2)) if llm.kind != "none" and fiche else ""
        note, n_rm = guard(note, facts)
        removed_sentences += n_rm
        e["note"] = note or f"{how_seen.capitalize()} à {e['time']}."
    places = [p for p in dict.fromkeys(e.get("near") for e in ordered) if p]
    lieu = lieu or (places[0] if places else "")
    duree = walk.end - walk.start
    dh = f"{duree.seconds // 3600} h {duree.seconds % 3600 // 60:02d}"
    n_photo = sum(1 for e in ordered if "photo" in e["kind"])
    n_son = sum(1 for e in ordered if "son" in e["kind"])
    facts = (f"- Date : {date_fr(walk.start)} ; lieu : {lieu}\n- Lieux-dits traversés, dans l'ordre : {', '.join(places[:8])}\n"
             f"- Départ {hhmm(walk.start)}, arrivée {hhmm(walk.end)}, durée {dh}, distance {'parcourue' if trace else 'estimée'} {str(round(carte['km'], 1)).replace('.', ',')} km\n"
             f"- {len(ordered)} espèces : {n_photo} vues, {n_son} seulement entendues\n"
             f"- Rencontres dans l'ordre : " + "; ".join(f"{e['time']} {e['fr']} ({e['group'].lower()}, {'vu' if 'photo' in e['kind'] else 'entendu'}"
                                                         + (f", près de {e['near']}" if e.get('near') else "") + ")" for e in ordered))
    titre, recit = f"Balade du {date_fr(walk.start)}", ""
    if llm.kind != "none":
        txt = re.sub(r"[*_#`]+", "", llm.chat(SYSTEM, facts + "\n\nRéponds exactement sous cette forme, sur deux lignes :\nTITRE: un titre évocateur de 3 à 7 mots\n"
                             "RÉCIT: le récit de la journée en 60 mots au maximum, au passé composé, à la première personne, dans l'ordre "
                             "chronologique, qui cite 3 ou 4 rencontres marquantes avec leur heure et leur lieu-dit exacts, tels qu'ils figurent dans la liste. "
                             "Ton sobre de relevé naturaliste : des heures, des lieux-dits, des noms d'espèces et le verbe voir ou entendre ; "
                             "aucun adjectif de description, aucune action prêtée aux animaux, aucune odeur, lumière ou météo.", max_tokens=180, temperature=0.2))
        mt = re.search(r"TITRE\s*:\s*(.+?)\s*(?=R[ÉE]CIT\s*:|\n|$)", txt, re.S)
        mr = re.search(r"R[ÉE]CIT\s*:\s*(.+)", txt, re.S)
        titre = clean(mt.group(1)) if mt else titre
        recit = clean(mr.group(1)) if mr else clean(re.sub(r"TITRE\s*:.*", "", txt))
        first, _, rest = txt.strip().partition("\n")
        if not mt and not mr and rest.strip() and len(first.split()) <= 8:  # étiquettes oubliées : 1re ligne = titre
            titre, recit = clean(first), clean(rest)
        recit, n_rm = guard(recit, facts)
        removed_sentences += n_rm
    unsure = [e for e in ordered if e["confidence"] != "sûr" or e.get("piste")]
    sure = [e for e in ordered if e["confidence"] == "sûr"]
    mot = ""
    if unsure:
        names = [e["fr"] for e in unsure]
        mot = "Restent à confirmer : " + (", ".join(names[:-1]) + " et " + names[-1] if len(names) > 1 else names[0]) + ". "
        tips = []
        if any("photo" in e["kind"] for e in unsure):
            tips.append("une photo plus proche, sous un autre angle (feuilles, revers des ailes)")
        if any(e["kind"] == "son" for e in unsure):
            tips.append("un enregistrement plus long, téléphone immobile")
        mot += "La prochaine fois, essaie " + " et ".join(tips) + "."
    if llm.kind != "none" and sure:
        defi_facts = "Espèces observées de façon sûre : " + ", ".join(f"{e['fr']} ({'vu' if 'photo' in e['kind'] else 'entendu'} à {e['time']})" for e in sure)
        defi = clean(llm.chat(SYSTEM, defi_facts + "\n\nPropose au promeneur, en le tutoyant, UN petit défi pour sa prochaine balade lié à une "
                              "de ces espèces, en une seule phrase de 30 mots au maximum, commençant par « Défi : ». "
                              "Ne décris ni son aspect ni son chant.", max_tokens=60, temperature=0.5))
        defi, n_rm = guard(defi, defi_facts)
        removed_sentences += n_rm
        mot = (mot + " " + defi).strip()
    J.log("J'écris le carnet", f"{len(ordered) + 2} textes rédigés à partir des seuls faits" + (f", {llm.tokens} jetons générés en {llm.seconds:.0f} s" if llm.tokens else "") + (f" ({llm.tokens / llm.gen_seconds:.0f} jetons/s en génération pure)" if llm.gen_seconds else "") + (f" ({llm.hits} textes repris du cache d'une exécution précédente)" if llm.hits else "")
          + (f" ; Ollama ne répond plus ({llm.panne}) : phrases types pour le reste" if llm.panne else ""), llm.name)
    J.log("Je me relis", f"{removed_sentences} phrase(s) retirée(s) car elles citaient un chiffre absent des faits et des fiches",
          "garde-fou anti-invention")
    decisions.update(phrases_retirees=removed_sentences, textes=len(ordered) + 2 if llm.kind != "none" else 0)

    # 8 ter. « Le savais-tu ? » : une anecdote par espèce, tirée de son article, relue avant d'entrer au carnet
    from . import savais
    anecdotes = savais.anecdotes(ordered, cache, online, llm if llm.kind != "none" else None)
    for e in ordered:
        r = e.pop("savais_refus", None)
        if r:  # la vérification au travail : ce que le modèle avait redit, et pourquoi c'est refusé
            J.log(f"{e['fr']} · je relis l'anecdote", f"reformulation refusée : {r['pourquoi']} ; "
                  + ("je cite la phrase de l'article telle quelle" if e.get("savais") else "pas d'anecdote pour cette espèce"),
                  niveau=2)
    J.log("Je cherche un « Le savais-tu ? » pour chaque espèce", savais.resume(anecdotes, llm.name),
          "Wikipédia FR (cache local)" + (f" + {llm.name}" if llm.kind != "none" else ""))
    decisions["anecdotes"] = anecdotes

    result = {"titre": titre, "recit": recit, "mot": mot, "lieu": lieu, "date": date_fr(walk.start),
              "debut": hhmm(walk.start), "fin": hhmm(walk.end), "duree": dh, "km": carte["km"],
              "n_photo": n_photo, "n_son": n_son, "entries": ordered, "carte": carte, "journal": J.steps, "decisions": decisions,
              "proteger": proteger,
              "modeles": {"oiseaux": "BirdNET 2.4", "photos": "BioCLIP 2", "texte": llm.name,
                          "peinture": "FLUX.2 [klein] 4B" if painter.name.startswith("FLUX") else ""}}
    # 8 bis. expected vs seen: the sortie prepared before the walk (python -m carnet.preparation), if there is one
    from . import preparation as prep
    p = prep.trouver(folder, walk.start.date(), lat, lon, collection_dir or cache / "collection", preparation)
    if p:
        result["attendu"] = prep.comparer(p, ordered, cl)
        J.log("Je compare à ce que j'avais annoncé", prep.bilan(result["attendu"]),
              "ma fiche de sortie (python -m carnet.preparation)")

    # 9. remember: the walk joins the collection of every walk, which tells what is seen for the first time
    from . import collection, saisons
    J.log("Je range la balade dans ta collection",
          collection.noter(result, walk.start, out / "carnet.html", collection_dir or cache / "collection"),
          "ma collection locale (collection.json)")
    # 10. the same trail at another season: compare, side by side, with the walk of the collection that followed it
    meme = saisons.noter(result, walk.start, out / "carnet.html", collection_dir or cache / "collection", llm, cache, online)
    if meme:
        J.log("Je reconnais ce sentier" if result.get("saisons") else "Je cherche si tu es déjà passé par ces sentiers", meme,
              "ma collection locale + saisons des espèces (liste de France, par mois)")
    # 11. the summary read aloud at the end: the agent picks the three highlights of the walk, the code writes them
    from . import bilan
    b = bilan.choisir(result, llm, J, cl, lat, lon, walk.start.month)
    if b:
        result["bilan"] = b
    (out / "carnet.json").write_text(json.dumps(
        [{"n": e["n"], "sci": e["sci"], "fr": e["fr"], "rank": e["rank"], "kind": e["kind"], "confidence": e["confidence"],
          "how": e["how"], "time": e["time"], "near": e.get("near"), "files": [m.path.name for m in e["media"]], "note": e["note"],
          "doute": e.get("doute", ""), "piste": e.get("piste") or "", "groupe": e["group"],
          "savais": (e.get("savais") or {}).get("texte", ""), "savais_source": (e.get("savais") or {}).get("url", ""),
          # l'heure et la position de la fiche : ce qu'il faut pour la partager (carnet/sciences.py)
          "date": e["time_dt"].isoformat(timespec="seconds"), **_position(e),
          # espèce protégée ou menacée (carnet/statuts.py) : sensible, sa position ne se partage pas
          "statut": (e.get("statut") or {}).get("niveau", ""), "sensible": bool((e.get("statut") or {}).get("sensible"))}
         for e in ordered], ensure_ascii=False, indent=1), encoding="utf-8")
    return result
