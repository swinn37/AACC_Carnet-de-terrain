"""Les espèces à protéger : ce que disent la loi et les listes rouges là où l'espèce a été vue (données INPN embarquées,
hors ligne), l'alerte sur sa planche, en français et en anglais, et sa position gardée secrète dans la copie à envoyer
et dans l'export pour la science."""
import copy
import datetime as dt
import re
import shutil
import zipfile

import pytest
from bs4 import BeautifulSoup

from carnet import anglais, partage, render, sciences, statuts
from conftest import FONTAINEBLEAU
from test_rendu import carnet  # noqa: F401  (la balade figée de Fontainebleau : huppe, alouette lulu...)

FONTAINEBLEAU_GPS = (48.4, 2.7)
CAMARGUE_GPS = (43.45, 4.58)
NEOUVIELLE_GPS = (42.83, 0.17)


def test_le_departement_de_la_balade():
    assert statuts.departement(*FONTAINEBLEAU_GPS) == "77"
    assert statuts.departement(*CAMARGUE_GPS) == "13"
    assert statuts.departement(*NEOUVIELLE_GPS) == "65"
    assert statuts.departement(41.9, 8.7) == "2A"
    # hors de France métropolitaine (Genève, Londres) ou en mer : aucun texte français ne s'applique
    assert statuts.departement(46.2, 6.15) is None
    assert statuts.departement(51.5, -0.1) is None
    assert statuts.departement(43.0, 5.0) is None
    assert statuts.departement(None, None) is None
    assert statuts.zones("77") == ["FR", "FR-J", "FR-77"]
    assert statuts.zones("13") == ["FR", "FR-U", "FR-13"]
    assert statuts.zones("65") == ["FR", "FR-OCC", "FR-N", "FR-65"]


def test_les_niveaux_d_apres_les_textes():
    # en danger sur la liste rouge des nicheurs d'Île-de-France : l'alerte, et sa position ne se partage pas
    s = statuts.statut("Lullula arborea", *FONTAINEBLEAU_GPS, mois=5)
    assert (s["niveau"], s["sensible"], s["tampon"]) == ("alerte", True, "Menacée dans la région")
    assert s["resume"] == "En danger sur la liste rouge des oiseaux nicheurs d'Île-de-France"
    assert any(p["type"] == "PN" and p["code"] == "NO3" for p in s["protections"])
    assert s["sens"][0]["texte"].startswith("Protégée en France : la loi interdit de la tuer, de la capturer")
    assert s["sens"][0]["source"] == "arrêté du 29 octobre 2009, article 3" and s["sens"][0]["url"].startswith("https://")
    assert s["loi"].startswith("Ne pas respecter cette protection est un délit")
    # en mai, la saison des nids passe en tête de ce qu'il faut faire ; en octobre, non
    assert s["faire"][0].startswith("C'est la saison des nids")
    assert not statuts.statut("Lullula arborea", *FONTAINEBLEAU_GPS, mois=10)["faire"][0].startswith("C'est la saison")
    assert statuts.FAIRE_SENSIBLE in s["faire"] and statuts.EVITER_SENSIBLE in s["eviter"]
    # protégé comme presque tous les oiseaux, sans plus : une ligne, sans encadré
    s = statuts.statut("Fringilla coelebs", *FONTAINEBLEAU_GPS, mois=5)
    assert (s["niveau"], s["sensible"], s["listes"]) == ("info", False, [])
    assert s["info"]["texte"].startswith("Protégée en France, comme la plupart des oiseaux sauvages : on l'observe")
    # quasi menacé en Provence-Alpes-Côte d'Azur : l'attention, sa position reste
    s = statuts.statut("Luscinia megarhynchos", *CAMARGUE_GPS, mois=5)
    assert (s["niveau"], s["sensible"]) == ("attention", False)
    assert s["resume"] == "Quasi menacée sur la liste rouge des oiseaux nicheurs de Provence-Alpes-Côte d'Azur"
    # un papillon protégé (la protection est rare chez les insectes) ; un oiseau sur la liste des espèces sensibles
    apollon = statuts.statut("Parnassius apollo", *NEOUVIELLE_GPS, mois=7)
    assert apollon["niveau"] == "alerte" and apollon["famille"] == "insecte"
    assert "Photographie-le posé, sans le capturer." in apollon["faire"]
    chocard = statuts.statut("Pyrrhocorax graculus", *NEOUVIELLE_GPS, mois=7)
    assert (chocard["niveau"], chocard["tampon"], chocard["sinp"]) == ("alerte", "Espèce sensible", ["FR-N"])
    assert any("sa localisation précise ne se diffuse pas" in x["texte"] for x in chocard["sens"])
    # rien à dire, ou hors de France
    assert statuts.statut("Polygonatum odoratum", *FONTAINEBLEAU_GPS, mois=5) is None
    assert statuts.statut("Lullula arborea", 46.2, 6.15, mois=5) is None
    assert statuts.statut("Espèce inventée", *FONTAINEBLEAU_GPS) is None


