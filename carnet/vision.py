"""Identify what is on a photo with BioCLIP 2 (runs locally), then check it against the
regional checklist so that a species from another continent is never proposed."""
from __future__ import annotations

from .checklist import Checklist

MODEL = "hf-hub:imageomics/bioclip-2"
PRIOR = 0.15  # weight of "how common is it in France" against what the image model sees


class PhotoIdentifier:
    def __init__(self, device: str | None = None):
        import torch
        from bioclip import TreeOfLifeClassifier
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.clf = TreeOfLifeClassifier(model_str=MODEL, device=self.device)
        self.device = "GPU " + torch.cuda.get_device_name(0) if self.device == "cuda" else "CPU"

    def identify(self, path: str, checklist: Checklist, k: int = 60) -> dict:
        from bioclip import Rank
        preds = self.clf.predict(str(path), Rank.SPECIES, k=k)
        cands = []
        for p in preds:
            sci = f"{p['genus']} {p['species_epithet']}".strip()
            cands.append({"sci": sci, "genus": p["genus"], "family": p.get("family", ""), "order": p.get("order", ""),
                          "class": p.get("class", ""), "kingdom": p.get("kingdom", ""),
                          "en": p.get("common_name", ""), "score": float(p["score"])})
        raw_top = cands[:3]
        # Bayesian-style prior: a species often seen in France is more likely than a rare one
        regional = []
        for c in cands:
            ref = checklist.get(c["sci"])
            if ref:
                c["fr"] = ref["fr"]
                c["adj"] = c["score"] * (ref["obs"] ** PRIOR)
                regional.append(c)
        tot = sum(c["adj"] for c in regional) or 1.0
        for c in regional:
            c["post"] = c["adj"] / tot
        regional.sort(key=lambda c: -c["adj"])
        rejected = [c for c in cands[:3] if not checklist.get(c["sci"])]
        genus_score: dict[str, float] = {}
        for c in cands:
            genus_score[c["genus"]] = genus_score.get(c["genus"], 0) + c["score"]
        best_genus, g_score = max(genus_score.items(), key=lambda kv: kv[1])

        decision: dict
        if regional and regional[0]["score"] >= 0.08:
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
        top0 = cands[0]
        decision.update({"group": top0["kingdom"], "class": top0["class"], "order": top0["order"],
                         "family": top0["family"], "raw_top": raw_top, "rejected_out_of_range": rejected,
                         "regional_top": regional[:5]})
        return decision

    def best_in_kingdom(self, path, kingdom: str, checklist: Checklist, k: int = 2000) -> dict | None:
        """Deeper search, restricted to one kingdom and to species living in France."""
        from bioclip import Rank
        for p in self.clf.predict(str(path), Rank.SPECIES, k=k):
            sci = f"{p['genus']} {p['species_epithet']}".strip()
            if p.get("kingdom") == kingdom and checklist.get(sci):
                return {"sci": sci, "score": float(p["score"]), "kingdom": p["kingdom"], "class": p.get("class", ""),
                        "order": p.get("order", ""), "family": p.get("family", "")}
        return None
