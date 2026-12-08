"""« Le savais-tu ? » : une anecdote courte par espèce, vérifiée avant d'entrer au carnet.

La source : l'article Wikipédia entier de l'espèce, celui de sa fiche (carnet/fiches.py), lu une fois puis gardé dans le
cache local (<cache>/articles) : hors ligne ensuite. La planche dit d'où vient l'anecdote (section, avec son lien).

1. le code découpe l'article en phrases et garde les plus prometteuses (comportement, usage, histoire, nom, record) ;
   jamais la classification, ni la phrase d'où vient déjà la note de la planche ;
2. le modèle local en choisit une par son numéro (ou aucune), parmi celles qui se lisent seules, et la recopie : il peut
   seulement remplacer le « il » du début par le nom de l'espèce et couper la fin ;
3. la vérification, en deux temps :
   - le code relit la phrase recopiée contre sa source, mot à mot : pas un chiffre, un nom propre ni un mot plein de
     plus, et aucune réserve perdue (« sauf », « pas », « certaines ») ;
   - le modèle, dans un appel à part qui ne voit que les deux phrases, écrit ce que la recopie ajoute, puis son
     verdict (FIDÈLE ou INFIDÈLE) ;
4. refusée : la phrase source elle-même, citée telle quelle. Les phrases proposées au modèle se lisent seules (assez
   courtes, sans « il » ni « ce dernier » qui renverrait à autre chose que l'espèce) ; s'il n'y en a pas, ou s'il n'en
   choisit aucune, rien. Pas d'anecdote vaut mieux qu'une anecdote inventée.

Sans modèle, la règle prend la phrase la mieux notée et la cite telle quelle, si elle se lit seule et si sa note est
assez haute.
"""
from __future__ import annotations

import json
import pathlib
import re
import unicodedata
import urllib.parse

import requests

UA = {"User-Agent": "carnet-de-terrain/0.1 (prototype; offline-first naturalist notebook)"}
N_CANDIDATES = 6       # phrases montrées au modèle : assez pour choisir, peu pour un processeur sans carte graphique
NOTE_MIN_REGLE = 4     # sans modèle, une phrase moins bien notée ne vaut pas d'être citée
NOTE_MIN_MODELE = 2    # au modèle, pas de phrase de simple description (« ses antennes sont plus longues que la tête »)
MOTS_MAX = 45          # au-delà, la phrase n'est plus une anecdote
MOTS_MAX_CITEE = 35    # citée telle quelle, elle doit rester courte
MOTS_MAX_REDITE = 32   # « 25 mots au plus », avec un peu de marge

# les sections d'un article (titre de section, en minuscules) : ce qu'on écarte, ce qui promet une anecdote
# (la protection d'une espèce a sa propre alerte sur la planche : pas de « Le savais-tu ? » qui la répète)
MAUVAISES = re.compile(r"taxono|taxino|systémat|classification|phylog|synonym|sous-esp|liste des|espèces du genre|"
                       r"nom scientifique|nomenclature|^notes|référence|bibliograph|liens? externe|voir aussi|annexe|galerie|"
                       r"^sources?$|article connexe|sous-genre|hybride|cultivar|variétés|génétique|génome|caryotype|"
                       r"illustrations?$|photos?$|images?$|protection|statut|conservation|législation|réglementation")
