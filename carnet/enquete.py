"""L'enquête : pour chaque observation douteuse, Ministral 3 choisit lui-même ses outils, un à la fois
(regarder de plus près, comparer deux candidats, consulter la liste du lieu et de la saison, demander un
deuxième avis visuel, réécouter un chant, te poser la question), puis conclut.

Le modèle décide de la démarche et du rang où s'arrêter ; les faits viennent des outils. Il ne tape aucun nom :
il choisit un rang (espèce, genre, famille...) et la règle de vision.trancher refuse tout rang plus fin que ce
que les mesures permettent. Garde-fous : 6 outils au plus par observation, 80 pour la balade ; un modèle qui ne
sait pas appeler d'outils, ou qui ne répond plus, et l'agent revient à sa règle fixe (vision.trancher).

Chaque appel d'outil est noté au journal (niveau 2) avec de quoi refaire le dossier de l'enquête dans le carnet et
dans l'appli (carnet/decisions.py) : « obs » (le fichier, son heure, la piste, ce que les mesures permettaient au
départ), « bref » (le résultat en quelques mots), « refuse » (un garde-fou a dit non) et, à la fin, « verdict »
(espece, arret, remonte, garde, ecarte ou regle), « issue » (le verdict en mots) et « raison » (celle du modèle).
"""
from __future__ import annotations

import base64
import io
import json
import urllib.error

from .agent import MOIS, guard, hhmm
from .checklist import around
from .vision import RANGS, SEUIL, trancher

PAR_OBSERVATION, PAR_BALADE = 6, 80
RARE = 5  # moins de 5 observations dans le carré de 300 km autour d'ici : « rarement vue près d'ici »
ZONES = {"centre": (0.5, 0.5), "haut": (0.5, 0.0), "bas": (0.5, 1.0), "gauche": (0.0, 0.5), "droite": (1.0, 0.5)}
CADRAGES = {"large": 0.8, "serré": 0.4}  # part du petit côté de la photo
REGLAGES = {"plus sensible": {"sensitivity": 1.25}, "fenêtres qui se chevauchent": {"overlap": 1.5}}
REGNES = {"Plantae": "une plante", "Animalia": "un animal", "Fungi": "un champignon"}
AU = {"espèce": "à l'espèce", "genre": "au genre", "famille": "à la famille", "ordre": "à l'ordre", "classe": "à la classe",
      "règne": "au règne"}
LE = {k: v.replace("à l'", "l'").replace("au ", "le ").replace("à la", "la") for k, v in AU.items()}

SYSTEME = (
    "Tu es l'agent naturaliste de « Carnet de terrain », qui tourne sur l'ordinateur du promeneur. Les mesures ont fixé "
    "le rang le plus fin qu'on peut affirmer pour cette observation ; ton enquête cherche un fait qui le contredit. "
    "Appelle un ou deux outils, puis « conclure ». Règles : 1) si aucun outil ne contredit les mesures, conclus au rang "
    "qu'elles permettent : remonter sans raison efface une information juste ; 2) remonte seulement pour une raison donnée "
    "par un outil : un recadrage où BioCLIP change d'avis, une espèce rarement vue près d'ici ou à cette saison, un "
    "deuxième avis qui voit un autre règne ; 3) tu ne peux jamais affirmer plus fin que les mesures ; 4) ne cite aucun "
    "nom ni aucun chiffre qui ne vienne pas des outils.")


