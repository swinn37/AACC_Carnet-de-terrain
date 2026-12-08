"""La version anglaise du carnet, faite sur cet ordinateur, pour qui ne lit pas le français.

Le carnet reste écrit en français ; sa version anglaise est rangée dans le même fichier, derrière le bouton FR / EN
du haut de la page (templates/carnet.html.j2). Elle est faite en trois couches, de la plus sûre à la plus libre :
- ce qui ne change jamais (titres, étiquettes, jours, mois, rangs, certitudes, étapes du journal) vient d'un lexique
  écrit à la main, ici même ;
- les noms des espèces viennent d'iNaturalist en anglais (data/noms_anglais.tsv.gz, tools/build_noms_anglais.py), le
  nom latin quand il n'y en a pas : ils sont posés dans les phrases avant la traduction, le modèle ne les invente pas ;
- les phrases (récit, notes, doutes, journal de l'agent, dossiers d'enquête) sont traduites par le modèle local, puis
  relues : une traduction qui perd ou ajoute un chiffre est refusée, et la phrase reste en français.

    c["en"] = traduire(c, "ollama:ministral-3:8b", cache)   # puis render.render(c, ...) écrit les deux langues
"""
from __future__ import annotations

import copy
import gzip
import pathlib
import re
import time
from functools import lru_cache

NOMS = pathlib.Path(__file__).parent / "data" / "noms_anglais.tsv.gz"

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December"]

CERTITUDES = {"sûr": "certain", "probable": "likely", "à confirmer": "to be confirmed"}
RANGS = {"espèce": "species", "genre": "genus", "famille": "family", "ordre": "order", "classe": "class", "règne": "kingdom"}
AU = {"à l'espèce": "at species", "au genre": "at genus", "à la famille": "at family", "à l'ordre": "at order",
      "à la classe": "at class", "au règne": "at kingdom"}
GROUPES = {"Oiseau": "Bird", "Papillon": "Butterfly", "Coléoptère": "Beetle", "Insecte": "Insect", "Crustacé": "Crustacean",
           "Araignée": "Spider", "Champignon": "Fungus", "Conifère": "Conifer", "Fougère": "Fern", "Plante": "Plant",
           "Être vivant": "Living thing", "Animal": "Animal"}

# les étapes du journal (carnet/agent.py, enquete.py, questions.py, voix.py) et les actions de l'enquête
TITRES = {
    "Je lis ta balade": "I read your walk",
    "Je reconnais ce sentier": "I recognise this trail",
    "Je compare à ce que j'avais annoncé": "I compare with what I announced",
    "Je cherche si tu es déjà passé par ces sentiers": "I check whether you have walked these trails before",
    "J'ouvre la liste des espèces de France": "I open the list of the species of France",
    "J'écoute les enregistrements": "I listen to the recordings",
    "Je regarde les photos": "I look at the photos",
    "Je vérifie que chaque espèce vit bien en France": "I check that each species really lives in France",
    "Je n'affirme que ce que je mesure": "I only claim what I measure",
    "J'enquête sur mes doutes": "I investigate my doubts",
    "Je n'ai aucun doute": "I have no doubt",
    "Je tranche": "I decide",
    "Je reviens à mon ordre fixe": "I go back to my fixed order",
    "Je relis les photos douteuses avec mes propres yeux": "I look again at the doubtful photos with my own eyes",
    "Je te pose mes questions": "I ask you my questions",
    "Je me souviens de tes réponses": "I remember your answers",
    "Je garde mes doutes pour le carnet": "I keep my doubts for the notebook",
    "Je dessine la carte": "I draw the map",
    "Je vérifie les espèces protégées": "I check the protected species",
    "Je prépare mes pinceaux": "I get my brushes ready",
    "Je peins les planches": "I paint the plates",
    "Je vérifie mes aquarelles": "I check my watercolours",
    "Je consulte l'encyclopédie": "I read the encyclopedia",
    "J'écris le carnet": "I write the notebook",
    "Je me relis": "I check what I wrote",
    "Je range la balade dans ta collection": "I file the walk in your collection",
    "Je lis le carnet à voix haute": "I read the notebook aloud",
    "Je traduis le carnet en anglais": "I translate the notebook into English",
    "Je cherche un « Le savais-tu ? » pour chaque espèce": "I look for a “Did you know?” for each species",
}
VERBES = {
    "je regarde de plus près": "I take a closer look", "je compare": "I compare",
    "je consulte la liste du lieu et de la saison": "I check the list for this place and season",
    "je demande un deuxième avis": "I ask for a second opinion", "je garde une question pour toi": "I keep a question for you",
    "je réécoute": "I listen again", "je conclus": "I conclude", "je m'en tiens à ma règle": "I stick to my rule",
    "je relis l'anecdote": "I check the anecdote",
}
OUTILS = {"regarder_de_plus_pres": "closer look", "avis_visuel": "second visual opinion", "lieu_et_saison": "place and season",
          "comparer": "compare two candidates", "reecouter": "listen again", "demander_au_promeneur": "ask you",
          "conclure": "conclude"}
REPONSES = {"confirmé": "confirmed", "corrigé": "corrected", "écarté": "discarded", "je ne sais pas": "I don't know",
            "oui": "yes", "non": "no"}

# textes courts qui reviennent tels quels (outils du journal, résultats d'enquête, verdicts, collection)
FIXES = {
    "EXIF + horodatage": "EXIF + timestamps", "EXIF + horodatage + trace GPX": "EXIF + timestamps + GPX track",
    "liste régionale (iNaturalist)": "regional list (iNaturalist)",
    "liste régionale + fréquences par lieu et par mois": "regional list + frequencies by place and month",
    "BioCLIP 2, probabilités regroupées par genre, famille, ordre": "BioCLIP 2, probabilities grouped by genus, family, order",
    "toi + ma mémoire locale (memoire.json)": "you + my local memory (memoire.json)",
    "OpenStreetMap hors-ligne + aquarelle SVG": "offline OpenStreetMap + SVG watercolour",
    "Wikipédia FR (cache local)": "French Wikipedia (local cache)", "garde-fou anti-invention": "anti-invention guardrail",
    "ma collection locale (collection.json)": "my local collection (collection.json)", "repli": "fallback",
    "vision.trancher + BirdNET": "vision.trancher + BirdNET",
    "aucun (phrases types)": "none (template sentences)",
    "personne pour répondre": "nobody to answer", "une question gardée pour toi": "a question kept for you",
    "pas de deuxième avis ici": "no second opinion here", "ne sait pas dire": "cannot tell",
    "outil inconnu : refusé": "unknown tool: refused", "écarté du carnet": "removed from the notebook",
    "budget épuisé : gardé": "budget spent: kept", "veut l'écarter : refusé, pas encore réécouté":
        "wants to discard it: refused, not listened to again yet",
    "espèce affirmée": "species named", "chant écarté": "song discarded", "chant gardé": "song kept", "règle fixe": "fixed rule",
    "Première fois !": "First time!", "Premier chant": "First song", "Première photo": "First photo",
    "espèces ouvrent ta collection": "species open your collection", "première fois": "first time",
    "premières fois": "first times", "espèces dans ta collection": "species in your collection",
    "toutes les identifications sont sûres : pas d'enquête": "all identifications are certain: no investigation",
    "aucun doute : rien à te demander": "no doubt: nothing to ask you",
    "statuts officiels hors ligne (INPN, base Statuts v18)": "official statuses, offline (INPN, Statuts database v18)",
}

# avant le modèle : les chiffres, les heures et les tournures fixes à l'anglaise (le modèle n'a plus qu'à suivre)
AVANT = [
    (re.compile(r"\b(\d{1,2}) h (\d{2})\b"), r"\1:\2"),                         # 12 h 05 -> 12:05
    (re.compile(r"(?<=\d),(?=\d)"), "."),                                         # 7,0 km -> 7.0 km
    (re.compile(r"(?<=\d)[\u202f\u00a0 ](?=\d{3}\b)"), ","),                    # 30 121 -> 30,121
    (re.compile(r"(?<=\d)[\u202f\u00a0 ]%"), "%"),                               # 89 % -> 89%
    (re.compile(r"\bBioCLIP 2, score\b"), "BioCLIP 2, score"),
    (re.compile(r"\bBirdNET, confiance\b"), "BirdNET, confidence"),
    (re.compile(r" ; confirmé par toi le "), "; confirmed by you on "),
    (re.compile(r" ; corrigé par toi le "), "; corrected by you on "),
    (re.compile(r" ; d'après ta correction du "), "; following your correction of "),
    (re.compile(r"\(BioCLIP 2 proposait "), "(BioCLIP 2 suggested "),
    (re.compile(r"\bsur le processeur\b"), "on the CPU"),
    (re.compile(r"\bsur la carte graphique\b"), "on the graphics card"),
    (re.compile(r", voix Estelle\b"), ", French voice Estelle"),
    (re.compile(r"\bhors-ligne\b"), "offline"),
    (re.compile(r"\bWikipédia FR \(cache local\)"), "French Wikipedia (local cache)"),
    (re.compile(r"[\u202f\u00a0 ]+([?!:;])"), r"\1"),                          # espace avant ? ! : ; à la française
]
FRANCAIS = re.compile(r"\b(?:le|la|les|de|des|du|un|une|et|à|au|aux|en|je|tu|ta|ton|tes|mon|ma|mes|sur|pour|par|dans|est|"
                      r"pas|que|qui|avec|ne|plus|ou|sa|ses|ce|cet|cette|il|elle|puis|donc|aussi|encore|sans|mais|très)\b"
                      r"|\b[jndlsc]'|[éèêàùçôîûœ]", re.I)
