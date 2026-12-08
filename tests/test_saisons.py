"""Le même sentier à deux saisons : reconnaître le sentier dans la collection, comparer, écrire la page."""
import datetime as dt
import json
import sys

import pytest
from bs4 import BeautifulSoup
from PIL import Image

from carnet import collection, partage, render, saisons

MAI = dt.datetime(2023, 5, 18, 10, 24)
OCTOBRE = dt.datetime(2023, 10, 7, 13, 44)
LAT = 48.41


def sentier(lon0=2.62, lon1=2.66, lat=LAT, n=40):
    """Un chemin tout droit d'ouest en est (3 km à cette latitude), un point tous les 75 m."""
    return [(lat, lon0 + (lon1 - lon0) * i / (n - 1)) for i in range(n)]


class Balades:
    """Une collection neuve, et des balades rangées comme le fait l'agent : chemin suivi, position de chaque observation."""

    def __init__(self, tmp):
        self.tmp, self.dossier = tmp, tmp / "collection"
        self.aquarelle, self.chant = tmp / "aquarelle.webp", tmp / "chant.mp3"
        Image.new("RGBA", (800, 600), (120, 160, 90, 255)).save(self.aquarelle)
        self.chant.write_bytes(b"ID3\x04\x00\x00\x00\x00\x00\x00" + bytes(400))

    def entree(self, n, sci, fr, lon, kind="photo", conf="sûr", rank="espèce", group="Plante", lat=LAT, near=None):
        e = {"n": n, "sci": sci, "fr": fr, "kind": kind, "confidence": conf, "rank": rank, "group": group,
             "time": f"{9 + n} h 00", "near": near, "lat": lat, "lon": lon, "image": str(self.aquarelle)}
        if "son" in kind:
            e["audio"] = str(self.chant)
        return e

    def ranger(self, debut, chemin, *entries, lieu="Forêt de Fontainebleau", nom=None):
        sortie = self.tmp / (nom or debut.strftime("%Y%m%d"))
        sortie.mkdir(exist_ok=True)
        c = {"titre": f"Balade à {lieu}", "lieu": lieu, "km": 3.0, "duree": "3 h 00", "carte": {"chemin": chemin},
             "entries": [dict(e) for e in entries]}
        collection.noter(c, debut, sortie / "carnet.html", self.dossier)
        return c, sortie

    def mai(self, chemin=None):
        return self.ranger(MAI, chemin or sentier(),
                           self.entree(1, "Oriolus oriolus", "Loriot d'Europe", 2.625, kind="son", group="Oiseau"),
                           self.entree(2, "Aquilegia vulgaris", "Ancolie commune", 2.640, near="Franchard"),
                           self.entree(3, "Dryocopus martius", "Pic noir", 2.655, kind="son", group="Oiseau"),
                           self.entree(4, "Viola canina", "Violette des chiens", 2.658, conf="à confirmer"))

    def octobre(self, chemin=None, debut=OCTOBRE):
        return self.ranger(debut, chemin or sentier(lat=LAT + 0.0008),  # 90 m plus au nord : le même sentier
                           self.entree(1, "Amanita citrina", "Amanite citrine", 2.6405, lat=LAT + 0.0008, group="Champignon",
                                       near="Franchard"),
                           self.entree(2, "Turdus merula", "Merle noir", 2.645, kind="son", group="Oiseau"),
                           self.entree(3, "Dryocopus martius", "Pic noir", 2.654, kind="son", group="Oiseau"),
                           self.entree(4, "Russula", "Russule", 2.630, rank="genre", group="Champignon"),
                           self.entree(5, "Boletaceae", "Champignon", 2.633, rank="famille", group="Champignon"))


@pytest.fixture
def b(tmp_path):
    return Balades(tmp_path)


def test_kilometres_en_commun():
    a = sentier()
    assert saisons.longueur_km(a) == pytest.approx(2.95, abs=0.05)
    assert saisons.commun_km(sentier(lat=LAT + 0.0008), a) == pytest.approx(2.95, abs=0.05)  # 90 m à côté
    assert saisons.commun_km(sentier(lat=LAT + 0.005), a) == 0  # 550 m à côté : un autre sentier
    # à moitié sur le même sentier : seule la moitié compte
    assert saisons.commun_km(sentier(2.64, 2.68), a) == pytest.approx(1.6, abs=0.1)
    assert saisons.commun_km([(LAT, 2.62)], a) == 0 and saisons.commun_km(a, []) == 0