def test_sur_les_planches_d_une_balade():
    entries = [
        {"n": 1, "sci": "Lullula arborea", "fr": "Alouette lulu", "rank": "espèce", "confidence": "sûr"},
        {"n": 2, "sci": "Upupa epops", "fr": "Huppe fasciée", "rank": "espèce", "confidence": "probable"},
        {"n": 3, "sci": "Fringilla", "fr": "Fringilla", "rank": "genre", "confidence": "sûr", "piste": "Fringilla coelebs"},
        {"n": 4, "sci": "Polygonatum odoratum", "fr": "Sceau-de-Salomon odorant", "rank": "espèce", "confidence": "sûr"},
        {"n": 5, "sci": "Aves", "fr": "Oiseau", "rank": "classe", "confidence": "sûr"},
        # sa propre position, hors de France : rien
        {"n": 6, "sci": "Upupa epops", "fr": "Huppe fasciée", "rank": "espèce", "confidence": "sûr", "lat": 46.2, "lon": 6.15},
    ]
    b = statuts.pour_le_carnet(entries, *FONTAINEBLEAU_GPS, 5)
    assert (b["alertes"], b["attention"], b["info"], b["departement"]) == ([1, 2], [], [3], "77")
    assert entries[0]["statut"]["si"] is False
    # nommée avec doute, ou au genre seulement (d'après sa piste) : au conditionnel, confirmer d'abord
    assert entries[1]["statut"]["si"] is True and entries[1]["statut"]["faire"][0] == statuts.FAIRE_SI
    assert entries[2]["statut"]["si"] is True
    assert all("statut" not in e for e in entries[3:])
    detail = statuts.bilan(entries, b)
    assert detail == ("2 à protéger : Alouette lulu (menacée dans la région), Huppe fasciée (menacée dans la région, "
                      "à confirmer) ; 1 autre protégée par la loi, comme presque toutes celles de leur groupe ; je floute "
                      "la position de 2 espèces dans ce qui se partage")
    assert statuts.bilan([], statuts.pour_le_carnet([], 46.2, 6.15, 5)).startswith("balade hors de France métropolitaine")
    assert statuts.bilan(entries[3:5], {"departement": "77", "alertes": [], "attention": [], "info": []}) == \
        "aucune espèce protégée ni menacée dans ce carnet"