SCI = re.compile(r"\(([A-Z][a-z]+(?: [a-z][a-z-]+){0,2})\)")
LATIN = re.compile(r"\b([A-Z][a-z]+) ([a-z][a-z-]+)\b")
# une traduction restée en français : ces petits mots n'existent pas en anglais (les lieux-dits en gardent quelques-uns)
NOMBRES = re.compile(r"\b(?:deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|"
                     r"vingts?|trente|quarante|cinquante|soixante|cents?|mille|midi|minuit|demie?|moitié|quart|"
                     r"premier|première|double|triple|dizaine|douzaine|centaine|millier)s?\b", re.I)
NB_EN = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                    "fifteen sixteen seventeen eighteen nineteen twenty".split())}
NB_EN.update(thirty=30, forty=40, fifty=50, sixty=60, seventy=70, eighty=80, ninety=90)
NB_EN_RX = re.compile(r"\b(" + "|".join(NB_EN) + r")\b", re.I)
RESTE_FR = re.compile(r"\b(?:le|la|les|des|du|une|et|est|sont|pas|que|qui|avec|dans|pour|sur|je|tu|ta|ton|mes|tes|ses|"
                      r"au|aux|ou|puis|car|donc|mais)\b|\b(?:[jndlsc]|qu)'", re.I)

SYSTEME = (
    "You translate into English the French texts of « Carnet de terrain », a naturalist field notebook written by an AI "
    "agent that runs on the walker's own computer. Translate faithfully and naturally: same meaning, same facts, same "
    "numbers, nothing added and nothing left out. The agent speaks in the first person (I) and calls the walker you. "
    "Keep exactly as written: scientific names, species names that are already in English, place names, numbers, and the "
    "names of programs and tools (BirdNET, BioCLIP, Whisper, Ministral, Ollama, OpenCV, FLUX, Pocket TTS, iNaturalist). "
    "Glossary: piste = lead; planche = plate; carnet = notebook; promeneur = walker; lieu-dit = place; deuxième avis = "
    "second opinion; recadrage = crop; cadrage serré = tight crop; cadrage large = wide crop; réécoute = second listen; "
    "règle fixe = fixed rule; budget d'outils = tool budget; garde-fou = guardrail; sûr = certain; probable = likely; "
    "à confirmer = to be confirmed; espèce, genre, famille, ordre, classe, règne = species, genus, family, order, class, "
    "kingdom; jetons = tokens; défi = challenge; son chant (of a bird) = its song. Write every number in digits, exactly as in the French text (3 photos, "
    "not three photos), with the same unit (a square of 300 km is a square 300 km wide); a number the French text "
    "spells out in words may stay in words. "
    "Answer with the English translation only: no quotes, no note, no markdown.")


@lru_cache(maxsize=1)
def noms_anglais() -> dict[str, str]:
    """Nom latin (en minuscules) -> nom anglais d'iNaturalist, pour les espèces de France qui en ont un."""
    if not NOMS.exists():
        return {}
    with gzip.open(NOMS, "rt", encoding="utf-8") as f:
        next(f)
        return {sci.lower(): nom for sci, nom in (line.rstrip("\n").split("\t") for line in f if "\t" in line)}


def majuscule(s: str) -> str:
    return s[:1].upper() + s[1:]


def nom(sci: str, cl=None, defaut: str = "") -> str:
    """Le nom anglais d'une espèce (iNaturalist), sinon `defaut`, sinon le nom latin."""
    n = noms_anglais()
    s = (sci or "").lower()
    if cl is not None and s not in n:
        ref = cl.get(sci or "")
        s = ref["sci"].lower() if ref else s  # un ancien nom (BirdNET, BioCLIP) -> le nom actuel
    return majuscule(n.get(s) or defaut or sci or "")


def date(fr: str) -> str:
    """« dimanche 18 mai 2023 » -> « Sunday 18 May 2023 » (et « 1er mai » -> « 1 May »)."""
    t = re.sub(r"\b1er\b", "1", fr)
    for a, b in zip(JOURS, DAYS):
        t = re.sub(rf"\b{a}\b", b, t, flags=re.I)
    for a, b in zip(MOIS, MONTHS):
        t = re.sub(rf"\b{a}\b", b, t, flags=re.I)
    return t


def heure(fr: str) -> str:
    return re.sub(r"\b(\d{1,2}) h (\d{2})\b", r"\1:\2", fr or "")


def duree(fr: str) -> str:
    """« 3 h 05 » de balade -> « 3 h 05 min » (et pas 3:05, qu'on lirait comme une heure)."""
    return re.sub(r"\b(\d+) h (\d{2})\b", r"\1 h \2 min", fr or "")


def chiffres(t: str) -> set[str]:
    return set(re.findall(r"\d+", t.replace(",", "").replace(".", " ")))


def carte(svg: str) -> str:
    """Les mots de la carte (départ, arrivée, retour) ; le reste (lieux-dits, km, N) se lit tel quel."""
    def lib(m):
        t = heure(m[2]).replace("départ", "start").replace("arrivée", "finish").replace("retour", "back")
        return m[1] + t + "</text>"
    svg = re.sub(r'(<text class="depart[^"]*"[^>]*>)(.*?)</text>', lib, svg or "")  # « depart arrivee » aussi
    return svg.replace("© contributeurs OpenStreetMap · tuiles OpenFreeMap", "© OpenStreetMap contributors · OpenFreeMap tiles")