def test_la_collection_garde_le_chemin_et_les_positions(b):
    b.mai()
    b.octobre()
    mai, octobre = collection._charge(b.dossier)
    assert len(mai["chemin"]) == 40 and mai["chemin"][0] == [LAT, 2.62]
    assert {o["sci"]: (o["n"], o["lon"]) for o in mai["obs"]}["Aquilegia vulgaris"] == (2, 2.640)
    # un genre ou une famille n'est pas une espèce de plus : à part, pour la comparaison seulement
    assert [o["sci"] for o in octobre["obs"]] == ["Amanita citrina", "Turdus merula", "Dryocopus martius"]
    assert [(o["sci"], o["rank"]) for o in octobre["autres"]] == [("Russula", "genre"), ("Boletaceae", "famille")]
    assert collection.resume(b.dossier)["totaux"]["especes"] == 5  # rien de changé pour « Ma collection »


def test_le_meme_sentier_et_pas_un_autre(b):
    b.mai()
    b.ranger(dt.datetime(2024, 5, 20, 9, 0), sentier(lat=LAT + 0.05), b.entree(1, "Viola canina", "Violette", 2.63, lat=LAT + 0.05))
    b.octobre()
    balades = collection._charge(b.dossier)
    autre, km = saisons.meme_sentier(balades, "2023-10-07T13:44")
    assert autre["id"] == "2023-05-18T10:24" and km == pytest.approx(2.95, abs=0.05)
    assert saisons.meme_sentier(balades, "2024-05-20T09:00") is None  # 5 km plus au nord
    # une balade du même mois et une d'un autre mois sur le même sentier : l'autre saison d'abord
    b.ranger(dt.datetime(2022, 10, 2, 9, 0), sentier(), b.entree(1, "Amanita citrina", "Amanite citrine", 2.64))
    autre, _ = saisons.meme_sentier(collection._charge(b.dossier), "2023-10-07T13:44")
    assert autre["id"] == "2023-05-18T10:24"
    # moins d'un kilomètre en commun : pas le même sentier
    b.ranger(dt.datetime(2025, 3, 1, 9, 0), sentier(2.655, 2.70), b.entree(1, "Viola canina", "Violette", 2.66))
    assert saisons.meme_sentier(collection._charge(b.dossier), "2025-03-01T09:00") is None


def test_comparer_deux_saisons(b, cl):
    b.mai()
    b.octobre()
    s = saisons.comparer(b.dossier, "2023-10-07T13:44", cl=cl)
    assert (s["a"]["date"], s["a"]["mois"], s["b"]["date"], s["b"]["mois"]) == ("18 mai 2023", "mai", "7 octobre 2023", "octobre")
    assert s["titre"] == "Le même sentier, en mai et en octobre" and s["commun_km"] == pytest.approx(3.0, abs=0.1)
    assert [x["sci"] for x in s["communes"]] == ["Dryocopus martius"]
    # « à confirmer » ne compte pas ; une famille est trop vague pour manquer à l'autre saison
    assert [o["sci"] for o in s["seulement_a"]] == ["Oriolus oriolus", "Aquilegia vulgaris"]
    assert {o["sci"] for o in s["seulement_b"]} == {"Amanita citrina", "Turdus merula", "Russula"}
    sb = {o["sci"]: o for o in s["seulement_b"]}
    # ce que dit la saison, d'après la part des observations faites en France chaque mois
    loriot = s["seulement_a"][0]
    assert loriot["saison"] == "hors saison"
    assert loriot["phrase"].startswith("Hors saison en octobre : 0,1 % de ses observations en France sont faites en octobre, ")
    assert sb["Amanita citrina"]["saison"] == "hors saison" and sb["Russula"]["saison"] == "hors saison"  # un genre aussi
    assert sb["Turdus merula"]["saison"] == "toujours là"
    assert sb["Turdus merula"]["phrase"].startswith("Toujours là en mai, mais pas dans ce carnet : ")
    assert [o["saison"] for o in s["seulement_b"]][-1] == "toujours là"  # ce que la saison explique d'abord
    assert (s["hors_a"], s["hors_b"]) == (2, 2)
    # au même endroit : l'ancolie de mai et l'amanite d'octobre, à 100 m ; le pic noir des deux saisons aussi
    p = s["paires"][0]
    assert (p["a"]["sci"], p["b"]["sci"], p["m"], p["lieu"], p["i"]) == ("Aquilegia vulgaris", "Amanita citrina", 100, "Franchard", 1)
    assert len(s["paires"]) <= saisons.PAIRES
    g = {x["groupe"]: (x["a"], x["b"]) for x in s["groupes"]}
    assert g == {"Oiseaux": (2, 2), "Plantes": (1, 0), "Champignons": (0, 3)}
    json.dumps(s)  # prête pour une autre interface