def test_chaque_phrase_a_son_anglais():
    """L'anglais de l'alerte vient d'un lexique (pas du modèle) : chaque conseil, interdiction, tampon et catégorie."""
    francais = ([x for faire, eviter in statuts.CONSEILS.values() for x in faire + eviter]
                + [t for _, t in statuts.SAISON.values()]
                + [statuts.FAIRE_SIGNALER, statuts.FAIRE_SENSIBLE, statuts.EVITER_SENSIBLE, statuts.FAIRE_SI])
    assert [x for x in francais if x not in anglais.A_FAIRE] == []
    assert set(statuts.INTERDIT) <= set(anglais.INTERDIT)
    assert set(statuts.TAMPONS) <= set(anglais.TAMPONS)
    assert set(statuts.CATEGORIES) <= set(anglais.LR) and set(statuts.SENS) <= set(anglais.LR_SENS)
    assert set(statuts.INFO) <= set(anglais.INFO) and set(statuts.COMME) <= set(anglais.COMME)
    s = statuts.statut("Lullula arborea", *FONTAINEBLEAU_GPS, mois=5)
    s["si"] = True
    s.update(statuts.phrases(s))
    en = anglais.statut(s)
    assert s["tampon"] == "Menacée dans la région"  # le français n'est pas touché
    assert en["tampon"] == "Threatened in the region"
    assert en["resume"] == "Endangered on the red list of breeding birds of Île-de-France"
    assert en["sens"][0] == {"texte": "Protected in France: the law forbids killing, catching or deliberately disturbing it, "
                                      "touching its eggs and nest, and destroying the places where it nests and rests.",
                             "source": "order of 29 October 2009, article 3", "url": s["sens"][0]["url"]}
    assert en["faire"][0].startswith("Get the identification confirmed first")
    assert en["loi"].startswith("Breaking this protection is an offence")
    texte = " ".join([en["resume"], en["loi"]] + [x["texte"] for x in en["sens"]] + en["faire"] + en["eviter"])
    assert not re.search(r"\b(?:la loi|Protégée|sur la liste|ne pas|une espèce|son nid)\b", texte)
    info = anglais.statut(statuts.statut("Fringilla coelebs", *FONTAINEBLEAU_GPS, mois=5))
    assert info["info"]["texte"] == ("Protected in France, like most wild birds: watch it without disturbing it, and leave "
                                     "its nest and eggs alone.")
    chocard = anglais.statut(statuts.statut("Pyrrhocorax graculus", *NEOUVIELLE_GPS, mois=7))
    assert "On the list of sensitive species of Midi-Pyrénées: its precise location is not made public." in \
        [x["texte"] for x in chocard["sens"]]


@pytest.fixture
def protege(carnet, tmp_path):  # noqa: F811
    """La balade figée, avec les statuts posés par l'agent, sa carte avec un repère par observation, sa voix et sa
    version anglaise."""
    carnet["proteger"] = statuts.pour_le_carnet(carnet["entries"], *FONTAINEBLEAU_GPS, 5)
    carnet["recit"] = ("J'ai entendu une huppe à 10 h 31. Une Alouette lulu chantait à 11 h 05 près du Rocher Canon. "
                       "Puis la pluie.")
    reperes = "".join(f'<g class="obs" data-u="0.{i}" data-n="{n}" data-h="{h}" data-x="1" data-y="2"><g class="repere" '
                      f'transform="translate(1,2)"><ellipse rx="13" ry="13"/><text y="5.5">{n}</text></g></g>'
                      for i, (n, h) in enumerate([("1", "10 h 24"), ("2·3", "10 h 31"), ("3", "11 h 05")]))
    carnet["carte"]["svg"] = carnet["carte"]["svg"].replace("</svg>", reperes + "</svg>")
    voix = shutil.copy(FONTAINEBLEAU / "sons" / "REC_20230518_103112.mp3", tmp_path / "voix.mp3")
    carnet["voix"] = {"couverture": voix}
    carnet["voix_min"] = 1
    for e in carnet["entries"]:
        e["voix"] = voix
    carnet["en"] = anglais.traduire(carnet, "none")
    out = tmp_path / "carnet.html"
    render.render(carnet, str(out))
    return carnet, out


def test_l_alerte_dans_le_carnet(protege):
    c, out = protege
    assert c["proteger"]["alertes"] == [2, 3]  # la huppe et l'alouette lulu, en danger en Île-de-France
    page = BeautifulSoup(out.read_text(encoding="utf-8"), "html.parser")
    fr, en = page.select("main")
    alouette = fr.select_one("#planche-3 details.alerte")
    assert alouette["data-sensible"] == "3" and alouette.has_attr("open")  # une alerte est ouverte d'office
    assert alouette.select_one(".tampon").get_text() == "Menacée dans la région"
    assert alouette.select_one(".si").get_text() == "si c’est bien elle"  # « à confirmer » : au conditionnel
    assert [h.get_text() for h in alouette.select("h4")] == ["À faire", "À éviter"]
    assert re.match(r"https://(www\.)?legifrance\.gouv\.fr/", alouette.select_one(".sens a")["href"])
    # la section « À protéger », et son tampon sur la couverture
    assert [li.select_one("b").get_text() for li in fr.select("#proteger li")] == ["Huppe fasciée", "Alouette lulu"]
    assert " ".join(fr.select_one("a.stat.proteger").get_text().split()) == "2 espèces à protéger"
    assert "floutée dans la copie à envoyer" in fr.select_one("#proteger .source").get_text()
    # en anglais : les mêmes encadrés, refaits d'après les données
    assert en.select_one("#en-planche-3 details.alerte .tampon").get_text() == "Threatened in the region"
    assert en.select_one("#en-planche-3 details.alerte .si").get_text() == "if the ID is right"
    assert " ".join(en.select_one("a.stat.proteger").get_text().split()) == "2 species to protect"
    assert [h.get_text() for h in en.select("#en-proteger h2")][0].startswith("To protect")
    assert anglais.manquants == set()