BONNES = [
    (re.compile(r"l'homme|l'être humain|humain|cultur|symbol|mytholog|légende|folklore|littérat|art\b|arts\b|héraldi|langage|"
                r"histoire|usage|utilisation|cuisine|gastronom|médecin|pharmac|toxic|poison|propriét|vertu|croyance|"
                r"tradition|anecdote|curiosit|record|économ|apicult|jardin"), 3),
    (re.compile(r"étymolog|ornithonym|dénomination|appellation|^noms?\b|vernaculaire|comportement|mœurs|moeurs|biologie|"
                r"écologie|alimentation|régime|reproduction|nidification|chant|vocalis|cri\b|longévité|prédat|parasit|"
                r"relations?|interactions?|symbio|migration|hivern|vol\b|chasse|pollinis|dissémin|développement|cycle"), 2),
    (re.compile(r"description|morpholog|identification|confusion|caractéristiques|répartition|distribution|habitat|"
                r"aire\b|population|effectifs"), -1),
]
MOTS_ETONNANTS = [
    r"surnom|surnomm|appelé|nommé|nom vient|tire son nom|son nom|signifie|étymolog|baptis",
    r"jusqu'à|record|le plus |la plus |les plus |seul |seule |unique|capable|parvient|réussit",
    r"légende|croyance|superstition|mytholog|symbol|emblème|dicton|proverbe|poète|poème|roman|chanson|tableau|peint|"
    r"musique|compositeur|écrivain|conte|fable",
    r"autrefois|jadis|moyen âge|antiquité|romains|grecs|gaulois|siècle|ancien",
    r"toxique|mortel|poison|vénéneu|comestible|médicin|remède|soign|guéri|parfum|teinture|tisane|cuisin|confiture|liqueur|"
    r"aphrodis|drogue|hallucin",
    r"même la nuit|la nuit|imite|imitation|ruse|piège|leurre|trompe|parasite|œufs dans|fourmis|migr|hiberne|plonge|"
    r"kilomètres|longévité|vivre jusqu|danse|parade|chante|cri |odeur|sent |goût",
]
MOTS_ETONNANTS = [re.compile(x, re.I) for x in MOTS_ETONNANTS]
MOTS_ARIDES = re.compile(r"classification|famille des|sous-famille|clade|phylog|taxon|décrit|décrite|synonyme|"
                         r"nomenclature|congrès ornithologique|\buicn\b|liste rouge|génétique|séquençage|caryotype|"
                         r"chromosom|holotype|basionyme|arrêté|protection totale|protégée?s?\b|directive|annexe", re.I)
UNITES = re.compile(r"\d\s*(?:cm|mm|µm|m|g|kg|mg)\b")

# les bandeaux de maintenance (« Cet article est une ébauche »), d'homonymie (« Ne pas confondre »)
BANDEAU = re.compile(r"bandeau|metadata|ambox|homonymie|hatnote|dablink|navbox|noprint")
# une phrase qui renvoie à la précédente ne se lit pas seule : citée telle quelle, elle mentirait par omission
ANAPHORE = re.compile(r"^(?:il|elle|ils|elles|ce|cet|cette|ces|celui|celle|ceux|celles|ceci|cela|ça|son|sa|ses|leur|leurs|"
                      r"lui|de plus|en outre|par ailleurs|toutefois|cependant|néanmoins|mais|ainsi|aussi|donc|"
                      r"en revanche|pourtant|également|enfin|puis|en effet|là|celui-ci|celle-ci|ceux-ci|celles-ci|"
                      r"ce dernier|cette dernière|ces derniers|ces dernières|les deux|l'autre|d'autres|de même|"
                      r"au contraire|dans ce cas|à l'inverse|parmi elles|parmi eux|de la même (?:façon|manière)|"
                      r"de façon similaire|à ce titre|pour cette raison|c'est pourquoi|comme lui|comme elle)\b", re.I)
# « Le plus célèbre est... » : le nom sous-entendu est dans la phrase d'avant
ELLIPSE = re.compile(r"^(?:le|la|les|l')\s*(?:plus|moins)\s+[\w-]+\s+(?:est|sont|était|étaient|reste)\b", re.I)
# « Cette espèce », « Cet oiseau » : ce démonstratif-là désigne bien l'espèce de la planche
CETTE_ESPECE = re.compile(r"^(?:ce|cet|cette)\s+(?:espèce|oiseau|passereau|plante|fleur|arbre|arbuste|champignon|papillon|"
                          r"insecte|coléoptère|araignée|lézard|reptile|amphibien|mammifère|poisson|orchidée|fougère|"
                          r"rapace|échassier|limicole|pic|fauvette|mésange|mouette|goéland|sterne|libellule|criquet)\b", re.I)