def test_pas_de_comparaison(b):
    b.mai()
    assert saisons.comparer(b.dossier, "2023-05-18T10:24") is None  # seule balade
    assert saisons.comparer(b.dossier, "1999-01-01T00:00") is None
    # une balade rangée avant cette version : pas de chemin, pas de comparaison, pas d'erreur
    f = b.dossier / "collection.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    data["balades"].append({"id": "2022-10-02T09:00", "titre": "x", "lieu": "", "km": 3, "duree": "1 h", "carnet": "x", "obs": []})
    f.write_text(json.dumps(data), encoding="utf-8")
    assert saisons.comparer(b.dossier, "2022-10-02T09:00") is None
    assert saisons.comparer(b.dossier, "2023-05-18T10:24", "2022-10-02T09:00") is None


def test_l_agent_reconnait_le_sentier(b, cl):
    b.mai()
    c, sortie = b.octobre()
    detail = saisons.noter(c, OCTOBRE, sortie / "carnet.html", b.dossier, cache=b.tmp / "cache", online=False)
    assert detail.startswith("3,0 km de cette balade longent ta balade du 18 mai 2023 (Forêt de Fontainebleau) : "
                             "je compare les deux saisons — 1 espèce aux deux, 2 seulement en mai, 3 seulement en octobre ; "
                             "2 des 2 de mai sont hors saison en octobre, 2 des 3 d'octobre hors saison en mai ; ")
    assert c["saisons"] == {"page": "saisons.html", "chiffre": "3,0 km", "texte": "déjà parcourus le 18 mai 2023",
                            "avec": "18 mai 2023"}
    e = {x["sci"]: x for x in c["entries"]}
    assert e["Amanita citrina"]["meme_endroit"] == "Au même endroit le 18 mai 2023 : Ancolie commune, à 100 m d'ici"
    page = sortie / "saisons.html"
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    assert soup.h1.get_text() == "Le même sentier, en mai et en octobre"
    assert len(soup.select(".paire")) == len(saisons.comparer(b.dossier, "2023-10-07T13:44", cl=cl)["paires"]) > 0
    assert soup.select_one(".map-frame svg.carte") is not None  # les deux chemins, même sans tuiles en cache
    assert [a["href"] for a in soup.select(".carnets a")] == ["../20230518/carnet.html", "carnet.html"]
    assert "Hors saison en octobre" in soup.get_text() and "data:image/webp;base64," in str(soup)
    assert soup.select(".recit")[0].get_text().startswith("Même sentier, autre saison : 3,0 km parcourus deux fois")
    # la balade de mai relancée après coup trouve celle d'octobre : « parcourus aussi »
    c2, sortie2 = b.mai()
    saisons.noter(c2, MAI, sortie2 / "carnet.html", b.dossier, cache=b.tmp / "cache", online=False)
    assert c2["saisons"]["texte"] == "parcourus aussi le 7 octobre 2023"


def test_rien_a_comparer(b):
    c, sortie = b.mai()
    assert saisons.noter(c, MAI, sortie / "carnet.html", b.dossier, online=False) is None  # collection d'une seule balade
    c, sortie = b.ranger(dt.datetime(2024, 5, 20, 9, 0), sentier(lat=LAT + 0.05), b.entree(1, "Viola canina", "Violette", 2.63))
    detail = saisons.noter(c, dt.datetime(2024, 5, 20, 9, 0), sortie / "carnet.html", b.dossier, online=False)
    assert detail == "ta seule autre balade ne suit pas ces sentiers" and "saisons" not in c
    assert not (sortie / "saisons.html").exists()


class FauxModele:
    kind = "ollama"

    def __init__(self, texte):
        self.texte, self.demandes = texte, []

    def chat(self, system, user, max_tokens=160, temperature=0.6):
        self.demandes.append(user)
        return self.texte


def test_le_recit_ne_dit_que_les_faits(b, cl):
    b.mai()
    b.octobre()
    s = saisons.comparer(b.dossier, "2023-10-07T13:44", cl=cl)
    f = saisons.faits(s)
    assert "- Seulement en mai : Loriot d'Europe, Ancolie commune" in f and "Au même endroit (Franchard)" in f
    m = FauxModele("En mai, le loriot et l'ancolie ; en octobre, l'amanite citrine. Le sentier comptait 42 chênes.")
    texte, retirees = saisons.recit(s, m)
    assert texte == "En mai, le loriot et l'ancolie ; en octobre, l'amanite citrine." and retirees == 1
    assert m.demandes[0].startswith(f)
    # le modèle ne répond que par des chiffres inventés : la phrase type
    texte, _ = saisons.recit(s, FauxModele("Il y avait 12 cerfs."))
    assert texte.startswith("Même sentier, autre saison : 3,0 km parcourus deux fois, en mai puis en octobre.")