def _fn(name, description, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": props or {}, "required": required or list(props or {})}}}


def _enum(values, description):
    return {"type": "string", "enum": list(values), "description": description}


OUTILS_PHOTO = {
    "regarder_de_plus_pres": _fn("regarder_de_plus_pres", "Recadre la photo sur une zone et relance BioCLIP avec cette vue en plus. "
                                 "Dit si la meilleure espèce tient toujours.",
                                 {"zone": _enum(ZONES, "où est le sujet"), "cadrage": _enum(CADRAGES, "large ou serré")}),
    "comparer": _fn("comparer", "Compare la meilleure piste avec un autre candidat : avis de BioCLIP et observations près d'ici.",
                    {"autre": {"type": "string", "description": "nom latin d'un candidat déjà cité"}}),
    "lieu_et_saison": _fn("lieu_et_saison", "Combien de fois une espèce est observée près d'ici, et à quelle saison.",
                          {"nom": {"type": "string", "description": "nom latin d'un candidat déjà cité"}}),
    "avis_visuel": _fn("avis_visuel", "Deuxième avis : un autre modèle dit si la photo montre une plante, un animal ou un champignon."),
    "demander_au_promeneur": _fn("demander_au_promeneur", "Poser la question à la personne à la fin de l'enquête, si elle est là."),
    "conclure": _fn("conclure", "Termine l'enquête en choisissant jusqu'où affirmer l'identification.",
                    {"rang": _enum(RANGS, "le rang le plus fin que tu affirmes"),
                     "raison": {"type": "string", "description": "une phrase, à partir des seuls résultats des outils"}}),
}
OUTILS_SON = {
    "reecouter": _fn("reecouter", "Relance BirdNET sur cet enregistrement avec un autre réglage.",
                     {"reglage": _enum(REGLAGES, "le réglage de BirdNET")}),
    "lieu_et_saison": OUTILS_PHOTO["lieu_et_saison"],
    "demander_au_promeneur": OUTILS_PHOTO["demander_au_promeneur"],
    "conclure": _fn("conclure", "Termine l'enquête : garder cet oiseau dans le carnet, ou l'écarter.",
                    {"decision": _enum(("garder", "écarter"), "écarter seulement si la réécoute ne l'entend plus"),
                     "raison": {"type": "string", "description": "une phrase, à partir des seuls résultats des outils"}}),
}
VERBES = {"regarder_de_plus_pres": "je regarde de plus près", "comparer": "je compare", "lieu_et_saison": "je consulte la liste du lieu et de la saison",
          "avis_visuel": "je demande un deuxième avis", "demander_au_promeneur": "je garde une question pour toi",
          "reecouter": "je réécoute", "conclure": "je conclus"}


class Repli(Exception):
    """Le modèle ne sait pas appeler d'outils, ou Ollama ne répond plus : l'agent revient à sa règle fixe."""


def milliers(n: int) -> str:
    return f"{n:,}".replace(",", " ")  # 1 083


def pct(p: float) -> str:
    return f"{round(p * 100)} %"


class Enquete:
    def __init__(self, llm, cl, pid=None, listener=None, vlm=None, journal=None, poser=False, image=True):
        self.llm, self.cl, self.pid, self.listener, self.vlm, self.J = llm, cl, pid, listener, vlm, journal
        self.poser, self.image, self.reste = poser, image, PAR_BALADE

    # ---- faits ----
    def nom(self, sci: str) -> str:
        fr = self.cl.french(sci)
        return f"{fr} ({sci})" if fr else sci

    def titre(self, sci: str, t) -> str:
        return f"{self.court(sci)} ? ({hhmm(t)})"

    def court(self, sci: str) -> str:
        """Le nom français seul, avec sa majuscule (le nom latin s'il n'en a pas) : pour les dossiers d'enquête."""
        n = self.cl.french(sci) or sci
        return n[:1].upper() + n[1:]

    @staticmethod
    def _bref_lieu(txt: str) -> str:
        """Le résultat de lieu_et_saison en quelques mots : « Petit apollon : rarement vue près d'ici »."""
        if "n'est pas dans la liste" in txt:
            return txt.split(" n'est pas")[0].strip("« »") + " : absente de France"
        qui = txt.split(" : ")[0].split(" (")[0]
        qui = qui[:1].upper() + qui[1:]
        if "Donc : rarement vue " in txt:
            return f"{qui} : rarement vue {txt.split('Donc : rarement vue ')[1].rstrip('.')}"
        return f"{qui} : bien présente ici"

    def _lieu_saison(self, nom: str, lat, lon, date) -> str:
        from .questions import resoudre
        nom = nom.replace("_", " ").strip()  # « Lullula_arborea »
        ref = self.cl.get(nom) or self.cl.get((resoudre(nom, self.cl) or ("",))[0])  # un nom français aussi
        if not ref:
            return f"« {nom} » n'est pas dans la liste des espèces de France."
        self.cl.prior(ref["sci"])  # charge la table des fréquences
        key = ref["sci"].lower()
        txt, local, part = f"{self.nom(ref['sci'])} : {milliers(ref['obs'])} observations en France", None, 1.0
        if lat is not None and key in self.cl.cells:
            local = sum(self.cl.cells[key].get(k, 0) for k in around(lat, lon))
            txt += f", dont {milliers(local)} dans un carré d'environ 300 km autour d'ici"
        m = self.cl.months.get(key)
        if date and m and sum(m):
            mo = date.month
            part = (m[mo - 2] + m[mo - 1] + m[mo % 12]) / sum(m)
            debut = MOIS[(mo - 2) % 12]
            de = "d'" if debut[0] in "aeiou" else "de "  # d'avril, d'août, d'octobre
            txt += f" ; {pct(part)} de ses observations {de}{debut} à {MOIS[mo % 12]}"
        rare = [x for x, oui in (("près d'ici", local is not None and local < RARE), ("à cette saison", date and m and part < 0.05)) if oui]
        return txt + (f". Donc : rarement vue {' et '.join(rare)}." if rare else ". Donc : bien présente ici à cette saison.")

    # ---- la boucle ----
    def _boucle(self, label: str, faits: str, outils: dict, executer, image: str | None = None, obs: dict | None = None) -> bool:
        """Ministral choisit les outils jusqu'à « conclure » ; renvoie False s'il n'a pas conclu dans son budget.
        executer(nom, arguments) -> (résultat donné au modèle, fini, ce qu'il faut en garder au journal)."""
        user = {"role": "user", "content": faits}
        if image:
            user["images"] = [image]
        messages = [{"role": "system", "content": SYSTEME}, user]
        budget, muet, vus = PAR_OBSERVATION, 0, faits
        while budget > 0 and self.reste > 0:
            try:
                msg = self.llm.outils(messages, list(outils.values()))
            except urllib.error.HTTPError as err:
                if err.code != 500:  # 400 : le modèle ne connaît pas les outils ; 404 : modèle absent
                    raise Repli(f"HTTP {err.code} : {err.reason}") from err
                # 500 : Ollama n'a pas su lire l'appel d'outil écrit par le modèle ; on le lui dit, une fois
                msg = {"role": "user", "content": "Ton dernier appel d'outil était illisible. Appelle un seul outil, avec des arguments simples."}
            except Exception as err:  # Ollama arrêté
                raise Repli(f"{type(err).__name__} : {err}") from err
            calls = msg.get("tool_calls") or []
            messages.append(msg)
            if not calls:
                muet += 1
                if muet > 1:
                    break
                if msg["role"] != "user":
                    messages.append({"role": "user", "content": "Appelle un outil (« conclure » si ton enquête est finie)."})
                continue
            for call in calls:
                name = call["function"]["name"]
                args = call["function"].get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {}
                budget -= 1
                self.reste -= 1
                if name not in outils:
                    res, fini, info = f"Outil inconnu : {name}. Outils possibles : {', '.join(outils)}.", False, \
                        {"bref": "outil inconnu : refusé", "refuse": True}
                else:
                    try:
                        res, fini, info = executer(name, args)
                    except (KeyError, TypeError, ValueError) as err:
                        res, fini, info = f"Arguments invalides ({err}).", False, {"bref": "arguments invalides : refusé", "refuse": True}
                vus += "\n" + res
                raison, invente = guard(str(args.get("raison", ""))[:240], vus) if fini else ("", 0)
                raison = raison if raison and not invente else ""  # la raison du modèle, seulement si elle ne cite aucun chiffre inventé
                self.J.log(f"{label} · {VERBES.get(name, name)}", res + (f" Pourquoi : « {raison} »" if raison else ""),
                           name, niveau=2, obs=obs, **{"refuse": False, "bref": "", **info}, **({"raison": raison} if raison else {}))
                messages.append({"role": "tool", "content": res, "tool_name": name})
                if fini:
                    return True
                if budget <= 0:
                    break
        return False

    # ---- photos ----
    def photo(self, d: dict) -> None:
        """Enquête sur une photo douteuse ; d est modifié sur place (sci, rank, confidence, alternatives...)."""
        m = d["media"]
        lat, lon, date = d["place"]
        label = self.titre(d["piste"], m.time)
        probs = self.pid._probs(m.path)
        vues = [probs]
        reg = reg0 = {c["sci"]: c for c in self.pid._regional(probs, self.cl, lat, lon, date)}
        d.setdefault("plafond", "espèce")
        raisons: set[str] = set()  # les seuls faits qui autorisent l'agent à affirmer moins que ses mesures
        cites = {d["piste"], *d["alternatives"], *(c["sci"] for c in d["regional_top"])}

        def plafond_actuel():
            x = dict(d)
            trancher(x, d["plafond"])
            return x

        def part(rang):
            return pct(next(x[2] for x in d["chaine"] if x[0] == rang))

        depart = plafond_actuel()  # ce que les mesures permettent avant l'enquête

        def verdict(x) -> dict:
            code = ("espece" if x["rank"] == "espèce" else
                    "remonte" if RANGS.index(x["rank"]) > RANGS.index(depart["rank"]) else "arret")
            issue = {"espece": "espèce affirmée", "arret": f"arrêt {AU[x['rank']]}", "remonte": f"remonté {AU[x['rank']]}"}[code]
            taxon = self.court(x["sci"]) if x["rank"] == "espèce" else x["sci"]
            return {"verdict": code, "issue": issue, "taxon": taxon + (", à confirmer" if d.get("conflit") else ""), "rang": x["rank"]}

        def executer(name, a):
            nonlocal reg
            if name == "regarder_de_plus_pres":
                from PIL import Image, ImageOps
                im = ImageOps.exif_transpose(Image.open(m.path)).convert("RGB")
                s = int(min(im.size) * CADRAGES[a["cadrage"]])
                fx, fy = ZONES[a["zone"]]
                x0, y0 = int((im.width - s) * fx), int((im.height - s) * fy)
                view = im.crop((x0, y0, x0 + s, y0 + s))
                p = self.pid.clf.create_probabilities_for_images([view], ["v"], self.pid.clf.get_txt_embeddings())["v"]
                vues.append(p)
                # la vue s'ajoute aux deux vues de départ (photo entière et centre) : BioCLIP fait la moyenne
                regional = self.pid._regional((2 * probs + sum(vues[1:])) / (1 + len(vues)), self.cl, lat, lon, date)
                reg = {c["sci"]: c for c in regional}
                top = regional[0]
                cites.update(c["sci"] for c in regional[:3])
                if top["sci"] == d["piste"]:
                    return (f"Zone {a['zone']}, cadrage {a['cadrage']} : la meilleure piste tient, {self.nom(top['sci'])} "
                            f"à {pct(top['post'])} ; puis {self.nom(regional[1]['sci'])} à {pct(regional[1]['post'])}."), False, \
                        {"bref": f"{a['zone']}, {a['cadrage']} : la piste tient, {pct(top['post'])}"}
                # BioCLIP change d'avis : on ne peut plus affirmer plus fin que ce que les deux espèces ont en commun
                piste = reg0.get(d["piste"])
                commun = next((r for r, k in zip(RANGS, ("sci", "genus", "family", "order", "class", "kingdom"))
                               if piste and piste[k] and piste[k] == top[k]), "règne")
                if RANGS.index(commun) > RANGS.index(d["plafond"]):
                    d["plafond"] = commun
                raisons.add("un recadrage où BioCLIP change d'avis")
                return (f"Zone {a['zone']}, cadrage {a['cadrage']} : BioCLIP change d'avis, {self.nom(top['sci'])} à "
                        f"{pct(top['post'])} devant {self.nom(d['piste'])}. Je ne peux plus affirmer mieux que {LE[commun]}."), False, \
                    {"bref": f"{a['zone']}, {a['cadrage']} : BioCLIP change d'avis, {self.court(top['sci'])} {pct(top['post'])}"}
            if name == "comparer":
                autre = (self.cl.get(a["autre"]) or {}).get("sci", a["autre"])
                # « Arceuthobe oxycedri » : le modèle a francisé le genre, l'épithète suffit à retrouver le candidat cité
                autre = next((c for c in cites if autre not in cites and c.split()[-1] == autre.split()[-1]), autre)
                if autre not in cites:
                    return f"« {a['autre']} » n'a été cité par aucun outil : compare avec un candidat déjà cité.", False, \
                        {"bref": f"« {a['autre']} », jamais cité : refusé", "refuse": True}
                parts, probas = [], []
                for sci in (d["piste"], autre):
                    p = reg.get(sci, {}).get("post", 0.0)
                    parts.append(f"BioCLIP donne {pct(p)} à {self.nom(sci)}")
                    probas.append(f"{self.court(sci)} {pct(p)}")
                txt = [self._lieu_saison(s, lat, lon, date) for s in (d["piste"], autre)]
                if "Donc : rarement vue" in txt[0]:
                    raisons.add("une meilleure piste rarement vue ici")
                rares = [self.court(s) for s, t in zip((d["piste"], autre), txt) if "Donc : rarement vue" in t]
                return "; ".join(parts) + ". " + " ".join(txt), False, \
                    {"bref": " contre ".join(probas) + (f" ; rarement vu ici : {', '.join(rares)}" if rares else "")}
            if name == "lieu_et_saison":
                txt = self._lieu_saison(a["nom"], lat, lon, date)
                if "Donc : rarement vue" in txt and txt.startswith(self.nom(d["piste"]) + " :"):
                    raisons.add("une meilleure piste rarement vue ici")
                return txt, False, {"bref": self._bref_lieu(txt)}
            if name == "avis_visuel":
                if not self.vlm:
                    return "Pas de deuxième avis visuel ici (--vision none).", False, {"bref": "pas de deuxième avis ici"}
                s = self.vlm.subject(m.path)
                if s["kingdom"] is None:
                    return f"Le deuxième avis ne sait pas dire (« {s['sujet']} »).", False, {"bref": "ne sait pas dire"}
                if s["kingdom"] == d["group"]:
                    return f"Le deuxième avis est d'accord : c'est {REGNES.get(s['kingdom'], s['sujet'])}.", False, \
                        {"bref": f"d'accord : {REGNES.get(s['kingdom'], s['sujet'])}"}
                alt = self.pid.best_in_kingdom(m.path, s["kingdom"], self.cl, lat, lon, date)
                if not alt:
                    return f"Le deuxième avis y voit {REGNES.get(s['kingdom'], s['sujet'])}, sans candidat en France.", False, \
                        {"bref": f"y voit {REGNES.get(s['kingdom'], s['sujet'])}, sans candidat"}
                d["conflit"], d["autre_regne"] = alt["sci"], REGNES.get(s["kingdom"], s["sujet"])
                raisons.add("un deuxième avis qui voit un autre règne")
                d["alternatives"] = [alt["sci"]] + [x for x in d["alternatives"] if x != alt["sci"]][:1]
                cites.add(alt["sci"])
                return (f"Désaccord : BioCLIP y voit {REGNES.get(d['group'], d['group'])}, le deuxième avis {REGNES.get(s['kingdom'], s['sujet'])}. "
                        f"Meilleure piste de BioCLIP dans ce règne : {self.nom(alt['sci'])} ({pct(alt['post'])}). "
                        "L'identification restera « à confirmer »."), False, \
                    {"bref": f"désaccord : il y voit {REGNES.get(s['kingdom'], s['sujet'])}"}
            if name == "demander_au_promeneur":
                if not self.poser:
                    return "Personne pour répondre (mode sans questions) : le doute restera dans le carnet.", False, \
                        {"bref": "personne pour répondre"}
                d["demander"] = True
                return "D'accord : je te poserai la question à la fin de mon enquête.", False, \
                    {"bref": "une question gardée pour toi", "question": True}
            if name == "conclure":
                permis = plafond_actuel()
                if a["rang"] not in RANGS:
                    return f"Rang inconnu : {a['rang']}.", False, {"bref": f"rang inconnu « {a['rang']} » : refusé", "refuse": True}
                if RANGS.index(a["rang"]) < RANGS.index(permis["rank"]):
                    return (f"Refusé : les mesures ne permettent pas d'affirmer {LE[a['rang']]} ; "
                            f"au mieux {permis['rank']} {permis['sci']} ({part(permis['rank'])}). "
                            "Choisis ce rang ou un rang plus large."), False, \
                        {"bref": f"veut affirmer {LE[a['rang']]} : refusé, les mesures ne vont pas jusque-là", "refuse": True}
                if RANGS.index(a["rang"]) > RANGS.index(permis["rank"]) and not raisons:
                    return (f"Refusé : aucun outil n'a donné de raison de remonter plus haut que {permis['rank']} {permis['sci']} "
                            "(recadrage où BioCLIP change d'avis, meilleure piste rarement vue ici, deuxième avis qui voit un autre "
                            f"règne). Conclus au rang {permis['rank']}, ou cherche une telle raison."), False, \
                        {"bref": f"veut remonter {AU[a['rang']]} : refusé, aucun outil ne le justifie", "refuse": True}
                d["plafond"] = a["rang"]
                x = plafond_actuel()
                v = verdict(x)
                return f"Je m'arrête {AU[x['rank']]} : {self.nom(x['sci']) if x['rank'] == 'espèce' else x['sci']}.", True, \
                    {"bref": f"{AU[x['rank']]} : {v['taxon']}", **v}
            raise KeyError(name)

        top3 = ", ".join(f"{self.nom(c['sci'])} {pct(c['post'])}" for c in d["regional_top"][:3])
        faits = (f"Photo {m.path.name}, prise le {date.day} {MOIS[date.month - 1]} à {hhmm(m.time)}." if date else f"Photo {m.path.name}.")
        faits += (f"\nBioCLIP 2, parmi les espèces de France, pondéré par le lieu et la saison : {top3}."
                  f"\nEn remontant depuis la meilleure piste : " + ", ".join(f"{r} {t} {pct(p)}" for r, t, p in d["chaine"][1:]) + "."
                  f"\nLes mesures permettent d'affirmer au mieux : {depart['rank']} {depart['sci']} "
                  f"({part(depart['rank'])} ; il faut {pct(SEUIL)})."
                  + ("" if depart["rank"] == "espèce" else f" L'espèce {d['piste']} n'a que {pct(d['chaine'][0][2])}."))
        espece = pct(d["chaine"][0][2])
        obs = {"fichier": m.path.name, "genre": "photo", "heure": hhmm(m.time), "nom": self.court(d["piste"]), "sci": d["piste"],
               "depart": (f"BioCLIP : {espece} pour cette espèce, jugée « {d['confidence']} »" if depart["rank"] == "espèce" else
                          f"BioCLIP : {espece} seulement pour l'espèce ; les mesures permettent au mieux "
                          f"{LE[depart['rank']]} {depart['sci']} ({part(depart['rank'])})")}
        conclu = self._boucle(label, faits, self._offerts(OUTILS_PHOTO),
                              executer, self._miniature(m.path) if self.image and self.vlm else None, obs)
        trancher(d, d["plafond"])
        if d.get("conflit"):
            d["confidence"] = "à confirmer"
        d.setdefault("demander", False)
        d["enquete"] = "conclue" if conclu else "règle"
        if not conclu:
            v = verdict(d)
            self.J.log(f"{label} · je m'en tiens à ma règle", "pas de conclusion dans mon budget d'outils : "
                       f"{d['rank']} {d['sci']}, comme le permettent les mesures", "vision.trancher", niveau=2, obs=obs,
                       refuse=False, bref=f"budget épuisé : {AU[d['rank']]}, {v['taxon']}",
                       **dict(v, verdict="regle", issue="règle fixe", taxon=f"{AU[d['rank']]} : {v['taxon']}"))

    def _offerts(self, outils: dict) -> dict:
        """Pas de deuxième avis sans modèle de vision, pas de question sans personne pour répondre."""
        return {k: v for k, v in outils.items() if (k != "avis_visuel" or self.vlm) and (k != "demander_au_promeneur" or self.poser)}

    @staticmethod
    def _miniature(path) -> str:
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        im.thumbnail((512, 512))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=85)
        return base64.b64encode(b.getvalue()).decode()

    # ---- chants ----
    def son(self, h: dict, lat, lon, date) -> bool:
        """Enquête sur un chant douteux ; renvoie False si l'agent l'écarte du carnet."""
        m = h["media"]
        label = self.titre(h["sci"], m.time)
        etat = {"garder": True}

        def executer(name, a):
            if name == "reecouter":
                dets = self.listener.detections(m, lat, lon, date, floor=0.1, **REGLAGES[a["reglage"]])
                best: dict[str, float] = {}
                for sci, x in dets:
                    best[sci] = max(best.get(sci, 0.0), float(x["confidence"]))
                h["reecoute"] = max(h.get("reecoute", 0.0), best.get(h["sci"], 0.0))
                autres = sorted((s for s in best if s != h["sci"]), key=best.get, reverse=True)[:3]
                lui = (f"BirdNET entend encore {self.nom(h['sci'])} jusqu'à {pct(best[h['sci']])} (au premier passage : {pct(h['best'])})"
                       if h["sci"] in best else f"BirdNET n'entend plus {self.nom(h['sci'])}")
                bref = (f"{a['reglage']} : l'entend encore, {pct(best[h['sci']])}" if h["sci"] in best else f"{a['reglage']} : ne l'entend plus")
                return (f"Réécoute ({a['reglage']}) : {lui}" + (" ; aussi : " + ", ".join(f"{self.nom(s)} {pct(best[s])}" for s in autres) if autres else "")
                        + "."), False, {"bref": bref + (f" ; aussi {self.court(autres[0])}, {pct(best[autres[0]])}" if autres else "")}
            if name == "lieu_et_saison":
                txt = self._lieu_saison(a["nom"], lat, lon, date)
                return txt, False, {"bref": self._bref_lieu(txt)}
            if name == "demander_au_promeneur":
                if not self.poser:
                    return "Personne pour répondre (mode sans questions) : le doute restera dans le carnet.", False, \
                        {"bref": "personne pour répondre"}
                h["demander"] = True
                return "D'accord : je te poserai la question à la fin de mon enquête.", False, \
                    {"bref": "une question gardée pour toi", "question": True}
            if name == "conclure":
                if a["decision"] == "écarter":
                    if "reecoute" not in h:
                        return "Refusé : on n'écarte un chant qu'après l'avoir réécouté.", False, \
                            {"bref": "veut l'écarter : refusé, pas encore réécouté", "refuse": True}
                    if h["reecoute"] > 0:
                        return f"Refusé : la réécoute l'entend encore ({pct(h['reecoute'])}), je le garde « {h['confidence']} ».", False, \
                            {"bref": f"veut l'écarter : refusé, la réécoute l'entend encore ({pct(h['reecoute'])})", "refuse": True}
                    etat["garder"] = False
                    return f"J'écarte {self.nom(h['sci'])} : la réécoute ne l'entend plus.", True, \
                        {"bref": "écarté du carnet", "verdict": "ecarte", "issue": "chant écarté", "taxon": ""}
                return f"Je garde {self.nom(h['sci'])}, « {h['confidence']} ».", True, \
                    {"bref": f"gardé, « {h['confidence']} »", "verdict": "garde", "issue": "chant gardé", "taxon": f"« {h['confidence']} »"}
            raise KeyError(name)

        faits = (f"Enregistrement {m.path.name}, le {date.day} {MOIS[date.month - 1]} à {hhmm(m.time)}. BirdNET croit entendre "
                 f"{self.nom(h['sci'])}, au mieux à {pct(h['best'])} ({len(h['detections'])} détection(s)) ; c'est « {h['confidence']} ».")
        obs = {"fichier": m.path.name, "genre": "son", "heure": hhmm(m.time), "nom": self.court(h["sci"]), "sci": h["sci"],
               "depart": f"BirdNET : {pct(h['best'])} au mieux, « {h['confidence']} »"}
        conclu = self._boucle(label, faits, self._offerts(OUTILS_SON), executer, obs=obs)
        h.setdefault("demander", False)
        if not conclu:
            self.J.log(f"{label} · je m'en tiens à ma règle", f"pas de conclusion dans mon budget d'outils : je le garde « {h['confidence']} »",
                       "BirdNET", niveau=2, obs=obs, refuse=False, bref="budget épuisé : gardé", verdict="regle",
                       issue="règle fixe", taxon=f"chant gardé, « {h['confidence']} »")
        return etat["garder"]


