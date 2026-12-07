"""Les décisions de la reconnaissance, avec de faux BioCLIP et BirdNET : aucun modèle téléchargé.

Photos : une espèce absente de France n'est jamais proposée, le lieu et la saison départagent deux espèces
semblables, un genre renommé est retrouvé, et l'agent remonte au genre ou à la famille quand l'espèce est floue.
Chants : conversion des enregistrements de téléphone, oiseaux rares mais plausibles gardés, égarés écartés,
anciens noms traduits, niveaux de certitude."""
import datetime as dt
import sys
import types
import wave

import pytest

from carnet import birds, vision
from carnet.ingest import Media
from conftest import FONTAINEBLEAU

torch = pytest.importorskip("torch")

CAMARGUE, ALSACE = (43.45, 4.58), (48.6, 7.7)
JUIN = dt.date(2026, 6, 10)

TAXONS = {  # genre -> règne, classe, ordre, famille
    "Upupa": ("Animalia", "Aves", "Bucerotiformes", "Upupidae"),
    "Phylloscopus": ("Animalia", "Aves", "Passeriformes", "Phylloscopidae"),
    "Setophaga": ("Animalia", "Aves", "Passeriformes", "Parulidae"),
    "Curruca": ("Animalia", "Aves", "Passeriformes", "Sylviidae"),
    "Fauvettus": ("Animalia", "Aves", "Passeriformes", "Sylviidae"),  # ancien nom fictif de Curruca
    "Pyrgus": ("Animalia", "Insecta", "Lepidoptera", "Hesperiidae"),
    "Viola": ("Archaeplastida", "Magnoliopsida", "Malpighiales", "Violaceae"),  # ancien nom de règne chez BioCLIP
    "Apteryx": ("Animalia", "Aves", "Apterygiformes", "Apterygidae"),
}


class FauxBioclip:
    """Les étiquettes de BioCLIP (règne ... genre, épithète) et sa fiche de classification."""
    def __init__(self, noms):
        self.txt_names = []
        for sci in noms:
            g, e = sci.split()
            k, c, o, f = TAXONS[g]
            self.txt_names.append(([k, "phylum", c, o, f, g, e], sci))

    def get_classification_dict(self, i, rank):
        k, p, c, o, f, g, e = self.txt_names[i][0]
        return {"kingdom": k, "phylum": p, "class": c, "order": o, "family": f, "genus": g, "species_epithet": e,
                "common_name": self.txt_names[i][1]}


NOMS = ["Upupa epops", "Upupa africana", "Upupa marginata", "Phylloscopus collybita", "Setophaga petechia",
        "Pyrgus malvoides", "Pyrgus malvae", "Viola fausse", "Viola inventee", "Viola imaginaire",
        "Apteryx australis", "Apteryx owenii",
        "Curruca undata", "Curruca communis", "Curruca melanocephala",
        "Fauvettus undata", "Fauvettus communis", "Fauvettus melanocephala"]


@pytest.fixture
def identifie(cl, monkeypatch):
    monkeypatch.setitem(sys.modules, "bioclip", types.SimpleNamespace(Rank=types.SimpleNamespace(SPECIES="species")))
    pid = object.__new__(vision.PhotoIdentifier)  # sans charger le vrai modèle
    pid.clf, pid.renamed, pid._fr, pid.device = FauxBioclip(NOMS), {}, None, "CPU"

    def run(scores: dict, lieu=CAMARGUE, date=JUIN):
        probs = torch.full((len(NOMS),), 1e-4)
        for sci, s in scores.items():
            probs[NOMS.index(sci)] = s
        pid._probs = lambda path: probs
        return pid.identify("photo.jpg", cl, *lieu, date, k=8)
    run.pid = pid
    return run


def test_espece_nette(identifie):
    d = identifie({"Upupa epops": 0.9})
    assert (d["sci"], d["rank"], d["confidence"]) == ("Upupa epops", "espèce", "sûr")
    assert (d["group"], d["class"], d["order"]) == ("Animalia", "Aves", "Bucerotiformes")


def test_espece_absente_de_france_jamais_proposee(identifie):
    d = identifie({"Setophaga petechia": 0.6, "Phylloscopus collybita": 0.3})
    assert d["raw_top"][0]["sci"] == "Setophaga petechia"  # le premier choix mondial de BioCLIP...
    assert d["sci"] == "Phylloscopus collybita" and d["rank"] == "espèce"  # ... mais le carnet garde l'espèce de France
    assert d["confidence"] == "probable"
    assert [c["sci"] for c in d["rejected_out_of_range"]] == ["Setophaga petechia"]


def test_bioclip_hesite_entre_trois_huppes(identifie):
    d = identifie({"Upupa epops": 0.3, "Upupa africana": 0.3, "Upupa marginata": 0.3})
    assert (d["sci"], d["rank"], d["confidence"]) == ("Upupa epops", "espèce", "probable")


@pytest.mark.parametrize("lieu, attendu, autre", [(CAMARGUE, "Pyrgus malvoides", "Pyrgus malvae"),
                                                  (ALSACE, "Pyrgus malvae", "Pyrgus malvoides")])