def test_la_copie_a_envoyer_garde_le_secret(protege):
    _, out = protege
    avant = out.read_text(encoding="utf-8")
    copie, notes = partage.pour_un_ami(avant)
    assert notes[0] == ("position des espèces à protéger gardée secrète (planches n° 2, 3) : heure, lieu-dit, repère sur "
                        "la carte, phrases du récit qui les nomment")
    page = BeautifulSoup(copie, "html.parser")
    for pre in ("", "en-"):
        alouette = page.select_one(f"#{pre}planche-3")
        assert alouette.select_one(".when").get_text() == ("lieu gardé secret" if not pre else "location kept secret")
        assert "11 h 05" not in alouette.get_text() and "11:05" not in alouette.get_text()
        assert "Rocher Canon" not in alouette.get_text()
        assert not alouette.has_attr("data-voix")  # la voix lirait l'heure
    assert page.select_one("#planche-1").has_attr("data-voix")  # les autres planches gardent leur voix, leur heure
    assert page.select_one("#planche-1 .when").get_text(" ") == "10 h 24 Mare aux Fées"
    assert page.select_one("#planche-3 .note").get_text() == "Entendue, son chant a été enregistré."
    # sur la carte : plus de repère pour l'alouette (2 et 3 aussi, quand ils partagent un repère avec une autre)
    assert [g["data-n"] for g in page.select("g.obs")] == ["1"]
    assert [t.get_text() for t in page.select("g.obs text")] == ["1"]
    # le récit perd les phrases qui la nomment (et la huppe, à protéger elle aussi) ; sa voix se tait
    assert page.select_one("main .recit").get_text() == "Puis la pluie."
    assert not page.select_one("header.cover").has_attr("data-voix")
    # une copie sans espèce à protéger n'est pas touchée
    sans = re.sub(r'\sdata-sensible="\d+"', "", avant)
    assert partage.masquer_sensibles(sans) == (sans, [])


def test_dossiers_journal_et_questions_sans_l_heure():
    page = ('<article class="plate son" id="planche-3"><span class="when">11 h 05<br>Rocher Canon</span>'
            '<div class="name">Alouette lulu</div>'
            '<p class="note">À 11 h 05, son chant a inspiré un compositeur.</p><details data-sensible="3"></details></article>'
            '<article class="dossier confirme" id="enquete-1"><div class="haut"><span>chant de 11 h 05</span>'
            '<a href="#planche-3">planche n° 3 ↑</a></div></article>'
            '<article class="dossier confirme" id="enquete-2"><div class="haut"><span>photo de 10 h 31</span>'
            '<a href="#planche-2">planche n° 2 ↑</a></div></article>'
            '<section class="bilan" id="bilan" data-voix="data:audio/mpeg;base64,AA" data-quoi="Le bilan de la balade">'
            '<button type="button" class="ecouter-bilan">▶ Écouter le bilan</button><ol class="moments">'
            '<li><a class="moment m-premiere" href="#planche-3"><span class="quand">11 h 05 · Rocher Canon</span></a></li>'
            '<li><a class="moment m-chant" href="#planche-2"><span class="quand">10 h 31 · Mare aux Fées</span></a></li></ol></section>'
            '<section class="journal"><li>Alouette lulu ? (11 h 05) · je conclus</li><li>Huppe ? (10 h 31)</li>'
            '<li>Je fais le bilan<br>retenus : 11 h 05 Alouette lulu (première fois), 10 h 31 Huppe (son chant)</li></section>'
            '<ul class="questions"><li>11 h 05, chant : je proposais Alouette lulu</li></ul>')
    copie, sens = partage.masquer_sensibles(page)
    assert sens == [3]
    assert '<p class="note">Son chant a inspiré un compositeur.</p>' in copie
    assert "<span>chant</span>" in copie and "<span>photo de 10 h 31</span>" in copie
    assert "Alouette lulu ? · je conclus" in copie and "Huppe ? (10 h 31)" in copie
    assert "<li>chant : je proposais" in copie
    # le bilan : son moment fort sans heure ni lieu-dit, et sa voix se tait (elle les lit)
    assert '<span class="quand">lieu gardé secret</span>' in copie and "10 h 31 · Mare aux Fées" in copie
    assert "data-voix" not in copie and "ecouter-bilan" not in copie
    assert "retenus : … Alouette lulu (première fois), 10 h 31 Huppe (son chant)" in copie
    assert "11 h 05" not in copie and "Rocher Canon" not in copie