class Traducteur:
    """Traduit un texte du carnet : lexique, noms anglais posés à la place des noms français, chiffres à l'anglaise,
    puis le modèle local pour le reste, relu (mêmes chiffres) ; ce qu'il rate reste en français."""

    def __init__(self, llm=None, noms: dict[str, str] | None = None, cl=None):
        self.llm = llm
        self.cl = cl
        self.noms = dict(noms or {})  # nom français -> nom anglais, ceux du carnet
        self.memo: dict[str, str] = {}
        self.traduits = self.gardes = 0

    def ajoute(self, fr: str, sci: str, defaut: str = ""):
        if fr and fr != sci and fr not in self.noms:
            self.noms[fr] = nom(sci, self.cl, defaut)

    def _paires(self, t: str) -> str:
        """« Lézard des murailles (Podarcis muralis) » -> « Common Wall Lizard (Podarcis muralis) » ; sans nom anglais,
        le nom latin seul (plutôt qu'un nom traduit au hasard par le modèle)."""
        out, i = [], 0
        for m in SCI.finditer(t):
            fr, avant = self.cl.french(m[1]), t[i:m.start()]
            if fr and avant.lower().endswith(fr.lower() + " "):
                debut, en = len(avant) - len(fr) - 1, nom(m[1], self.cl)
                self.noms.setdefault(avant[debut:-1], en)  # ailleurs, le même nom français seul : celui-ci
                out.append(avant[:debut] + (en + " " + m[0] if en.lower() != m[1].lower() else m[1]))
            else:
                out.append(avant + m[0])
            i = m.end()
        return "".join(out) + t[i:]

    def _noms(self, t: str) -> str:
        if self.cl is not None:
            t = self._paires(t)
        for fr in sorted(self.noms, key=len, reverse=True):
            en = self.noms[fr]
            for variante in {fr, fr[:1].lower() + fr[1:], majuscule(fr)}:  # en tête de phrase ou au milieu
                t = re.sub(rf"(?<![\w-]){re.escape(variante)}(?![\w-])", en, t)
        return t

    def prepare(self, t: str) -> str:
        t = self._noms(t)
        for motif, par in AVANT:
            t = motif.sub(par, t)
        for fr, en in CERTITUDES.items():
            t = t.replace(f"« {fr} »", f"“{en}”")
        return t

    def texte(self, fr: str | None, court: bool = False) -> str:
        """court : une étiquette, pas une phrase (pas de point ajouté par le modèle)."""
        if not fr or not fr.strip():
            return fr or ""
        if fr in FIXES:
            return FIXES[fr]
        if fr in self.memo:
            return self.memo[fr]
        t = self.prepare(fr)
        if FRANCAIS.search(self._sans_noms(t)):
            t = self._modele(t, court) or fr  # refusée deux fois : la phrase d'origine, toute en français
        self.memo[fr] = t
        return t

    def _sans_noms(self, t: str) -> str:
        """Ce qui reste à traduire une fois retirés les noms d'espèces (anglais ou latins) et les lieux-dits connus."""
        for en in sorted(set(self.noms.values()), key=len, reverse=True):
            t = t.replace(en, " ")
        return SCI.sub(" ", t)

    def _modele(self, t: str, court: bool) -> str:
        if self.llm is None or self.llm.kind == "none":
            self.gardes += 1
            return ""
        demande = ("Translate this short label into English:\n\n" if court else "Translate into English:\n\n") + t
        n = max(60, int(len(t) / 1.8))  # assez de jetons pour la phrase, pas assez pour un commentaire
        for relance in ("", "\n\n(Answer in English only.)"):  # un deuxième essai si le premier est refusé
            out = self._propre(self.llm.chat(SYSTEME, demande + relance, max_tokens=n, temperature=0), t, court)
            if self.fidele(t, out):
                self.traduits += 1
                return out
        self.gardes += 1  # un chiffre ou un nom latin perdu, inventé, ou pas traduit : la phrase reste en français
        return ""

    @staticmethod
    def _propre(out: str, t: str, court: bool) -> str:
        out = re.sub(r"[*_#`]+", "", out or "").strip()
        out = re.sub(r"^(?:english|translation|traduction)\s*:\s*", "", out, flags=re.I).strip()
        if len(out) > 1 and out[0] in "«\"“" and out[-1] in "»\"”" and t[:1] not in "«\"“":  # guillemets ajoutés autour
            out = out[1:-1].strip()
        if court and not t.rstrip().endswith((".", "!", "?")):
            out = out.rstrip(".")
        return out

    def latins(self, t: str) -> set[str]:
        """Les noms latins (genre connu de la liste des espèces) cités dans un texte."""
        if self.cl is None:
            return set(SCI.findall(t))
        return {m[0] for m in LATIN.finditer(t) if self.cl.has_genus(m[1])}

    def fidele(self, t: str, out: str) -> bool:
        """Une traduction acceptable : mêmes chiffres, mêmes noms latins (ni perdus, ni inventés), vraiment en anglais."""
        if not out or out == t or len(out) > 3 * len(t) + 40 or self.latins(out) != self.latins(t):
            return False
        avant = chiffres(t)
        apres = chiffres(out) | {str(NB_EN[w.lower()]) for w in NB_EN_RX.findall(out)}  # « three photos » = « 3 photos »
        if not avant <= apres or (apres - avant and not NOMBRES.search(t)):  # « midi treize » peut devenir « 12:13 »
            return False
        mots = len(re.findall(r"[^\W\d_]+", out))
        return len(RESTE_FR.findall(out)) <= max(1, mots // 10)

    # --- le journal de l'agent -------------------------------------------------------------------------------
    def detail(self, fr: str | None) -> str:
        """Le détail d'une étape : d'après ses phrases types (carnet/agent.py, questions.py, collection.py, voix.py)
        quand il en suit une, morceau par morceau ; sinon par le modèle, relu."""
        if not fr or not fr.strip():
            return fr or ""
        p = re.sub(r" \((\d+) à confirmer, pas encore comptées?\)", r" (\1 to be confirmed, not counted yet)", self.prepare(fr))
        en = _journal(p)
        if en is None and "; " in p:
            morceaux = [_journal(x) for x in p.split("; ")]
            if all(m is not None for m in morceaux):
                en = "; ".join(morceaux)
        return en if en is not None else self.texte(fr)

    def titre(self, fr: str) -> str:
        if fr in TITRES:
            return TITRES[fr]
        qui, sep, verbe = fr.rpartition(" · ")  # « Lézard des murailles ? (12 h 12) · je conclus »
        if sep and verbe in VERBES:
            return f"{self.prepare(qui)} · {VERBES[verbe]}"
        return self.texte(fr, court=True)

    def issue(self, fr: str) -> str:
        if fr in FIXES:
            return FIXES[fr]
        m = re.fullmatch(r"(arrêt|remonté) (à l'|au |à la )(\w+)", fr or "")
        if m:
            rang = RANGS.get(m[3], m[3])
            return f"stopped at {rang}" if m[1] == "arrêt" else f"moved up to {rang}"
        return self.texte(fr, court=True)

    def taxon(self, fr: str) -> str:
        t = fr or ""
        for a, b in AU.items():
            t = re.sub(rf"^{a} : ", f"{b}: ", t)
        return self.texte(t, court=True) if t else t


def _deja(fr: str) -> str:
    m = re.fullmatch(r"Dans ta collection depuis le (.+?)(?: \((.+)\))? · (\d+)e rencontre", fr or "")
    if not m:
        return ""
    n = int(m[3])
    suffixe = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"In your collection since {date(m[1])}" + (f" ({m[2]})" if m[2] else "") + f" · {n}{suffixe} encounter"


def _n(n, un: str, plusieurs: str | None = None) -> str:
    n = int(n)
    return f"{n} {un if n == 1 else (plusieurs or un + 's')}"


def _mois(fr: str) -> str:
    return dict(zip(MOIS, MONTHS)).get(fr, fr)


# les détails du journal, déjà préparés (heures, nombres, noms anglais, « ; » sans espace avant)
JOURNAL = [
    (r"(\d+) photos, (\d+) enregistrements, de (\S+) à (\S+), (?:trace GPS du téléphone \((\d+) points\)|position GPS lue dans les photos)",
     lambda m: f"{_n(m[1], 'photo')}, {_n(m[2], 'recording')}, from {m[3]} to {m[4]}, "
               + (f"phone GPS track ({m[5]} points)" if m[5] else "GPS position read from the photos")),
    (r"([\d,]+) espèces connues, offline", lambda m: f"{m[1]} known species, offline"),
    (r"(\d+) espèces d'oiseaux reconnues au chant: ?([^;]*)",
     lambda m: f"{_n(m[1], 'bird species', 'bird species')} recognised by their song" + (f": {m[2]}" if m[2] else "")),
    (r"(\d+) photos analysées parmi 950,000 espèces du vivant", lambda m: f"{_n(m[1], 'photo')} analysed among 950,000 living species"),
    (r"(\d+) propositions écartées car absentes de France \(ex\.: ?(.*?)\); je favorise les espèces souvent vues dans la "
     r"région en (\w+)(?:; genre renommé reconnu: ([^;]*))?",
     lambda m: f"{_n(m[1], 'suggestion')} set aside as absent from France" + (f" (e.g. {m[2]})" if m[2] else "")
               + f"; I favour species often seen in the region in {_mois(m[3])}" + (f"; renamed genus recognised: {m[4]}" if m[4] else "")),
    (r"(\d+) photo\(s\) nommée\(s\) à l'espèce; pour les (\d+) autre\(s\), l'espèce n'atteint pas 70%: je m'arrête au genre, "
     r"à la famille ou plus haut, et je garde l'espèce comme piste",
     lambda m: f"{_n(m[1], 'photo')} named to species; for the other {'one' if m[2] == '1' else m[2]}, the species does not reach 70%: I stop at genus, "
               "family or higher, and keep the species as a lead"),
    (r"(\d+) photo\(s\) et (\d+) chant\(s\) pas sûrs: pour chacun, (.+?) choisit ses outils, (\d+) au plus, puis conclut; "
     r"mes mesures bornent ce qu'il peut affirmer",
     lambda m: f"{_n(m[1], 'uncertain photo')} and {_n(m[2], 'uncertain song')}: for each one, {m[3]} chooses its tools, "
               f"{m[4]} at most, then concludes; my measurements limit what it can claim"),
    (r"itinéraire (suivi par le GPS du téléphone|reconstitué sur les sentiers): ([\d.]+) km",
     lambda m: ("route followed by the phone's GPS" if m[1].startswith("suivi") else "route rebuilt along the paths") + f": {m[2]} km"),
    (r"(\d+) aquarelles d'après tes photos, (\d+) portraits d'oiseaux, (\d+) sonogrammes à l'encre",
     lambda m: f"{_n(m[1], 'watercolour')} from your photos, {_n(m[2], 'bird portrait')}, {_n(m[3], 'ink sonogram')}"),
    (r"BioCLIP relit chaque aquarelle: (\d+) sur (\d+) gardées", lambda m: f"BioCLIP rereads each watercolour: {m[1]} of {m[2]} kept"),
    (r"(\d+) fiches trouvées sur (\d+)", lambda m: f"{_n(m[1], 'encyclopedia entry', 'encyclopedia entries')} found out of {m[2]}"),
    (r"(\d+) textes rédigés à partir des seuls faits(?:, (\d+) jetons générés en (\d+) s)?(?: \((\d+) jetons/s en génération pure\))?"
     r"(?: \((\d+) textes repris du cache d'une exécution précédente\))?",
     lambda m: f"{_n(m[1], 'text')} written from the facts alone" + (f", {m[2]} tokens generated in {m[3]} s" if m[2] else "")
               + (f" ({m[4]} tokens/s of pure generation)" if m[4] else "")
               + (f" ({_n(m[5], 'text')} reused from the cache of an earlier run)" if m[5] else "")),
    (r"(\d+) phrase\(s\) retirée\(s\) car elles citaient un chiffre absent des faits et des fiches",
     lambda m: f"{_n(m[1], 'sentence')} removed because they quoted a number absent from the facts and the encyclopedia entries"),
    # questions.py
    (r"(\d+) identification\(s\) confirmée\(s\) par toi", lambda m: f"{_n(m[1], 'identification')} confirmed by you"),
    (r"corrigé par toi: ([^;]+)", lambda m: f"corrected by you: {m[1]}"),
    (r"chant\(s\) écarté\(s\) à ta demande: ([^;]+)", lambda m: f"song(s) set aside at your request: {m[1]}"),
    (r"(\d+) réponse\(s\) reprise\(s\) de ma mémoire, sans te reposer la question",
     lambda m: f"{_n(m[1], 'answer')} taken from my memory, without asking you again"),
    (r"appliqué ce que tu m'as appris sur une autre photo, en le gardant probable: ([^;]+)",
     lambda m: f"applied what you taught me to another photo, keeping it as likely: {m[1]}"),
    (r"(\d+) doute\(s\) gardé\(s\) dans le carnet( \(mode sans questions\))?",
     lambda m: f"{_n(m[1], 'doubt')} kept in the notebook" + (" (no-questions mode)" if m[2] else "")),
    (r"aucun doute: rien à te demander", lambda m: "no doubt: nothing to ask you"),
    # collection.py
    (r"premier carnet de ta collection: (\d+) espèces? pour commencer( \(.*\))?",
     lambda m: f"first notebook of your collection: {_n(m[1], 'species', 'species')} to begin with{m[2] or ''}"),
    (r"(\d+) espèces? jamais rencontrées? avant: ([^;]+)", lambda m: f"{_n(m[1], 'species', 'species')} never met before: {m[2]}"),
    (r"premier chant enregistré pour ([^;]+)", lambda m: f"first song recorded for {m[1]}"),
    (r"première photo pour ([^;]+)", lambda m: f"first photo for {m[1]}"),
    (r"(\d+) retrouvailles?: ([^;]+)", lambda m: f"{m[1]} met again: {m[2]}"),
    (r"ta collection compte maintenant (\d+) espèces? en (\d+) balades?",
     lambda m: f"your collection now holds {_n(m[1], 'species', 'species')} from {_n(m[2], 'walk')}"),
    # preparation.py (« Attendu, vu »)
    (r"sur (\d+) espèces attendues, (\d+) vues? ou entendues?", lambda m: f"of {m[1]} expected species, {m[2]} seen or heard"),
    (r"(\d+) paris? tenus? sur (\d+)", lambda m: f"{_n(m[1], 'bet')} won out of {m[2]}"),
    (r"(\d+) surprises?: ([^;]+)", lambda m: f"{_n(m[1], 'surprise')}: {m[2]}"),
    # savais.py (« Le savais-tu ? »)
    (r"(\d+) anecdotes? pour (\d+) espèces?", lambda m: f"{_n(m[1], 'anecdote')} for {_n(m[2], 'species', 'species')}"),
    (r"(\d+) redites? par (.+?) puis relues? contre la source",
     lambda m: f"{m[1]} reworded by {m[2]}, then checked against the source"),
    (r"(\d+) reformulations? refusées?: la phrase source citée telle quelle",
     lambda m: f"{_n(m[1], 'rewording')} refused: the source sentence quoted as it is"),
    (r"(\d+) citées? telles? quelles?, sans modèle", lambda m: f"{m[1]} quoted as they are, without a model"),
    (r"(\d+) sans anecdote sûre", lambda m: f"{m[1]} without a reliable anecdote"),
    (r"(\d+) sans article", lambda m: f"{m[1]} without an article"),
    (r"reformulation refusée: ([^;]+)", lambda m: "rewording refused: " + _refus(m[1])),
    (r"je cite la phrase de l'article telle quelle", lambda m: "I quote the article's sentence as it is"),
    (r"pas d'anecdote pour cette espèce", lambda m: "no anecdote for this species"),
    # voix.py
    (r"(\d+) passages, (\d+) min d'écoute", lambda m: f"{m[1]} passages, {m[2]} min of listening"),
    (r"Whisper réécoute chaque phrase \(fidélité ([\d.]+)\), (\d+) relues? pour mieux les dire",
     lambda m: f"Whisper listens again to each sentence (fidelity {m[1]}), {m[2]} said again to sound right"),
    (r"encore incertains?: ([^;]+)", lambda m: f"still uncertain: {m[1]}"),
]
JOURNAL = [(re.compile(rx), f) for rx, f in JOURNAL]

# pourquoi une anecdote redite est refusée (carnet/savais.py) ; ce que la relecture du modèle a vu reste à traduire
REFUS = {"vide": "empty", "trop longue": "too long", "un chiffre absent de la source": "a number missing from the source",
         "un nombre absent de la source": "a number missing from the source",
         "un nom propre absent de la source": "a proper noun missing from the source",
         "ma relecture y voit un ajout": "my second reading finds something added"}
_traducteur_refus: list = []  # le Traducteur en cours (traduire()), pour ce que la relecture du modèle a écrit


def _refus(fr: str) -> str:
    m = re.fullmatch(r"(.+?)(?: \((.+)\))?", fr)
    debut, detail = m[1], m[2]
    if debut == "des mots absents de la source":
        return f"words missing from the source ({detail})"
    if debut == "une réserve de la source a disparu":
        return f"a reservation of the source was dropped ({detail})"
    en = REFUS.get(debut)
    if en is None:
        return fr
    if detail and _traducteur_refus:
        detail = _traducteur_refus[-1].texte(detail, court=True)
    return en + (f" ({detail})" if detail else "")


# les titres de section d'un article de Wikipédia, d'où vient une anecdote (« Le savais-tu ? »)
SECTIONS = {"comportement": "Behaviour", "comportement social": "Social behaviour", "alimentation": "Diet",
            "régime alimentaire": "Diet", "reproduction": "Breeding", "nidification": "Nesting", "chant": "Song",
            "chant et cris": "Song and calls", "vocalisations": "Vocalisations", "migration": "Migration",
            "étymologie": "Etymology", "ornithonymie": "Name", "dénomination": "Name", "noms vernaculaires": "Common names",
            "description": "Description", "morphologie": "Morphology", "écologie": "Ecology", "biologie": "Biology",
            "habitat": "Habitat", "répartition": "Range", "répartition et habitat": "Range and habitat", "culture": "Culture",
            "folklore": "Folklore", "symbolique": "Symbolism", "mythologie": "Mythology", "histoire": "History",
            "utilisation": "Uses", "utilisations": "Uses", "usages": "Uses", "toxicité": "Toxicity",
            "comestibilité": "Edibility", "parasites": "Parasites", "prédateurs": "Predators", "longévité": "Lifespan",
            "statut et protection": "Status and protection", "protection": "Protection", "menaces": "Threats",
            "étymologie et histoire": "Etymology and history", "dans la culture": "In culture"}


def section(fr: str, T: "Traducteur") -> str:
    return SECTIONS.get((fr or "").lower()) or (T.texte(fr, court=True) if fr else "")


def _journal(p: str) -> str | None:
    for rx, f in JOURNAL:
        m = rx.fullmatch(p)
        if m:
            return f(m)
    return None


def _ou(fr: str) -> str:
    m = re.fullmatch(r"à moins de (\d+) km", fr)
    return f"within {m[1]} km" if m else "in the region" if fr == "dans la région" else fr


def rarete(r: str) -> str:
    """« seulement 3 observations à moins de 5 km à cette saison » (carnet/preparation.py), en anglais ; tel quel sinon."""
    nb = r"(\d[\d\u202f\u00a0 ]*)"
    x = (re.fullmatch(r"aucune observation (.+) à cette saison avant ta balade", r)
         or re.fullmatch(rf"seulement {nb} observations? (.+) à cette saison", r)
         or re.fullmatch(rf"{nb} observations (.+) à cette saison, pas assez pour ma liste", r))
    if not x:
        return r
    n = re.sub(r"[\u202f\u00a0 ]", ",", x[1]) if x.re.groups == 2 else ""
    return (f"no observation {_ou(x[1])} in this season before your walk" if not n else
            f"only {n} observation{'s' * (n != '1')} {_ou(x[2])} in this season" if r.startswith("seulement") else
            f"{n} observations {_ou(x[2])} in this season, not enough for my list")


def _attendu(a: dict, noms_planches: dict, cl) -> dict:
    """La comparaison « Attendu, vu » en anglais : noms des planches, noms anglais des paris, période, rareté."""
    a = copy.deepcopy(a)
    for k in ("vues", "surprises"):
        for o in a.get(k, []):
            o["fr"] = noms_planches.get(o.get("n")) or nom(o.get("sci", ""), cl)
    for k in ("paris", "manquees"):  # ici « n » compte les observations, ce n'est pas un numéro de planche
        for o in a.get(k, []):
            o["fr"] = nom(o.get("sci", ""), cl)
    mois = dict(zip(MOIS, MONTHS))
    m = re.fullmatch(r"(à moins de \d+ km|dans la région \(zone d'environ (\d+) km\)), (?:de |d')(\w+) à (\w+)", a.get("source", ""))
    if m:
        ou = f"in the region (an area of about {m[2]} km)" if m[2] else _ou(m[1])
        a["source"] = f"{ou}, from {mois.get(m[3], m[3])} to {mois.get(m[4], m[4])}"
    for o in a.get("surprises", []):
        o["rarete"] = rarete(o.get("rarete", ""))
    for k in ("date_fr", "creee_fr"):
        if a.get(k):
            a[k] = date(a[k])
    return a


def _meme_endroit(fr: str, cl, T: "Traducteur") -> str:
    """« Au même endroit le 7 octobre 2023 : Amanite tue-mouches, à 80 m d'ici » (carnet/saisons.py), en anglais."""
    m = re.fullmatch(r"Au même endroit le (.+?) : (.+?)(?: \((espèce|genre|famille|ordre|classe|règne)\))?(?:, à (\d+) m d'ici)?", fr)
    if not m:
        return T.texte(fr, court=True)
    qui = m[2]
    if qui in T.noms:
        qui = T.noms[qui]
    elif qui in GROUPES:
        qui = GROUPES[qui]
    elif cl is not None:  # une espèce de l'autre balade : son nom anglais, par son nom latin
        if not hasattr(cl, "_par_nom"):
            cl._par_nom = {v["fr"].lower(): v["sci"] for v in cl.species.values() if v.get("fr")}
        sci = cl._par_nom.get(qui.lower())
        qui = nom(sci, cl, qui) if sci else qui
    return (f"Same spot on {date(m[1])}: {qui}" + (f" ({RANGS[m[3]]})" if m[3] else "")
            + (f", {m[4]} m from here" if m[4] else ""))


# --- les espèces à protéger (carnet/statuts.py) : refaites en anglais à partir des mêmes données, sans le modèle ------
TAMPONS = {"Espèce menacée": "Threatened species", "Disparue de la région ?": "Gone from the region?",
           "Espèce sensible": "Sensitive species", "Espèce protégée": "Protected species", "Quasi menacée": "Near threatened",
           "Intérêt européen": "Of European interest", "À ménager": "Handle with care",
           "Menacée dans la région": "Threatened in the region"}
LR = {"CR": "critically endangered", "CR*": "critically endangered (possibly already extinct)", "EN": "endangered",
      "VU": "vulnerable", "NT": "near threatened", "RE": "regionally extinct", "RE?": "possibly regionally extinct"}
LR_SENS = {"CR": "its risk of extinction is extremely high", "CR*": "its risk of extinction is extremely high",
           "EN": "its risk of extinction is very high", "VU": "its risk of extinction is high",
           "NT": "it is close to the threshold of threatened species",
           "RE": "it was thought to be gone from the region: your sighting may be precious",
           "RE?": "it was thought to be possibly gone from the region: your sighting may be precious"}
OISEAUX = {"nicheurs": "breeding birds", "hivernants": "wintering birds", "de passage": "migrating birds"}
INTERDIT = {
    "plante": "the law forbids picking, cutting, uprooting or destroying it, and transporting or selling it",
    "NV2": "the law forbids destroying it, and gathering it needs a permit",
    "NO3": "the law forbids killing, catching or deliberately disturbing it, touching its eggs and nest, and destroying "
           "the places where it nests and rests",
    "NO4": "the law forbids killing, catching or deliberately disturbing it, and touching its eggs and nest",
    "FRAR2": "the law forbids killing, catching or deliberately disturbing it, transporting it, and destroying the places "
             "where it breeds and rests",
    "FRAR3": "the law forbids killing, catching or taking it away, and transporting or selling it",
    "FRAR4": "the law forbids mutilating, stuffing or selling it",
    "NI2": "the law forbids killing, catching or deliberately disturbing it, touching its eggs, larvae and pupae, and "
           "destroying the places where it breeds",
    "NI3": "the law forbids killing, catching or deliberately disturbing it, and touching its eggs, larvae and pupae",
    "NM2": "the law forbids killing, catching or deliberately disturbing it, and destroying the places where it breeds "
           "and rests",
    "animal": "the law forbids killing, catching or deliberately disturbing it",
}
LOI = "Breaking this protection is an offence under French law (Environment Code, article L. 415-3)."
COMME = {"Aves": "most wild birds", "Amphibia": "almost all amphibians", "Reptilia": "almost all reptiles"}
INFO = {"oiseau": "watch it without disturbing it, and leave its nest and eggs alone.",
        "amphibien": "watch it without picking it up.", "reptile": "watch it without catching it.",
        "autre": "watch it without disturbing it."}
# chaque conseil de statuts.py (CONSEILS, SAISON, FAIRE_..., EVITER_...), mot pour mot (les tests vérifient qu'il n'en manque pas)
A_FAIRE = {
    "Observe-le aux jumelles, de loin, et éloigne-toi s'il s'agite ou lance des cris d'alarme.":
        "Watch it through binoculars, from a distance, and move away if it gets restless or gives alarm calls.",
    "T'approcher de son nid ou d'un oisillon, même pour une photo.": "Going near its nest or a chick, even for a photo.",
    "Lui repasser son chant au téléphone pour le faire venir : la repasse le dérange.":
        "Playing its song on your phone to call it in: playback disturbs it.",
    "Photographie-la sans la toucher, et reste sur le sentier pour ne pas piétiner les pieds voisins.":
        "Photograph it without touching it, and stay on the path so as not to trample the plants nearby.",
    "La cueillir, même une seule fleur, l'arracher ou la déterrer pour un jardin.":
        "Picking it, even a single flower, pulling it up or digging it up for a garden.",
    "Photographie-le sur place, sans le cueillir.": "Photograph it where it grows, without picking it.",
    "Le ramasser ou piétiner l'endroit où il pousse.": "Picking it or trampling the spot where it grows.",
    "Observe-le sans le prendre en main : sa peau est fragile.": "Watch it without picking it up: its skin is fragile.",
    "Le porter d'une mare à une autre : on transporte aussi des maladies mortelles pour les amphibiens.":
        "Carrying it from one pond to another: you would carry diseases that kill amphibians too.",
    "Retourner pierres et souches sans les remettre en place : ce sont ses abris.":
        "Turning over stones and logs without putting them back: they are its shelters.",
    "Observe-le de loin : il s'enfuira de lui-même.": "Watch it from a distance: it will move off by itself.",
    "Le capturer ou le déplacer.": "Catching it or moving it.",
    "Observe-le de loin et en silence, sans le suivre.": "Watch it from a distance and in silence, without following it.",
    "Le nourrir ou le toucher, ou approcher un jeune seul : sa mère n'est sans doute pas loin.":
        "Feeding or touching it, or going near a young one on its own: its mother is probably not far away.",
    "Observe-la sans la toucher ; si tu en trouves une au sol, appelle un centre de soins de la faune sauvage.":
        "Watch it without touching it; if you find one on the ground, call a wildlife rescue centre.",
    "La prendre à mains nues.": "Picking it up with bare hands.",
    "Entrer dans une grotte ou une cave où elles hibernent, de novembre à mars.":
        "Going into a cave or cellar where bats hibernate, from November to March.",
    "Photographie-le posé, sans le capturer.": "Photograph it at rest, without catching it.",
    "Le capturer, même pour le relâcher.": "Catching it, even to let it go.",
    "Arracher ou piétiner les plantes où il pond.": "Pulling up or trampling the plants it lays its eggs on.",
    "Observe-le sur place, sans le déranger.": "Watch it where it is, without disturbing it.",
    "Le prélever ou le déplacer.": "Taking it away or moving it.",
    "C'est la saison des nids : reste sur le sentier, et passe ton chemin s'il revient sans cesse au même buisson.":
        "It is nesting season: stay on the path, and walk on if it keeps coming back to the same bush.",
    "C'est la saison des pontes : ne marche pas dans les mares ni sur leurs bords.":
        "It is spawning season: do not walk in ponds or on their banks.",
    "C'est la saison de l'hibernation : chaque réveil lui coûte des réserves qu'elle ne retrouvera pas.":
        "It is hibernation season: each time it wakes up, it burns reserves it cannot replace.",
    "Signale-la à un atlas ou à une association naturaliste (bouton « Partager avec la science ») : chaque donnée compte "
    "pour une espèce menacée.": "Report it to an atlas or a naturalist society (the “Share with science” button): every "
                                "record counts for a threatened species.",
    "Garde sa position pour toi : je l'ai floutée dans la copie à envoyer et dans l'export pour la science.":
        "Keep its location to yourself: I blurred it in the copy to send and in the export for science.",
    "Publier sa position exacte en ligne : une espèce rare peut être pillée par des collectionneurs ou dérangée par "
    "l'afflux de curieux.": "Posting its exact location online: a rare species can be plundered by collectors or "
                            "disturbed by crowds of onlookers.",
    "Fais d'abord confirmer l'identification (une photo plus nette, un deuxième avis) ; d'ici là, fais comme si.":
        "Get the identification confirmed first (a sharper photo, a second opinion); until then, act as if it were.",
}


def _zone(z: str, de: bool = False) -> str:
    """« in Provence-Alpes-Côte d'Azur », « of France », « in this department (Jura) »."""
    from . import statuts
    nom_ = statuts.nom_zone(z)
    if statuts.est_departement(z):
        return f"{'of' if de else 'in'} this department ({nom_})"
    return f"{'of' if de else 'in'} {nom_}"


def _arrete(court: str) -> str:
    """« arrêté du 1er mars 2019 » -> « order of 1 March 2019 » (le titre complet d'un texte reste tel quel)."""
    m = re.fullmatch(r"arrêté du (\d+)(?:er)? (\w+) (\d{4})", court or "")
    return f"order of {m[1]} {dict(zip(MOIS, MONTHS)).get(m[2], m[2])} {m[3]}" if m else court


def _lr(r: dict) -> str:
    qui = OISEAUX.get(r.get("oiseaux"), "") + " " if r.get("oiseaux") else ""
    return f"{LR[r['categorie']]} on the red list of {qui}{_zone(r['zone'], de=True)}"


def _europe(e: list) -> str:
    return {"DH": "Habitats Directive", "DO": "Birds Directive"}[e[0]] + f", Annex {e[1]}"


def statut(s: dict | None) -> dict | None:
    """L'alerte d'une planche en anglais : la même structure que statuts.statut(), les phrases refaites d'après les
    données (mêmes choix que statuts.phrases), les conseils d'après le lexique A_FAIRE."""
    if not s:
        return s
    from . import statuts
    x = copy.deepcopy(s)
    fam = s["famille"]
    sens = []
    for p in [p for p in s["protections"] if p["type"] in ("PN", "PR")][:2]:
        art = f", article {p['article']}" if p["article"] else ""
        sens.append({"texte": f"Protected {_zone(p['zone'])}" + (f": {INTERDIT[p['interdit']]}." if p["interdit"] else "."),
                     "source": _arrete(p["court"]) + art, "url": p["url"]})
    for p in [p for p in s["protections"] if p["type"] == "PD"][:1]:
        sens.append({"texte": f"Picking it is regulated {_zone(p['zone'])}.", "source": _arrete(p["court"]), "url": p["url"]})
    for r in s["listes"]:
        sens.append({"texte": f"{majuscule(_lr(r))}: {LR_SENS[r['categorie']]}.", "source": f"IUCN, {r['annee']}",
                     "url": r["url"]})
    if s["europe"]:
        sens.append({"texte": "Of European interest (" + ", ".join(_europe(e) for e in s["europe"]) + "): Europe asks for "
                     "the places where it lives to be protected.", "source": "", "url": ""})
    if s["pna"]:
        sens.append({"texte": "A national action plan is under way to save it.", "source": "", "url": ""})
    if s["sinp"]:
        sens.append({"texte": f"On the list of sensitive species {' and '.join(_zone(z, de=True) for z in s['sinp'])}: its "
                     "precise location is not made public.", "source": "SINP", "url": ""})
    x["sens"] = sens
    x["faire"] = [A_FAIRE.get(t, t) for t in s.get("faire", [])]
    x["eviter"] = [A_FAIRE.get(t, t) for t in s.get("eviter", [])]
    prot = [p for p in s["protections"] if p["type"] in ("PN", "PR")]
    x["loi"] = LOI if s.get("loi") else ""
    if prot:
        comme = f", like {COMME[s['groupe']]}" if s["groupe"] in COMME else ""
        x["info"] = {"texte": f"Protected {_zone(prot[0]['zone'])}{comme}: {INFO.get(fam, INFO['autre'])}",
                     "source": _arrete(prot[0]["court"]), "url": prot[0]["url"]}
    x["tampon"] = TAMPONS.get(s.get("tampon", ""), s.get("tampon", ""))
    menace = sorted(s["listes"], key=lambda r: (statuts.ORDRE.index(r["categorie"]), r["zone"] != "FR"))
    if menace:
        t = _lr(menace[0])
    elif prot:
        t = "protected " + _zone(prot[0]["zone"])
    elif s["europe"]:
        t = "of European interest (" + ", ".join(_europe(e) for e in s["europe"]) + ")"
    elif s["sinp"]:
        t = "on the list of sensitive species " + _zone(s["sinp"][0], de=True)
    elif s["pna"]:
        t = "under a national action plan"
    else:
        t = "picking regulated " + _zone(next((p["zone"] for p in s["protections"] if p["type"] == "PD"), "FR"))
    x["resume"] = majuscule(t)
    return x


def _bilan(b: dict | None, entries: list[dict]) -> str:
    """Le détail de l'étape « Je vérifie les espèces protégées » (statuts.bilan), en anglais, avec les noms anglais."""
    b = b or {}
    if not b.get("departement"):
        return "walk outside mainland France: French protections and red lists do not apply there"
    par_n = {e["n"]: e for e in entries}

    def nom_(n):
        s = par_n[n].get("statut") or {}
        return f"{par_n[n]['fr']} ({s.get('tampon', '').lower()}{', to be confirmed' if s.get('si') else ''})"
    a, t, i = (b.get(k, []) for k in ("alertes", "attention", "info"))
    if not (a or t or i):
        return "no protected or threatened species in this notebook"
    morceaux = []
    if a:
        morceaux.append(f"{len(a)} to protect: " + ", ".join(nom_(n) for n in a))
    if t:
        morceaux.append(f"{len(t)} to handle with care: " + ", ".join(par_n[n]["fr"] for n in t))
    if i:
        morceaux.append(f"{len(i)} other{'s' * (len(i) > 1)} protected by law, like almost all of their group")
    fin = f"; I blur the location of {_n(len(a), 'species', 'species')} in what is shared" if a else ""
    return "; ".join(morceaux) + fin


REGNES = {"une plante": "a plant", "un animal": "an animal", "un champignon": "a fungus"}
CONSEILS = {"une photo plus proche, sous un autre angle (feuilles, revers des ailes)":
            "a closer photo, from another angle (leaves, underside of the wings)",
            "un enregistrement plus long, téléphone immobile": "a longer recording, with the phone held still"}


def _liste(noms: list[str], et: str = "and") -> str:
    return f"{', '.join(noms[:-1])} {et} {noms[-1]}" if len(noms) > 1 else "".join(noms)


def doute(e: dict, cl, T: "Traducteur") -> str:
    """Le doute d'une planche (phrase type de agent.py), refait en anglais à partir des données de la planche :
    les noms anglais des pistes, sans passer par le modèle."""
    fr = e.get("doute", "")
    if not fr.startswith(("Je m'arrête", "À confirmer : ", "Probable : ")):
        return T.texte(fr)

    def piste(a, latin=True):
        n = nom(a, cl)
        return a if n.lower() == a.lower() else (f"{n} ({a})" if latin else n)

    if e.get("piste") and fr.startswith("Je m'arrête"):
        alts = [piste(a) for a in e.get("alternatives") or [] if a != e["piste"]][:2]
        t = (f"I stop at {RANGS.get(e['rank'], e['rank'])} level: the species is not certain. Most likely "
             f"{piste(e['piste'])}" + (f", possibly {_liste(alts, 'or')}" if alts else "") + ".")
        if e.get("autre_regne"):
            t += f" A second opinion sees {REGNES.get(e['autre_regne']) or T.texte(e['autre_regne'], court=True)} instead."
        return t
    debut = "To be confirmed: " if fr.startswith("À confirmer") else "Likely: "
    alts = [piste(a, latin=False) for a in (e.get("alternatives") or [])[:2] if a != e.get("sci")]
    m = re.search(r"qu'à (\d+) %", fr)
    if "ce pourrait aussi être" in fr and alts:
        return debut + f"it could also be {_liste(alts, 'or')}."
    if m and "BirdNET" in fr:
        return debut + f"BirdNET is only {m[1]}% sure."
    if "la photo ne suffit pas" in fr:
        return debut + "the photo is not enough to decide."
    return T.texte(fr)


def mot(fr: str, incertains: list[str], T: "Traducteur") -> str:
    """Le mot du carnet : la liste des doutes et les conseils (phrases types) refaits en anglais, puis le défi
    (écrit par le modèle) traduit."""
    m = re.match(r"Restent à confirmer : .*?\. La prochaine fois, essaie (.+?)\.(?=\s|$)\s*", fr or "", re.S)
    if not m or not incertains:
        return T.texte(fr or "")
    conseils = [CONSEILS.get(x, x) for x in m[1].split(" et ")]
    if any(x not in CONSEILS.values() for x in conseils):
        return T.texte(fr)
    t = f"Still to be confirmed: {_liste(incertains)}. Next time, try {_liste(conseils)}."
    reste = fr[m.end():].strip()
    return f"{t} {T.texte(reste)}" if reste else t


def traduire(c: dict, llm_spec: str = "none", cache_dir: str | pathlib.Path | None = None, cl=None) -> dict:
    """La version anglaise de `c`, à ranger dans c["en"] : mêmes images, chants et chiffres ; textes en anglais.
    Ajoute au journal (des deux langues) l'étape de la traduction."""
    from . import checklist, evenements
    from .llm import LLM
    t0 = time.time()
    if c.get("journal"):  # traduit une deuxième fois (après la voix, dans l'appli) : une seule étape au journal
        c["journal"] = [s for s in c["journal"] if s.get("title") != "Je traduis le carnet en anglais"]
    cl = cl or checklist.load()
    llm = LLM(llm_spec, cache_dir) if llm_spec and llm_spec != "none" else None
    T = Traducteur(llm, cl=cl)

    # les noms des espèces du carnet, avant toute phrase : chaque planche, chaque piste, chaque dossier d'enquête
    noms_planches = {}
    for e in c["entries"]:
        if e["rank"] == "espèce":
            x = nom(e["sci"], cl, (e.get("bird") or {}).get("en", "") or e["sci"])
        elif e["rank"] == "genre":  # comme en français : le nom commun de sa meilleure piste, réduit au genre (Violet)
            piste = nom(e["piste"], cl) if e.get("piste") else ""
            x = majuscule(piste.split()[-1]) if piste and piste.lower() != e["piste"].lower() else e["sci"]
        else:  # famille, ordre... : le groupe (Insecte, Plante)
            x = GROUPES.get(e["fr"], e["fr"])
        noms_planches[e["n"]] = x
        if e["rank"] in ("espèce", "genre") and e["fr"] != e["sci"]:
            T.noms.setdefault(e["fr"], x)
        for a in [e.get("piste")] + list(e.get("alternatives") or []):
            if a:
                T.ajoute(majuscule(cl.french(a)), a)
    for s in c.get("journal", []):
        o = s.get("obs") or {}
        if o.get("nom") and o.get("sci"):
            T.ajoute(o["nom"], o["sci"])
    # puis ceux que l'agent écrit « nom (Nom latin) » : ensuite, le même nom seul (dans un résumé d'enquête) suit
    for t in [s.get("detail", "") for s in c.get("journal", [])] + [e.get("doute", "") for e in c["entries"]]:
        T.prepare(t)

    en = {k: v for k, v in c.items() if k not in ("en", "voix", "voix_min")}
    en["langue"] = "en"
    en["date"] = date(c.get("date", ""))
    en["debut"], en["fin"], en["duree"] = heure(c.get("debut", "")), heure(c.get("fin", "")), duree(c.get("duree", ""))
    titre = c.get("titre", "")
    m = re.fullmatch(r"Balade du (.+)", titre)
    en["titre"] = f"Walk of {date(m[1])}" if m else T.texte(titre, court=True)
    en["recit"] = T.texte(c.get("recit", ""))
    en["mot"] = mot(c.get("mot", ""), [noms_planches[e["n"]] for e in c["entries"]
                                       if e.get("confidence") != "sûr" or e.get("piste")], T)
    if c.get("carte"):
        en["carte"] = dict(c["carte"], svg=carte(c["carte"].get("svg", "")))
    if c.get("collection"):
        en["collection"] = dict(c["collection"], texte=FIXES.get(c["collection"]["texte"], c["collection"]["texte"]))
    if c.get("saisons"):  # le même sentier à une autre saison (carnet/saisons.py) : « 3,2 km déjà parcourus le 7 octobre 2023 »
        sa = c["saisons"]
        m = re.fullmatch(r"(déjà parcourus|parcourus aussi) le (.+)", sa.get("texte", ""))
        en["saisons"] = dict(sa, chiffre=sa.get("chiffre", "").replace(",", "."),
                             texte=(f"{'already walked' if m[1].startswith('déjà') else 'also walked'} on {date(m[2])}" if m
                                    else T.texte(sa.get("texte", ""), court=True)))
    if c.get("attendu"):  # « Attendu, vu » : la fiche de sortie préparée avant la balade (carnet/preparation.py)
        en["attendu"] = _attendu(c["attendu"], noms_planches, cl)
    if c.get("modeles"):
        en["modeles"] = {k: T.prepare(v) if isinstance(v, str) else v for k, v in c["modeles"].items()}
    if c.get("bilan"):  # le bilan et ses moments forts (carnet/bilan.py) : refait en anglais d'après ses faits
        from . import bilan
        en["bilan"] = bilan.en(c["bilan"], c, noms_planches, cl, T)

    entries = []
    for e in c["entries"]:
        x = {k: v for k, v in e.items() if k != "voix"}
        x["fr"] = noms_planches[e["n"]]  # le nom affiché sur la planche (la clé garde son nom d'origine)
        x["group"] = GROUPES.get(e.get("group", ""), e.get("group", ""))
        x["time"] = heure(e.get("time", ""))
        x["note"] = T.texte(e.get("note", ""))
        x["doute"] = doute(e, cl, T)
        x["how"] = T.prepare(e.get("how", ""))
        if e.get("premiere"):
            x["premiere"] = FIXES.get(e["premiere"], e["premiere"])
        if e.get("deja"):
            x["deja"] = _deja(e["deja"]) or T.texte(e["deja"], court=True)
        if e.get("meme_endroit"):
            x["meme_endroit"] = _meme_endroit(e["meme_endroit"], cl, T)
        if e.get("statut"):  # l'alerte espèce protégée : refaite d'après les données, pas par le modèle
            x["statut"] = statut(e["statut"])
        if e.get("savais"):  # « Le savais-tu ? » (carnet/savais.py) : l'anecdote traduite, relue comme le reste
            x["savais"] = dict(e["savais"], texte=T.texte(e["savais"].get("texte", "")),
                               section=section(e["savais"].get("section", ""), T))
        if e.get("image_credit"):
            x["image_credit"] = e["image_credit"].replace("Portrait peint d'après une photo de référence : ",
                                                          "Portrait painted from a reference photo: ")
        entries.append(x)
    en["entries"] = entries

    journal = []
    _traducteur_refus.append(T)
    for s in c.get("journal", []):
        x = dict(s)
        deja = s.get("en") or {}  # une étape qui porte déjà son anglais (carnet/bilan.py) : le sien, sans le modèle
        x["title"] = deja.get("title") or T.titre(s.get("title", ""))
        x["detail"] = deja.get("detail") or (_bilan(s["proteger"], entries) if "proteger" in s else T.detail(s.get("detail", "")))
        if s.get("tool"):
            x["tool"] = deja.get("tool") or (s["tool"] if s["tool"] in OUTILS else FIXES.get(s["tool"]) or T.texte(s["tool"], court=True))
        if s.get("bref"):
            x["bref"] = T.texte(s["bref"], court=True)
        if s.get("raison"):
            x["raison"] = T.texte(s["raison"])
        if s.get("issue"):
            x["issue"] = T.issue(s["issue"])
        if s.get("taxon"):
            x["taxon"] = T.taxon(s["taxon"])
        if s.get("obs"):
            o = s["obs"]
            x["obs"] = dict(o, nom=T.noms.get(o.get("nom", ""), o.get("nom", "")), heure=heure(o.get("heure", "")),
                            depart=T.texte(o.get("depart", ""), court=True))
        journal.append(x)
    _traducteur_refus.remove(T)

    if c.get("decisions") is not None:
        D = copy.deepcopy(c["decisions"])
        for q in (D.get("questions") or {}).get("posees", []):
            q["heure"] = heure(q.get("heure", ""))
            q["propose"] = T.noms.get(q.get("propose", ""), T.prepare(q.get("propose", "")))
            q["reponse"] = REPONSES.get(q.get("reponse", ""), T.noms.get(q.get("reponse", ""), q.get("reponse", "")))
            q["issue"] = REPONSES.get(q.get("issue", ""), q.get("issue", ""))
        en["decisions"] = D

    # l'étape de la traduction, dans les deux journaux (elle se traduit elle-même à la main)
    secondes = round(time.time() - t0, 1)
    modele = llm.name if llm else "aucun modèle"
    n, k = T.traduits, T.gardes
    fr = {"title": "Je traduis le carnet en anglais", "seconds": secondes, "tool": modele + " + noms anglais d'iNaturalist",
          "detail": (f"{n} texte{'s' * (n > 1)} traduit{'s' * (n > 1)} par {modele}, chaque chiffre vérifié"
                     + (f" ; {k} gardé{'s' * (k > 1)} en français" if k else "")
                     + f" ; noms des espèces d'après iNaturalist en anglais")}
    en_step = {"title": TITRES[fr["title"]], "seconds": secondes, "tool": modele + " + English names from iNaturalist",
               "detail": (f"{n} text{'s' * (n != 1)} translated by {modele}, every number checked"
                          + (f"; {k} kept in French" if k else "") + "; species names from iNaturalist in English")}
    c.setdefault("journal", []).append(fr)
    journal.append(en_step)
    en["journal"] = journal
    evenements.emettre("etape", **fr)
    print(f"[{secondes:>6.1f} s] {fr['title']} — {fr['detail']}", flush=True)
    return en


def traducteur(langue: str):
    """Les mots fixes de la page (templates/carnet.html.j2) : _("Ce que j'ai vu") en anglais, tel quel en français."""
    if langue != "en":
        return lambda fr: fr

    def _(fr: str) -> str:
        if fr in PAGE:
            return PAGE[fr]
        manquants.add(fr)
        return fr
    return _


manquants: set[str] = set()  # mots de la page sans traduction (les tests vérifient qu'il n'y en a pas)

# les mots fixes de la page du carnet (templates/carnet.html.j2), dans l'ordre où ils apparaissent
PAGE = {
    "Carnet de terrain": "Field notebook", "Langue du carnet": "Language of the notebook",
    "Le récit de la balade": "The story of the walk", "de balade": "walking", "de sentiers": "of trails",
    "espèces vues": "species seen", "entendues": "heard", "Ouvrir ma collection": "Open my collection",
    "Voir les décisions de l'agent": "See the agent's decisions", "doute examiné": "doubt examined",
    "doutes examinés": "doubts examined", "Écouter le carnet": "Listen to the notebook", "lu sur cet ordinateur":
    "read on this computer",
    "L'itinéraire": "The route", "de": "from", "à": "to", "reconstitué sur les sentiers": "rebuilt along the trails",
    "Carte aquarelle de la balade": "Watercolour map of the walk", "Revivre la balade": "Relive the walk",
    "Le même sentier, à deux saisons": "The same trail, in two seasons",
    # « Attendu, vu » (templates/attendu.html.j2) et le tampon des planches
    "Attendu, vu": "Expected, seen", "ce que j'avais annoncé avant la balade": "what I announced before the walk",
    "sur": "out of", "espèces attendues": "expected species", "pari tenu": "bet won", "paris tenus": "bets won",
    "surprise": "surprise", "surprises": "surprises", "Mes paris": "My bets", "Annoncées, et trouvées": "Announced, and found",
    "Les surprises": "The surprises", "Aucune cette fois.": "None this time.", "pépite": "gem",
    "Aucune : tout était sur ma liste.": "None: everything was on my list.",
    "Pas croisées cette fois, à guetter la prochaine :": "Not met this time, to look out for next time:",
    # les espèces à protéger (templates/statut.html.j2, proteger.html.j2) et leur tampon de couverture
    "Les espèces à protéger": "The species to protect", "espèce à protéger": "species to protect",
    "espèces à protéger": "species to protect", "si c’est bien elle": "if the ID is right", "À faire": "Do",
    "À éviter": "Avoid", "À protéger": "To protect",
    "ce que disent la loi et les listes rouges, là où tu as marché": "what the law and the red lists say, where you walked",
    "Protégées aussi par la loi, comme presque toutes celles de leur groupe :":
        "Also protected by law, like almost all of their group:",
    "Statuts lus sur cet ordinateur, dans la Base de connaissance Statuts de l’INPN (version 18, 2025, Licence Ouverte) : "
    "protections, listes rouges de France et de la région, espèces sensibles du SINP.":
        "Statuses read on this computer, in the INPN Base de connaissance Statuts (version 18, 2025, Licence Ouverte): "
        "protections, red lists of France and of the region, SINP sensitive species.",
    "La position des espèces à protéger est floutée dans la copie à envoyer et dans l’export pour la science.":
        "The location of the species to protect is blurred in the copy to send and in the export for science.",
    "Pari tenu": "Bet won", "Annoncée": "Announced", "Surprise": "Surprise", "photo": "photo", "enregistrement": "recording",
    "itinéraire": "route", "Le mot de ton carnet": "A word from your notebook",
    "Relevé des observations": "Record of observations", "espèces, dans l'ordre de la balade": "species, in the order of the walk",
    "n°": "no.", "heure": "time", "espèce": "species", "lieu-dit": "place", "certitude": "certainty",
    "vu": "seen", "entendu": "heard", "vu et entendu": "seen and heard",
    "sûr": "certain", "probable": "likely", "à confirmer": "to be confirmed",
    "genre": "genus", "famille": "family", "ordre": "order", "classe": "class", "règne": "kingdom",
    "Ce que j'ai vu": "What I saw", "planches peintes d'après tes photos": "plates painted from your photos",
    "Aquarelle :": "Watercolour:", "Enquête de l'agent :": "The agent's investigation:", "vérification": "check",
    "vérifications": "checks", "Écouter le chant": "Listen to the song", "Sonogramme": "Sonogram", "écouter": "listen",
    "Ce que j'ai entendu": "What I heard", "clique sur un chant pour l'écouter": "click a song to listen to it",
    "scanne un QR code pour écouter le chant": "scan a QR code to listen to the song",
    "chaque chant dessiné en sonogramme": "each song drawn as a sonogram", "Portrait aquarelle :": "Watercolour portrait:",
    "Écouter le chant de": "Listen to the song of", "Sonogramme du chant": "Sonogram of the song",
    "Les décisions de l'agent": "The agent's decisions", "ce que l'IA a choisi seule, et pourquoi":
    "what the AI chose on its own, and why",
    "Ce que": "What", "le modèle": "the model", "a choisi de vérifier": "chose to check",
    "un outil à la fois, jusqu'à conclure": "one tool at a time, until it concludes",
    "Les dossiers d'enquête": "The investigation files", "un par doute, dans l'ordre de la balade":
    "one per doubt, in the order of the walk",
    "photo de": "photo at", "chant de": "song at", "pas dans le carnet": "not in the notebook", "planche n°": "plate no.",
    "sans conclusion": "no conclusion", "Pourquoi :": "Why:", "« ": "“", " »": "”", "Je t'ai demandé :": "I asked you:",
    "tu ne savais pas": "you did not know", "Mes questions": "My questions", "et tes réponses": "and your answers",
    "chant": "song", " : ": ": ", " ; ": "; ", "je proposais": "I suggested", "tu as répondu": "you answered",
    "« je ne sais pas »": "“I don't know”",
    "Journal de l'agent": "The agent's log", "ce que l'IA a fait, étape par étape, sur cet ordinateur":
    "what the AI did, step by step, on this computer",
    "détail dans les dossiers d'enquête": "details in the investigation files",
    "les dossiers d'enquête": "the investigation files",
    "Tes photos et tes enregistrements n'ont jamais quitté ton ordinateur : tous les modèles d'IA tournent en local. "
    "La carte, les fiches et les portraits viennent d'un cache local, rempli une fois.":
        "Your photos and recordings never left your computer: every AI model runs locally. The map, the species sheets "
        "and the portraits come from a local cache, filled once.",
    "Modèles :": "Models:",
    "Carte : © contributeurs OpenStreetMap (ODbL), tuiles OpenFreeMap. Fiches : Wikipédia (CC BY-SA). Liste des espèces : "
    "iNaturalist.": "Map: © OpenStreetMap contributors (ODbL), OpenFreeMap tiles. Species sheets: French Wikipedia "
                    "(CC BY-SA). Species list: iNaturalist.",
    "Crédits de la balade de démonstration": "Credits of the demo walk",
    # le bilan de la balade (templates/bilan.html.j2)
    "Le bilan de la balade": "The summary of the walk", "ses moments forts, choisis par l'agent":
    "its highlights, chosen by the agent", "Écouter le bilan": "Listen to the summary",
    # « Le savais-tu ? » (carnet/savais.py)
    "Le savais-tu ?": "Did you know?", "Wikipédia": "French Wikipedia",
}