# un pronom ou un renvoi au milieu de la phrase : sans le nom de l'espèce, on ne sait plus de qui elle parle
PRONOM = re.compile(r"\b(?:il|elle|ils|elles|celui-ci|celle-ci|ceux-ci|celles-ci|ce dernier|cette dernière|ces derniers|"
                    r"ces dernières)\b", re.I)
RENVOI = re.compile(r"ci-dessus|ci-dessous|\bvoir\b|plus tard|cette époque|même époque|\bcf\b|que le type\b|^cet article|^pour les articles|"
                    r"^ne pas confondre", re.I)

# « Il se nourrit... », « Son chant... » : c'est l'espèce si la phrase d'avant en parlait (pas « Il l'émet »)
PRONOM_SUJET = re.compile(r"^(?:(?:Il|Elle)\s+(?!(?:l'|l’|les?\b|la\b|y\b|en\b|lui\b|leur\b))|(?:Son|Sa|Ses)\s)")

ABREVIATIONS = re.compile(r"(?:\b(?:av|apr|env|cf|ex|etc|M|MM|Mme|Mmes|St|Ste|sp|spp|subsp|var|vol|éd|p|pp|fig|ca|n°|"
                          r"J\.-C|Dr|Pr|resp|cit|op|ibid|al)|\b[A-Z])\.$")

STOP = set("""le la les l un une des de du d au aux à a en et ou où que qu qui quoi dont ne n pas plus moins très trop peu
se s sa son ses leur leurs lui elle il ils elles on y ce cet cette ces c ceci cela ça pour par sur sous dans avec sans chez
entre vers comme mais donc car si est sont était étaient être avoir ont avait fait font peut peuvent aussi même encore
souvent parfois toujours jamais déjà tout tous toute toutes autre autres alors ainsi bien après avant depuis pendant lors
quand dès mêmes ils celles ceux celui celle cela notamment surtout plutôt assez tant tellement""".split())
# les mots qu'une phrase redite peut employer sans les trouver dans la source : ils désignent l'espèce ou relient
GENERIQUES = """espèce espèces oiseau oiseaux passereau plante plantes fleur fleurs arbre arbuste champignon papillon insecte
animal animaux mâle mâles femelle femelles adulte adultes jeune jeunes individu individus petit petits petite grand grands
grande nommé nommée appelé appelée connu connue connus capable peuvent pouvait permet permettent grâce utilisé utilisée
utilisés selon environ particulier particulièrement certain certaine certains certaines ancien anciens anciennement autrefois
""".split()