def _obs(n, sci, lat=48.4, lon=2.7, **kw):
    return {"n": n, "sci": sci, "fr": kw.pop("fr", ""), "rank": "espèce", "kind": "photo", "confidence": "sûr",
            "how": "BioCLIP 2, score 0,91", "near": kw.pop("near", None), "piste": "", "groupe": "Oiseau",
            "quand": dt.datetime(2026, 5, 24, 9, n, tzinfo=dt.timezone(dt.timedelta(hours=2))), "lat": lat, "lon": lon,
            "fichiers": kw.pop("fichiers", []), **kw}


def test_l_export_pour_la_science_floute_la_position(tmp_path):
    from conftest import write_photo
    photo = write_photo(tmp_path / "IMG_1.jpg", lat=48.41234, lon=2.71234)
    autre = write_photo(tmp_path / "IMG_2.jpg", lat=48.41, lon=2.71)
    obs = [_obs(1, "Lullula arborea", 48.41234, 2.71234, fr="Alouette lulu", near="Rocher Canon", fichiers=[photo]),
           _obs(2, "Fringilla coelebs", 48.41, 2.71, fr="Pinson des arbres", near="Mare aux Fées", fichiers=[autre])]
    # sans « sensible » (un carnet.json d'avant les statuts) : relu ici, d'après les textes
    assert [sciences.sensible(o) for o in obs] == [True, False]
    r = sciences.exporter(copy.deepcopy(obs), tmp_path / "sci", lieu="Forêt de Fontainebleau")
    assert (r["pretes"], r["sensibles"]) == (2, 1)
    assert "1 à protéger, position masquée" in sciences.resume(r)
    with zipfile.ZipFile(tmp_path / "sci" / "darwin-core.zip") as z:
        lignes = z.read("occurrence.txt").decode("utf-8").splitlines()
    termes = lignes[0].split("\t")
    alouette, pinson = (dict(zip(termes, x.split("\t"))) for x in lignes[1:])
    assert (alouette["decimalLatitude"], alouette["decimalLongitude"]) == ("48.4", "2.7")
    assert alouette["coordinateUncertaintyInMeters"] == "6700"  # la demi-diagonale de la maille, à 48° N
    assert alouette["locality"] == "Forêt de Fontainebleau"  # le lieu-dit est retenu
    assert alouette["dataGeneralizations"].startswith("coordonnées arrondies à 0,1°")
    assert alouette["informationWithheld"].startswith("position précise et lieu-dit")
    assert (pinson["decimalLatitude"], pinson["locality"]) == ("48.410000", "Mare aux Fées, Forêt de Fontainebleau")
    assert pinson["coordinateUncertaintyInMeters"] == pinson["informationWithheld"] == ""
    # iNaturalist : la photo à protéger à part, avec la marche à suivre pour en masquer la position
    ina = tmp_path / "sci" / "inaturalist"
    assert [f.name for f in (ina / sciences.A_MASQUER).iterdir()] == ["Lullula arborea - 2026-05-24 09h01.jpg"]
    assert (ina / "Fringilla coelebs - 2026-05-24 09h02.jpg").is_file()
    mode = (tmp_path / "sci" / "LISEZ-MOI.txt").read_text(encoding="utf-8-sig")
    assert "« Masquée » (Obscured)" in mode and "espèce à protéger (voir plus haut)" in mode
    # le carnet le dit déjà : pas besoin de relire les textes
    r = sciences.exporter([dict(obs[0], sensible=False)], tmp_path / "sci2", medias=False)
    assert r["sensibles"] == 0