def enqueter(seen: list[dict], heard: list[dict], cl, pid, listener, llm, J, poser: bool, vlm=None, lieu=None) -> tuple[str, str]:
    """Enquête sur tout ce qui n'est pas sûr ; renvoie le titre et le détail du bilan pour le journal.
    Lève Repli si le modèle ne sait pas appeler d'outils dès la première observation."""
    photos = [d for d in seen if d["confidence"] != "sûr"]
    sons = [h for h in heard if h["confidence"] != "sûr"]
    if not photos and not sons:
        return "Je n'ai aucun doute", "toutes les identifications sont sûres : pas d'enquête"
    J.log("J'enquête sur mes doutes", f"{len(photos)} photo(s) et {len(sons)} chant(s) pas sûrs : pour chacun, {llm.name} choisit "
          f"ses outils, {PAR_OBSERVATION} au plus, puis conclut ; mes mesures bornent ce qu'il peut affirmer", llm.name,
          doutes=len(photos) + len(sons))
    E = Enquete(llm, cl, pid, listener, vlm, J, poser)
    lat, lon, date = lieu
    faites, ecartes, repli = 0, [], ""
    for kind, obj in sorted([("photo", d) for d in photos] + [("son", h) for h in sons], key=lambda x: x[1]["media"].time):
        try:
            if kind == "photo":
                E.photo(obj)
            elif not E.son(obj, lat, lon, date):
                heard.remove(obj)
                ecartes.append(obj["sci"])
            faites += 1
        except Repli as err:
            if not faites:
                raise
            repli = f" ; {llm.name} ne répond plus ({err}) : ma règle fixe pour le reste"
            break
    rangs = [d["rank"] for d in seen]
    bilan = [f"{rangs.count('espèce')} espèce(s) affirmée(s)"]
    for r in RANGS[1:]:
        if rangs.count(r):
            bilan.append(f"{rangs.count(r)} arrêt(s) {AU[r]}")
    if ecartes:
        bilan.append("chant(s) écarté(s) : " + ", ".join(ecartes))
    return "Je tranche", ", ".join(bilan) + f" ; {E.llm.tokens} jetons, {PAR_BALADE - E.reste} outils appelés" + repli