def test_le_lieu_departage_deux_especes_jumelles(identifie, lieu, attendu, autre):
    d = identifie({"Pyrgus malvoides": 0.45, "Pyrgus malvae": 0.45}, lieu=lieu)
    assert d["sci"] == attendu and d["alternatives"][0] == autre


def test_genre_renomme_retrouve(identifie):
    d = identifie({"Fauvettus undata": 0.9})
    assert d["sci"] == "Curruca undata" and d["rank"] == "espèce"
    assert identifie.pid.renamed["Fauvettus undata"] == "Curruca undata"
    assert "Fauvettus undata" not in [c["sci"] for c in d["rejected_out_of_range"]]  # un ancien nom, pas une espèce d'ailleurs


def test_remonte_au_genre(identifie):
    d = identifie({"Viola fausse": 0.25, "Viola inventee": 0.2, "Viola imaginaire": 0.2})
    assert (d["sci"], d["rank"], d["confidence"]) == ("Viola", "genre", "probable")
    assert d["group"] == "Plantae"  # « Archaeplastida » chez BioCLIP


def test_remonte_a_la_famille(identifie):
    d = identifie({"Apteryx australis": 0.5, "Apteryx owenii": 0.4})
    assert (d["sci"], d["rank"], d["confidence"]) == ("Apterygidae", "famille", "à confirmer")


# ---------- chants ----------

def _det(sci, conf, start, prevu=True):
    return {"scientific_name": sci, "common_name": sci, "confidence": conf, "start_time": start, "end_time": start + 3,
            "is_predicted_for_location_and_date": prevu}


@pytest.fixture
def faux_birdnet(monkeypatch):
    """Faux BirdNET : renvoie des détections fixées pour chaque enregistrement et note ce qu'on lui donne."""
    recus, par_fichier = [], {}

    class Recording:
        def __init__(self, analyzer, path, lat, lon, date, min_conf, return_all_detections):
            with wave.open(path) as w:
                recus.append({"rate": w.getframerate(), "channels": w.getnchannels(), "lat": lat, "date": date,
                              "min_conf": min_conf})
            self.i = int(path.rsplit("/", 1)[-1].rsplit("\\", 1)[-1].split(".")[0])

        def analyze(self):
            self.detections = par_fichier[self.i]

    analyzer = types.ModuleType("birdnetlib.analyzer")
    analyzer.Analyzer = lambda: "analyseur"
    lib = types.ModuleType("birdnetlib")
    lib.Recording, lib.analyzer = Recording, analyzer
    monkeypatch.setitem(sys.modules, "birdnetlib", lib)
    monkeypatch.setitem(sys.modules, "birdnetlib.analyzer", analyzer)
    return recus, par_fichier


def test_ecoute_des_chants(faux_birdnet):
    recus, par_fichier = faux_birdnet
    t0 = dt.datetime(2026, 5, 24, 8, 0)
    sons = [Media("son", FONTAINEBLEAU / "sons" / "REC_20230518_103112.mp3", t0, *CAMARGUE),
            Media("son", FONTAINEBLEAU / "sons" / "REC_20230518_150650.mp3", t0 + dt.timedelta(minutes=20), *CAMARGUE),
            Media("son", FONTAINEBLEAU / "sons" / "REC_20230518_121405.mp3", t0 + dt.timedelta(minutes=40), *CAMARGUE)]
    par_fichier[0] = [_det("Ichthyaetus melanocephalus", 0.8, 0, prevu=False),  # rare ici pour BirdNET, mais vue en Camargue
                      _det("Larus smithsonianus", 0.9, 3, prevu=False),  # égaré d'Amérique
                      _det("Corvus monedula", 0.5, 6),  # ancien nom
                      _det("Upupa epops", 0.3, 0), _det("Upupa epops", 0.75, 3)]
    par_fichier[1] = [_det("Upupa epops", 0.6, 0)]
    par_fichier[2] = [_det("Fringilla coelebs", 0.2, 0), _det("Turdus merula", 0.18, 3)]  # rien de net dans ce fichier
    heard = birds.BirdListener().listen(sons, *CAMARGUE, t0.date(), min_conf=0.25)

    assert all(r["rate"] == 48000 and r["channels"] == 1 for r in recus)  # converti pour BirdNET
    assert recus[0]["min_conf"] == 0.15  # tout est lu, le tri vient ensuite
    got = {h["sci"]: h for h in heard}
    assert set(got) == {"Ichthyaetus melanocephalus", "Coloeus monedula", "Upupa epops", "Fringilla coelebs"}
    assert got["Ichthyaetus melanocephalus"]["confidence"] == "sûr"
    assert got["Coloeus monedula"]["confidence"] == "probable"
    huppe = got["Upupa epops"]
    assert huppe["best"] == 0.75 and huppe["confidence"] == "sûr"
    assert [d["conf"] for d in huppe["detections"]] == [0.75, 0.6, 0.3]  # la meilleure d'abord
    assert huppe["time"] == t0 and huppe["media"] is sons[0]
    pinson = got["Fringilla coelebs"]  # seule la meilleure piste d'un fichier sans rien de net, à confirmer
    assert (pinson["best"], pinson["confidence"]) == (0.2, "à confirmer")
    assert [h["time"] for h in heard] == sorted(h["time"] for h in heard)
