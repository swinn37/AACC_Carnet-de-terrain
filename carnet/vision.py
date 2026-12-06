"""Identify what is on a photo with BioCLIP 2 (runs locally), then check it against the
regional checklist so that a species from another continent is never proposed, and weigh
each species by how often it is seen at that place and in that season."""
from __future__ import annotations

from collections import Counter, defaultdict

from .checklist import Checklist

MODEL = "hf-hub:imageomics/bioclip-2"
PRIOR = 0.15  # weight of "how often is it seen here, in this season" against what the image model sees
CROPS = (0.6,)  # besides the whole photo, BioCLIP also looks at a centred square of 60 % of its short side
KINGDOMS = {"Archaeplastida": "Plantae", "Metazoa": "Animalia"}  # a few hundred BioCLIP labels use these older names
RENAMED, SHARE = 3, 0.1  # two genera of one family sharing 3 species names or more, and 10 % of the bigger one: renamed


class PhotoIdentifier:
    def __init__(self, device: str | None = None):
        import torch
        from bioclip import TreeOfLifeClassifier
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.clf = TreeOfLifeClassifier(model_str=MODEL, device=self.device)
        self.device = "GPU " + torch.cuda.get_device_name(0) if self.device == "cuda" else "CPU"
        self._fr = None
        self.renamed: dict[str, str] = {}  # BioCLIP name -> name in the checklist

    def _france(self, checklist: Checklist):
        """Link each of BioCLIP's 950 000 species to a species of the checklist: same name, or the same
        species under a renamed genus (BioCLIP says Sylvia conspicillata, the checklist Curruca conspicillata)."""
        if self._fr and self._fr[0] is checklist:
            return self._fr
        import torch
        names = [n[0] for n in self.clf.txt_names]  # kingdom, phylum, class, order, family, genus, epithet
        genera = defaultdict(set)  # (family, epithet) -> genera
        size = Counter(t[5] for t in names)
        for t in names:
            genera[(t[4], t[6])].add(t[5])
        shared = Counter()
        for gs in genera.values():
            if 1 < len(gs) < 5:
                shared.update((a, b) for a in gs for b in gs if a != b)
        partners = defaultdict(list)
        for (a, b), n in shared.items():
            # a genus split or renamed keeps most of its species names; two big genera share a few by chance
            if n >= RENAMED and n >= SHARE * max(size[a], size[b]):
                partners[a].append(b)
        species: dict[str, int] = {}
        taxo, labels, target = [], [], []
        for i, t in enumerate(names):
            sci = f"{t[5]} {t[6]}"
            ref = checklist.get(sci)
            if not ref:
                hits = [h for h in (checklist.get(f"{g} {t[6]}") for g in partners.get(t[5], ())) if h]
                if len(hits) != 1:
                    continue
                ref = hits[0]
                self.renamed[sci] = ref["sci"]
            j = species.setdefault(ref["sci"], len(species))
            if j == len(taxo):
                taxo.append({"sci": ref["sci"], "kingdom": KINGDOMS.get(t[0], t[0]), "class": t[2], "order": t[3], "family": t[4], "genus": t[5]})
            labels.append(i); target.append(j)
        self._fr = (checklist, taxo, torch.tensor(labels), torch.tensor(target))
        return self._fr

    def _probs(self, path):
        """BioCLIP looks at the whole photo and at its centre (a subject far away fills more of it), then averages."""
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        views = [im] + [im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
                        for s in (int(min(im.size) * f) for f in CROPS)]
        probs = self.clf.create_probabilities_for_images(views, list(map(str, range(len(views)))), self.clf.get_txt_embeddings())
        return sum(probs.values()) / len(views)

    def _regional(self, probs, checklist: Checklist, lat, lon, date, top: int = 300) -> list[dict]:
        """Species of the checklist: BioCLIP's score (summed over the names of a species) times the prior."""
        import torch
        _, taxo, labels, target = self._france(checklist)
        score = torch.zeros(len(taxo)).index_add_(0, target, probs[labels])
        vals, idx = score.topk(min(top, len(taxo)))
        month = date.month if date else None
        out = []
        for v, j in zip(vals.tolist(), idx.tolist()):
            ref = checklist.get(taxo[j]["sci"])
            out.append({**taxo[j], "fr": ref["fr"], "score": v,
                        "adj": v * checklist.prior(ref["sci"], lat, lon, month) ** PRIOR})
        tot = sum(c["adj"] for c in out) or 1.0
        for c in out:
            c["post"] = c["adj"] / tot
        return sorted(out, key=lambda c: -c["adj"])

    def identify(self, path: str, checklist: Checklist, lat: float | None = None, lon: float | None = None,
                 date=None, k: int = 60) -> dict:
        from bioclip import Rank
        probs = self._probs(path)
        cands = []
        for v, i in zip(*(t.tolist() for t in probs.topk(k))):
            p = self.clf.get_classification_dict(i, Rank.SPECIES)
            cands.append({"sci": f"{p['genus']} {p['species_epithet']}".strip(), "genus": p["genus"],
                          "family": p.get("family", ""), "order": p.get("order", ""), "class": p.get("class", ""),
                          "kingdom": KINGDOMS.get(p.get("kingdom", ""), p.get("kingdom", "")), "en": p.get("common_name", ""), "score": v})
        raw_top = cands[:3]
        regional = self._regional(probs, checklist, lat, lon, date)
        rejected = [c for c in cands[:3] if not checklist.get(c["sci"]) and c["sci"] not in self.renamed]
        genus_score: dict[str, float] = {}
        for c in cands:
            genus_score[c["genus"]] = genus_score.get(c["genus"], 0) + c["score"]
        best_genus, g_score = max(genus_score.items(), key=lambda kv: kv[1])

        decision: dict
        # a species is named when BioCLIP sees it clearly enough, or when it is the likeliest species, in France,
        # of the genus BioCLIP prefers worldwide (a hoopoe: BioCLIP hesitates between three Upupa, one lives here)
        if regional and (regional[0]["score"] >= 0.08 or regional[0]["genus"] == best_genus):
            top = regional[0]
            margin = top["post"]
            if top["score"] >= 0.45 and margin >= 0.7:
                conf = "sûr"
            elif top["score"] >= 0.15 or margin >= 0.7:
                conf = "probable"
            else:
                conf = "à confirmer"
            decision = {"sci": top["sci"], "rank": "espèce", "confidence": conf, "score": top["score"],
                        "alternatives": [c["sci"] for c in regional[1:3]]}
        elif checklist.has_genus(best_genus) and g_score >= 0.25:
            decision = {"sci": best_genus, "rank": "genre", "confidence": "probable" if g_score >= 0.5 else "à confirmer",
                        "score": g_score, "alternatives": [c["sci"] for c in regional[:2]]}
        else:
            top = cands[0]
            decision = {"sci": top["family"] or top["genus"], "rank": "famille", "confidence": "à confirmer",
                        "score": top["score"], "alternatives": [c["sci"] for c in regional[:2]]}
        top0 = regional[0] if decision["rank"] == "espèce" else cands[0]  # le groupe affiché est celui du nom retenu
        decision.update({"group": top0["kingdom"], "class": top0["class"], "order": top0["order"],
                         "family": top0["family"], "raw_top": raw_top, "rejected_out_of_range": rejected,
                         "regional_top": regional[:5], "place": (lat, lon, date)})
        return decision

    def best_in_kingdom(self, path, kingdom: str, checklist: Checklist, lat=None, lon=None, date=None) -> dict | None:
        """Deeper search, restricted to one kingdom and to species living in France, with the same prior."""
        for c in self._regional(self._probs(path), checklist, lat, lon, date, top=3000):
            if c["kingdom"] == kingdom:
                return c
        return None