def test_le_carnet_et_sa_copie(b, tmp_path):
    b.mai()
    c, sortie = b.octobre()
    saisons.noter(c, OCTOBRE, sortie / "carnet.html", b.dossier, online=False)
    c.update(date="samedi 7 octobre 2023", debut="13 h 44", fin="18 h 24", n_photo=2, n_son=2, recit="", mot="",
             journal=[], carte={"svg": "<svg></svg>", "km": 3.0}, modeles={"oiseaux": "BirdNET", "photos": "BioCLIP", "texte": "aucun"})
    for e in c["entries"]:
        e.update(note="", how="")
    page = sortie / "carnet.html"
    render.render(c, str(page))
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    tampon = soup.select_one("a.stat.saison")
    assert tampon["href"] == "saisons.html" and tampon.get_text(" ", strip=True) == "3,0 km déjà parcourus le 18 mai 2023"
    assert soup.select_one("a.meme-endroit")["href"] == "saisons.html#endroits"
    # imprimé : le tampon reste, sans lien
    render.render(c, str(tmp_path / "pdf.html"), pdf=True)
    imprime = BeautifulSoup((tmp_path / "pdf.html").read_text(encoding="utf-8"), "html.parser")
    assert imprime.select_one("span.stat.saison") and not imprime.select("a.stat.saison, a.meme-endroit")
    # la copie pour un ami : la page des deux saisons reste chez l'auteur, le tampon reste sans lien
    copie, notes = partage.pour_un_ami(page.read_text(encoding="utf-8"))
    ami = BeautifulSoup(copie, "html.parser")
    assert ami.select_one("span.stat.saison") and not ami.select("a.stat.saison, a.meme-endroit")
    assert ami.select_one("p.meme-endroit").get_text() == "Au même endroit le 18 mai 2023 : Ancolie commune, à 100 m d'ici"
    assert "liens vers la page des deux saisons enlevés : elle reste chez l'auteur" in notes


def test_en_ligne_de_commande(b, tmp_path, monkeypatch, capsys):
    b.mai()
    b.octobre()
    out = tmp_path / "publie" / "saisons.html"
    monkeypatch.setattr(sys, "argv", ["carnet.saisons", "--collection", str(b.dossier), "--balade", "2023-10-07",
                                      "--avec", "2023-05-18", "--sortie", str(out), "--hors-ligne",
                                      "--cache", str(tmp_path / "cache"), "--lien", "2023-05-18=fontainebleau-8b.html"])
    saisons.main()
    soup = BeautifulSoup(out.read_text(encoding="utf-8"), "html.parser")
    assert soup.select(".carnets a")[0]["href"] == "fontainebleau-8b.html"
    monkeypatch.setattr(sys, "argv", ["carnet.saisons", "--collection", str(b.dossier), "--balade", "2030-01-01"])
    with pytest.raises(SystemExit, match="Balade introuvable"):
        saisons.main()


def test_le_recit_s_arrete_aux_phrases_finies():
    # le modèle a fini son récit puis enchaîne sur une liste, coupée par la limite de jetons
    t = ("La Roche-Éponge en mai s'anime du rossignol, en octobre des champignons. Le pic noir est le seul des deux saisons. "
         "Pic noir, Sceau-de-Salomon odorant, Rossignol philomèle, Laccaire améthyste, Bolet orangé des chênes, Amanite citrine, "
         "Épeire diadème, Mycène rose, Hypholome en touffe, Géotrupe des bois. Mai 2023 : 6 oiseaux, 7 plantes, 2 papillons,")
    assert saisons.phrases_entieres(t) == ("La Roche-Éponge en mai s'anime du rossignol, en octobre des champignons. "
                                           "Le pic noir est le seul des deux saisons.")
    assert saisons.phrases_entieres("Une phrase sans fin") == ""


def test_les_chants_des_deux_saisons(b, tmp_path):
    """Chaque espèce entendue garde son chant sur la page des deux saisons : celui de mai et celui d'octobre."""
    b.mai()
    b.octobre()
    s = saisons.comparer(b.dossier, "2023-10-07T13:44")
    pic = s["communes"][0]
    assert pic["a"]["chant_chemin"].endswith("2023-05-18T1024_Dryocopus_martius.mp3")
    assert pic["b"]["chant_chemin"].endswith("2023-10-07T1344_Dryocopus_martius.mp3")
    saisons.page(s, tmp_path / "saisons.html", cache=tmp_path / "cache", online=False, texte="Deux saisons.")
    soup = BeautifulSoup((tmp_path / "saisons.html").read_text(encoding="utf-8"), "html.parser")
    assert [x["data-nom"] for x in soup.select(".communes button.ecoute.petit")] == ["Pic noir, mai", "Pic noir, octobre"]
    seules = [x["data-nom"] for x in soup.select("article.sp .art button.ecoute")]
    assert seules == ["Loriot d'Europe", "Merle noir"]  # les plantes et les champignons n'ont pas de chant
    assert all(x["data-src"].startswith("data:audio/mpeg;base64,") for x in soup.select("button.ecoute"))