def _sans_accents(t: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", t) if unicodedata.category(ch) != "Mn")


def mots(t: str) -> list[str]:
    return re.findall(r"[a-zà-öø-ÿœæ]+", t.lower().replace("’", "'"))


def radical(m: str) -> str:
    """Un radical grossier, assez bon pour dire « ce mot est déjà dans la source » (chante, chanter, chant)."""
    return _sans_accents(m)[:5]


def radicaux(t: str) -> set[str]:
    return {radical(m) for m in mots(t) if len(m) >= 4 and m not in STOP}


def _propre(t: str) -> str:
    t = t.replace(" ,", ",").replace(" .", ".").replace("( ", "(").replace(" )", ")").replace(" ", " ")
    t = re.sub(r"([’'])\s+", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


def decouper(paragraphe: str) -> list[str]:
    """Un paragraphe en phrases, sans couper après une abréviation (av. J.-C., env., C. von Linné)."""
    morceaux = re.split(r"(?<=[.!?…])\s+(?=[«\"A-ZÀ-ÖØ-Þ0-9])", paragraphe)
    out: list[str] = []
    for m in morceaux:
        if out and ABREVIATIONS.search(out[-1]):
            out[-1] += " " + m
        else:
            out.append(m)
    return [p.strip() for p in out if p.strip()]


# --- l'article ----------------------------------------------------------------------------------------------
class Articles:
    """L'article Wikipédia entier d'une espèce, section par section, gardé dans le cache local (comme les fiches)."""

    def __init__(self, cache_dir: pathlib.Path, online: bool = True):
        self.dir = pathlib.Path(cache_dir) / "articles"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.online = online

    def _fichier(self, url: str) -> pathlib.Path:
        titre = urllib.parse.unquote(url.split("/wiki/", 1)[-1].split("#")[0])
        return self.dir / (re.sub(r'[\\/:*?"<>|]', "_", titre) + ".json")

    def get(self, url: str) -> list[dict]:
        """[{"section", "ancre", "texte"}, ...], un par paragraphe ; [] sans article."""
        if not url or "/wiki/" not in url:
            return []
        f = self._fichier(url)
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8")).get("paragraphes", [])
        if not self.online:
            return []
        try:
            r = requests.get(url, headers=UA, timeout=30)
        except requests.RequestException:
            return []
        if r.status_code == 404:
            f.write_text(json.dumps({"url": url, "paragraphes": []}), encoding="utf-8")
            return []
        if not r.ok:
            return []
        paras = paragraphes(r.text)
        f.write_text(json.dumps({"url": url, "paragraphes": paras}, ensure_ascii=False), encoding="utf-8")
        return paras


def paragraphes(html: str) -> list[dict]:
    """Les paragraphes d'une page Wikipédia, chacun avec le titre de sa section (« » pour l'introduction) et son ancre."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    corps = soup.select_one("div.mw-parser-output")
    if corps is None:
        return []
    h2 = h3 = h4 = ancre = ""
    out = []
    for el in corps.find_all(["h2", "h3", "h4", "p"]):
        if el.name != "p":
            titre = el.get_text(" ", strip=True)
            ident = el.get("id") or (el.find(id=True) or {}).get("id", "")
            if el.name == "h2":
                h2, h3, h4 = titre, "", ""
            elif el.name == "h3":
                h3, h4 = titre, ""
            else:
                h4 = titre
            ancre = ident or ancre
            continue
        if el.find_parent(["table", "figure", "blockquote", "li"]) is not None or any(
                BANDEAU.search(" ".join(d.get("class") or [])) for d in el.find_parents("div")):
            continue
        if {"noexcerpt", "mw-empty-elt"} & set(el.get("class") or []):
            continue
        for x in el.find_all(["sup", "span"], class_=["reference", "noprint", "need_ref", "citation-needed"]) + el.find_all("style"):
            x.decompose()
        t = _propre(el.get_text())  # sans séparateur : « XIX<sup>e</sup> siècle » reste « XIXe siècle »
        if len(t) > 40:
            out.append({"h2": h2, "h3": h3, "h4": h4, "ancre": ancre, "texte": t})
    return out


# --- les phrases candidates -----------------------------------------------------------------------------------
def _section(p: dict) -> str:
    return p.get("h4") or p.get("h3") or p.get("h2") or ""


def _note_section(p: dict) -> int | None:
    """Ce que promet la section (du titre le plus précis au plus large) ; None : section à écarter."""
    niveaux = [h.lower() for h in (p.get("h4"), p.get("h3"), p.get("h2")) if h]
    for titre in niveaux:  # « Taxonomie / Ornithonymie » : gardée ; « Taxonomie / Systématique » : écartée
        if MAUVAISES.search(titre):
            return None
        pts = [n for rx, n in BONNES if rx.search(titre)]
        if pts:
            return max(pts)
    return 0


def parle_de(t: str, noms_r: set[str]) -> bool:
    return bool(radicaux(t) & noms_r) or bool(CETTE_ESPECE.search(t))


GENRES = {"le": "m", "un": "m", "ce": "m", "cet": "m", "la": "f", "une": "f", "cette": "f", "l'": "?", "l’": "?"}


def sujet(t: str, noms_r: set[str], avant: str | None = None) -> str | None:
    """Si la phrase a l'espèce pour sujet, son genre : "m" (le pic noir, il), "f" (la fauvette, elle), "?" (l'alouette) ;
    sinon None. avant : celui de la phrase d'avant, que reprend un « Il », un « Elle » ou un « Son » en tête."""
    m = re.match(r"(le|un|cet|ce|la|une|cette|l'|l’)\s*([\w-]+(?:\s+[\w-]+){0,3})", t, re.I)
    if m and (radicaux(m[2]) & noms_r or CETTE_ESPECE.match(t)):
        return GENRES[m[1].lower()]
    if avant and PRONOM_SUJET.match(t):
        debut = t.split()[0]
        if debut in ("Son", "Sa", "Ses") or avant == "?" or avant == {"Il": "m", "Elle": "f"}[debut]:
            return avant if avant != "?" else {"Il": "m", "Elle": "f"}.get(debut, "?")
    return None


def se_lit_seule(t: str, noms_r: set[str] = frozenset(), avant: str | None = None) -> bool:
    """Citée telle quelle sous le nom de la planche, la phrase dit-elle bien de qui elle parle ?
    noms_r : les radicaux du nom de l'espèce (français, latin, titre de l'article) ; avant : la phrase d'avant avait
    l'espèce pour sujet, de ce genre-là (voir sujet()) : un « Il » qui la reprend, c'est elle ; un « Elle » après
    « Le pic noir », c'est autre chose (sa calotte)."""
    if len(t.split()) > MOTS_MAX_CITEE:
        return False
    if PRONOM_SUJET.match(t):
        return sujet(t, noms_r, avant) is not None
    if (ANAPHORE.match(t) and not CETTE_ESPECE.match(t)) or ELLIPSE.match(t):
        return False
    return not (PRONOM.search(t) and not parle_de(t, noms_r))


def note_phrase(t: str, pts_section: int) -> int:
    n = pts_section + sum(2 for rx in MOTS_ETONNANTS if rx.search(t))
    if MOTS_ARIDES.search(t):
        n -= 3
    if len(re.findall(r"\d+", t)) >= 3 or UNITES.search(t):
        n -= 2
    if t.count("(") >= 2 or t.count(";") >= 1 or t.count(",") >= 5:
        n -= 1
    if 10 <= len(t.split()) <= 32:
        n += 1
    return n


def candidates(paras: list[dict], deja: str = "", note: str = "", noms: list[str] = ()) -> list[dict]:
    """Les phrases de l'article qui pourraient faire un « Le savais-tu ? », de la mieux notée à la moins bien notée,
    deux au plus par section (de quoi varier : un comportement, un usage, une histoire...).
    deja : le début de la fiche, d'où vient la note de la planche ; note : la note elle-même (ne pas la répéter) ;
    noms : les noms de l'espèce."""
    deja_n = re.sub(r"\W+", " ", deja.lower())
    note_r = radicaux(note)
    noms_r = radicaux(" ".join(noms)) - {radical(m) for m in GENERIQUES}
    out, vus = [], set()
    for i, p in enumerate(paras):
        pts = _note_section(p)
        if pts is None:
            continue
        genre = None  # la phrase d'avant, dans le même paragraphe, avait-elle l'espèce pour sujet ?
        for t in decouper(p["texte"]):
            avant, genre = genre, sujet(t, noms_r, genre)
            n_mots = len(t.split())
            if (not 8 <= n_mots <= MOTS_MAX or not t.endswith((".", "!", "»", "…")) or re.search(r"[\[\]{}|=^]|https?:", t)
                    or RENVOI.search(t)):
                continue
            cle = re.sub(r"\W+", " ", t.lower()).strip()
            if cle in vus or (deja_n and cle in deja_n):
                continue
            r = radicaux(t)
            if note_r and r and len(r & note_r) / len(r) > 0.6:  # c'est déjà la note de la planche
                continue
            vus.add(cle)
            out.append({"texte": t, "section": _section(p), "ancre": p.get("ancre", ""), "seule": se_lit_seule(t, noms_r, avant),
                        "note": note_phrase(t, pts), "ordre": len(out)})
    par_section: dict[str, int] = {}
    tri = []
    for c in sorted(out, key=lambda c: (-c["note"], c["ordre"])):
        par_section[c["section"]] = par_section.get(c["section"], 0) + 1
        if par_section[c["section"]] <= 2:
            tri.append(c)
    return tri


# --- la vérification --------------------------------------------------------------------------------------------
NOMBRES = re.compile(r"\b(?:un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|"
                     r"seize|vingts?|trente|quarante|cinquante|soixante|cents?|mille|millions?|milliards?|moitié|tiers|"
                     r"quart|double|triple|dizaines?|douzaines?|centaines?|milliers?)\b", re.I)


# une réserve de la source (négation, exception, prudence) qui disparaît change le sens : « sauf en été », « certaines »
RESERVES = re.compile(r"\b(?:ne|n'|pas|jamais|sauf|sans|aucun|aucune|guère|rarement|parfois|souvent|certains?|certaines?|"
                      r"quelques|peu|environ|presque|probablement|semble|semblent|pourrait|pourraient|serait|seraient|"
                      r"aurait|auraient|généralement|surtout)\b", re.I)


def fidele(redite: str, source: str, noms: list[str]) -> str:
    """"" si la phrase redite ne dit rien que la source ne dise ; sinon la raison du refus (pour le journal)."""
    if not redite:
        return "vide"
    if len(redite.split()) > MOTS_MAX_REDITE:
        return "trop longue"
    if set(re.findall(r"\d+", redite)) - set(re.findall(r"\d+", source)):
        return "un chiffre absent de la source"
    nb_src = {m.lower() for m in NOMBRES.findall(source)}
    if {m.lower() for m in NOMBRES.findall(redite)} - nb_src - {"un", "une"}:
        return "un nombre absent de la source"
    perdues = {m.lower() for m in RESERVES.findall(source.replace("’", "'"))} - {
        m.lower() for m in RESERVES.findall(redite.replace("’", "'"))}
    if perdues - {"ne", "n'"}:  # « ne » seul peut tomber (« ne... que » -> « seulement ») ; « pas », « sauf », non
        return "une réserve de la source a disparu (" + ", ".join(sorted(perdues - {"ne", "n'"})) + ")"
    connus = set(mots(source + " " + " ".join(noms)))
    debut = True
    for m in re.findall(r"[\w'’-]+|[.!?«»:;]", redite):  # un nom propre, hors début de phrase : Linné, Messiaen
        if m in ".!?«»:;":
            debut = m in ".!?«:"
            continue
        if not debut and m[:1].isupper() and mots(m) and mots(m)[-1] not in connus:
            return "un nom propre absent de la source"
        debut = False
    connus_r = radicaux(source) | radicaux(" ".join(noms)) | {radical(m) for m in GENERIQUES}
    nouveaux = radicaux(redite) - connus_r
    if nouveaux:  # le modèle n'a le droit que de nommer l'espèce : pas un mot plein de plus (« le type » -> « le cèpe »)
        return "des mots absents de la source (" + ", ".join(sorted(nouveaux)[:3]) + ")"
    return ""


def _court(t: str, n: int = 110) -> str:
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def _nettoie(t: str) -> str:
    t = re.sub(r"[*_#`]+", "", t or "").strip()
    t = re.sub(r"^(?:anecdote|le savais-tu\s*\?)\s*:?\s*", "", t, flags=re.I).strip()
    t = t.strip("«»\"“” ").strip()
    t = re.sub(r"[\s,;:]+([.!?…])?$", r"\1", t)  # « notamment à l'automne, » : la virgule d'une fin coupée
    if t and t[-1] not in ".!?…":
        t += "."
    return t[:1].upper() + t[1:]


SYSTEME = (
    "Tu es « Carnet de terrain », un assistant naturaliste qui tourne entièrement sur l'ordinateur du promeneur. "
    "Tu choisis une anecdote pour la planche d'une espèce dans son carnet de balade. Règle stricte : tu n'utilises que "
    "la phrase choisie, sans rien y ajouter. Pas de markdown, pas d'emoji.")
SYSTEME_JUGE = "Tu es un relecteur scrupuleux : tu vérifies qu'une phrase redite ne dit rien de plus que sa source."


def choisir(nom: str, sci: str, note: str, cands: list[dict], llm) -> tuple[int, str]:
    """Le modèle choisit une phrase par son numéro (0 : aucune) et la redit. (-1, "") s'il répond à côté."""
    liste = "\n".join(f"{i}. {c['texte']}" for i, c in enumerate(cands, 1))
    demande = (f"Espèce : {nom} ({sci}).\n" + (f"Déjà écrit sur la planche : « {note} »\n" if note else "")
               + f"\nPhrases de son article encyclopédique :\n{liste}\n\n"
               "Choisis la phrase qui ferait dire « je ne le savais pas ! » à un promeneur curieux : un comportement "
               "étonnant, un record, un usage, une croyance, une histoire, l'origine de son nom. Écarte la classification, "
               "la simple description et ce qui est déjà écrit sur la planche. Si aucune ne s'y prête, réponds CHOIX: 0.\n"
               "Réponds exactement sur deux lignes :\n"
               "CHOIX: le numéro de la phrase\n"
               "ANECDOTE: la phrase choisie recopiée mot pour mot ; tu peux seulement remplacer « il » ou « elle » du "
               "début par le nom de l'espèce, et couper la fin après une virgule pour rester sous 25 mots ; n'ajoute aucun "
               "mot")
    txt = llm.chat(SYSTEME, demande, max_tokens=90, temperature=0)
    m = re.search(r"CHOIX\s*:?\s*\**\s*(\d+)", txt or "", re.I)
    if not m:
        return -1, ""
    a = re.search(r"ANECDOTE\s*:?\s*(.+)", txt, re.I | re.S)
    return int(m[1]), _nettoie(a[1].strip().split("\n")[0]) if a else ""


def juge(nom: str, sci: str, source: str, redite: str, llm) -> tuple[bool, str]:
    """Deuxième lecture par le modèle, dans un appel à part qui ne voit que les deux phrases : (fidèle ?, ce qu'il a vu).
    Il écrit d'abord ce que la phrase redite ajoute, puis son verdict : à qui l'on demande seulement OUI ou NON,
    Ministral 3 8B répond toujours la même chose (essai sur 11 paires) ; en expliquant d'abord, il voit les ajouts."""
    demande = (f"Article sur : {nom} ({sci}).\nA, la source : « {source} »\nB, la phrase redite : « {redite} »\n\n"
               "Sur une première ligne, écris en quelques mots ce que B affirme et que A ne dit pas (un ajout, une "
               "exagération, une généralisation, un chiffre ou un mot changé), ou « rien ». Nommer l'espèce à la place "
               "de « il » ou « elle », ou couper la fin de la phrase, n'est pas un ajout. Sur une deuxième ligne : "
               "VERDICT: FIDÈLE ou VERDICT: INFIDÈLE.")
    r = llm.chat(SYSTEME_JUGE, demande, max_tokens=80, temperature=0) or ""
    m = re.search(r"VERDICT\s*:\s*\**\s*(IN)?FID[ÈE]LE", r, re.I)
    vu = re.sub(r"[*_#`]+", "", r[:m.start()] if m else r).strip().split("\n")[0].strip(" :.")
    vu = re.sub(r"^(?:ajout|exagération|généralisation|changement)(?:\s*/\s*\w+)*\s*:\s*", "", vu, flags=re.I)
    return bool(m) and not m[1], vu


def anecdote(e: dict, articles: Articles, llm=None) -> tuple[dict | None, str]:
    """Le « Le savais-tu ? » d'une planche, et ce qui s'est passé : "redite", "citee", "refusee" (redite refusée,
    source citée), "aucune" (rien de sûr), "sans_article"."""
    fiche = e.get("fiche") or {}
    paras = articles.get(fiche.get("url", ""))
    if not paras:
        return None, "sans_article"
    nom, sci = e.get("fr", ""), e.get("sci", "")
    noms = [nom, sci] + ([e["piste"]] if e.get("piste") else []) + ([fiche["title"]] if fiche.get("title") else [])
    cands = candidates(paras, fiche.get("extract", "")[:700], e.get("note", ""), noms)
    if not cands:
        return None, "aucune"

    def sortie(c, texte, comment, refus=""):
        url = fiche["url"].split("#")[0] + (f"#{c['ancre']}" if c.get("ancre") else "")
        if comment != "redite":  # citée : sans le « Par exemple, » qui la reliait à la phrase d'avant
            texte = re.sub(r"^(?:Par exemple|D'ailleurs|D’ailleurs|Notamment),\s+", "", texte)
            texte = texte[:1].upper() + texte[1:]
        return {"texte": texte, "source": c["texte"], "section": c["section"], "url": url, "comment": comment,
                **({"refus": refus} if refus else {})}

    if llm is None or llm.kind == "none":  # la règle : la mieux notée, citée telle quelle
        c = next((c for c in cands if c["seule"]), None)
        if c and c["note"] >= NOTE_MIN_REGLE:
            return sortie(c, c["texte"], "citee"), "citee"
        return None, "aucune"
    # le modèle ne choisit que parmi les phrases qui se lisent seules : si sa recopie est refusée, la phrase de
    # l'article la remplace (sans quoi, essai sur les balades de démo : une espèce sur deux restait sans anecdote)
    cands = [c for c in cands if c["seule"] and c["note"] >= NOTE_MIN_MODELE][:N_CANDIDATES]
    if not cands:
        return None, "aucune"
    k, redite = choisir(nom, sci, e.get("note", ""), cands, llm)
    if not 1 <= k <= len(cands):
        return None, "aucune"  # aucune ne s'y prête, ou réponse hors des numéros proposés : rien
    c = cands[k - 1]
    pourquoi = fidele(redite, c["texte"], noms)
    if not pourquoi:
        ok, vu = juge(nom, sci, c["texte"], redite, llm)
        if ok:
            return sortie(c, redite, "redite"), "redite"
        pourquoi = "ma relecture y voit un ajout" + (f" ({_court(vu)})" if vu and vu.lower() != "rien" else "")
    e["savais_refus"] = {"redite": redite, "source": c["texte"], "pourquoi": pourquoi}  # pour le journal, pas pour la planche
    return sortie(c, c["texte"], "refusee", pourquoi), "refusee"


def anecdotes(entries: list[dict], cache_dir, online: bool = True, llm=None) -> dict:
    """Un « Le savais-tu ? » pour chaque planche nommée à l'espèce ou au genre (e["savais"]) ; renvoie le bilan."""
    articles = Articles(pathlib.Path(cache_dir), online)
    bilan = {"especes": 0, "redite": 0, "citee": 0, "refusee": 0, "aucune": 0, "sans_article": 0}
    for e in entries:
        if e.get("rank") not in ("espèce", "genre"):
            continue
        bilan["especes"] += 1
        s, comment = anecdote(e, articles, llm)
        bilan[comment] += 1
        if s:
            e["savais"] = s
    return bilan


def resume(b: dict, modele: str = "") -> str:
    """Le détail de l'étape du journal (traduit par carnet/anglais.py, morceau par morceau)."""
    n = b["redite"] + b["citee"] + b["refusee"]
    morceaux = [f"{n} anecdote{'s' * (n > 1)} pour {b['especes']} espèce{'s' * (b['especes'] > 1)}"]
    if b["redite"]:
        morceaux.append(f"{b['redite']} redite{'s' * (b['redite'] > 1)} par {modele} puis relue{'s' * (b['redite'] > 1)} "
                        "contre la source")
    if b["refusee"]:
        morceaux.append(f"{b['refusee']} reformulation{'s' * (b['refusee'] > 1)} refusée{'s' * (b['refusee'] > 1)} : "
                        "la phrase source citée telle quelle")
    if b["citee"]:
        morceaux.append(f"{b['citee']} citée{'s' * (b['citee'] > 1)} telle{'s' * (b['citee'] > 1)} "
                        f"quelle{'s' * (b['citee'] > 1)}, sans modèle")
    if b["aucune"]:
        morceaux.append(f"{b['aucune']} sans anecdote sûre")
    if b["sans_article"]:
        morceaux.append(f"{b['sans_article']} sans article")
    return " ; ".join(morceaux)
