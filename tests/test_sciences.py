"""Partager avec les sciences participatives : seul ce que le carnet affirme sans doute part, le genre seul est signalé,
et chaque fichier est lisible par ce qui le reçoit (iNaturalist, l'import de Faune-France, un outil Darwin Core)."""
import datetime as dt
import json
import pathlib
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

import pytest
from PIL import Image

from carnet import agent, sciences
from conftest import ROOT, copie_mini_balade, write_photo
from test_agent import carnet  # noqa: F401  (la mini-balade passée par l'agent, avec de faux BioCLIP et BirdNET)
from test_appli import base, faux_run, req  # noqa: F401

PARIS = dt.timezone(dt.timedelta(hours=2))
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def obs(n, sci, rank="espèce", confidence="sûr", kind="photo", how="BioCLIP 2, score 0,91", groupe="Oiseau", fichiers=(),
        lat=48.4, lon=2.7, **kw):
    return {"n": n, "sci": sci, "fr": kw.pop("fr", ""), "rank": rank, "kind": kind, "confidence": confidence, "how": how,
            "near": kw.pop("near", None), "piste": kw.pop("piste", ""), "groupe": groupe,
            "quand": dt.datetime(2026, 5, 24, 9, n, tzinfo=PARIS), "lat": lat, "lon": lon,
            "fichiers": [pathlib.Path(f) for f in fichiers], "sensible": kw.pop("sensible", None)}


def feuille(xlsx) -> list[list[str]]:
    """Les cellules du classeur, lues comme Excel les lit (sans bibliothèque de tableur)."""
    with zipfile.ZipFile(xlsx) as z:
        assert {"[Content_Types].xml", "_rels/.rels", "xl/workbook.xml", "xl/worksheets/sheet1.xml"} <= set(z.namelist())
        racine = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    lignes = []
    for row in racine.iter(f"{{{NS['s']}}}row"):  # une case vide n'est pas écrite : on la remet à sa place (A, B, C...)
        cases = {c.get("r").rstrip("0123456789"): "".join(c.itertext()) for c in row.findall("s:c", NS)}
        lignes.append([cases.get(chr(65 + i), "") for i in range(len(sciences.FAUNE_FRANCE))])
    return lignes


def darwin(zip_) -> list[dict]:
    with zipfile.ZipFile(zip_) as z:
        meta = ET.fromstring(z.read("meta.xml"))
        lignes = z.read("occurrence.txt").decode("utf-8").splitlines()
    termes = [f.get("term").rsplit("/", 1)[1] for f in meta.iter("{http://rs.tdwg.org/dwc/text/}field")]
    assert lignes[0].split("\t") == termes == sciences.TERMES  # meta.xml décrit exactement les colonnes
    return [dict(zip(termes, x.split("\t"))) for x in lignes[1:]]


def test_ce_qui_part_et_ce_qui_reste():
    v = sciences.verdict
    assert v(obs(1, "Upupa epops")) == ("espèce", "")
    assert v(obs(2, "Aquilegia", rank="genre")) == ("genre", "")  # le genre seul, quand l'agent s'y arrête avec assurance
    assert v(obs(3, "Upupa epops", confidence="probable"))[1] == "seulement probable : je n'en suis pas sûr"
    assert v(obs(4, "Upupa epops", confidence="à confirmer"))[1] == "à confirmer : je n'en suis pas sûr"
    assert v(obs(5, "Viola", rank="genre", confidence="probable"))[1] == "même le genre n'est que « probable »"
    assert v(obs(6, "Rosaceae", rank="famille"))[1] == "je m'arrête à la famille : trop vague pour ces sites"
    assert v(obs(7, "Upupa epops", lat=None))[0] == ""  # sans position, aucune carte n'en ferait rien


def test_la_mini_balade_de_l_agent(carnet, tmp_path):  # noqa: F811
    c, out = carnet
    # carnet.json garde ce qu'il faut pour partager : l'heure complète, la position, le groupe
    rows = json.loads((out / "carnet.json").read_text(encoding="utf-8"))
    assert rows[0]["date"] == "2023-05-18T10:24:14+02:00" and rows[0]["groupe"] == "Plante"
    assert all(isinstance(r["lat"], float) and isinstance(r["lon"], float) for r in rows)
    # depuis l'agent ou depuis carnet.json, les mêmes observations
    a, b = sciences.depuis_entrees(c["entries"]), sciences.depuis_json(rows)
    cle = lambda o: (o["n"], o["sci"], o["rank"], o["confidence"], o["quand"], round(o["lat"], 6), [f.name for f in o["fichiers"]])  # noqa: E731
    assert list(map(cle, a)) == list(map(cle, b))

    r = sciences.exporter(a, tmp_path / "sp", "Forêt de Fontainebleau", c["date"], balade=None)
    # le sceau-de-Salomon (sûr) et l'ancolie (au genre) partent ; le pinson (probable) et l'alouette (à confirmer) restent
    assert (r["pretes"], r["espece"], r["genre"], r["gardees"], r["demo"]) == (2, 1, 1, 2, False)
    assert [(g["n"], g["raison"]) for g in r["gardees_detail"]] == \
        [(2, "seulement probable : je n'en suis pas sûr"), (3, "à confirmer : je n'en suis pas sûr")]

    # iNaturalist : la photo telle quelle, renommée d'après le taxon, avec le taxon en mot-clé XMP
    photos = sorted(p.name for p in (tmp_path / "sp" / "inaturalist").iterdir())
    assert photos == ["Aquilegia - 2023-05-18 12h21.jpg", "Polygonatum odoratum - 2023-05-18 10h24.jpg"]
    copie = Image.open(tmp_path / "sp" / "inaturalist" / photos[0])
    source = Image.open(next(out.parent.glob("balade/photos/IMG_20230518_122126.jpg")))
    assert copie.getexif().get_ifd(0x8825) == source.getexif().get_ifd(0x8825)  # position GPS
    assert copie.getexif().get_ifd(0x8769)[36867] == "2023:05:18 12:21:26"  # heure de prise de vue
    assert copie.tobytes() == source.tobytes()  # rien de réencodé
    assert b"<dc:subject><rdf:Bag><rdf:li>Aquilegia</rdf:li></rdf:Bag></dc:subject>" in \
        (tmp_path / "sp" / "inaturalist" / photos[0]).read_bytes()
    xmp = copie.getxmp()  # lu comme un logiciel photo le lit, quand defusedxml est là
    if xmp:
        assert xmp["xmpmeta"]["RDF"]["Description"]["subject"]["Bag"]["li"] == "Aquilegia"
        assert "genre seulement" in xmp["xmpmeta"]["RDF"]["Description"]["description"]["Alt"]["li"]["text"]

    # Darwin Core : espèce ou genre, règne, position, et l'identification dite telle qu'elle est
    d = darwin(tmp_path / "sp" / "darwin-core.zip")
    assert [(x["scientificName"], x["taxonRank"], x["kingdom"]) for x in d] == \
        [("Polygonatum odoratum", "species", "Plantae"), ("Aquilegia", "genus", "Plantae")]
    assert d[0]["eventDate"] == "2023-05-18T10:24:14+02:00" and d[0]["basisOfRecord"] == "HumanObservation"
    assert d[0]["recordedBy"] == "" and d[0]["identifiedBy"] == "BioCLIP 2"
    assert d[1]["vernacularName"] == "" and d[1]["identificationRemarks"].startswith(
        "Identifié au genre seulement : l'espèce n'est pas sûre (piste : Aquilegia vulgaris).")
    assert d[0]["locality"].endswith("Forêt de Fontainebleau") and d[0]["associatedMedia"] == "IMG_20230518_102414.jpg"
    # le même identifiant à chaque export : un atlas qui la reçoit deux fois la reconnaît
    sciences.exporter(b, tmp_path / "sp2")
    assert [x["occurrenceID"] for x in darwin(tmp_path / "sp2" / "darwin-core.zip")] == [x["occurrenceID"] for x in d]

    # Faune-France ne prend que les animaux : ici, deux plantes, la feuille n'a que ses titres
    assert feuille(tmp_path / "sp" / "faune-france.xlsx") == [sciences.FAUNE_FRANCE]

    mode = (tmp_path / "sp" / "LISEZ-MOI.txt").read_text(encoding="utf-8-sig")
    assert mode.startswith("Tes observations pour les sciences participatives\nForêt de Fontainebleau · jeudi 18 mai 2023")
    assert "2 observation(s) prête(s) à partager : 1 nommée(s) à l'espèce, 1 au genre seulement" in mode
    assert "Ancolie (Aquilegia)  · au genre seulement" in mode and "DÉMONSTRATION" not in mode
    assert "Pinson des arbres (Fringilla coelebs)  · seulement probable" in mode


def test_animaux_chants_et_reponses_du_promeneur(tmp_path):
    chant = tmp_path / "REC_20260524_091500.mp3"
    chant.write_bytes(b"ID3")
    # (la huppe, en danger en Île-de-France, a sa position floutée : test_statuts ; ici, le carnet dit qu'elle ne l'est pas)
    o = [obs(1, "Upupa epops", kind="son", how="BirdNET, confiance 91 %", fichiers=[chant], fr="Huppe fasciée", near="Mas",
             sensible=False),
         obs(2, "Phylloscopus", rank="genre", how="BioCLIP 2, score 0,30", piste="Phylloscopus collybita"),
         obs(3, "Bombus terrestris", groupe="Insecte", how="BioCLIP 2, score 0,40 ; confirmé par toi le 7 décembre 2026"),
         obs(4, "Pieris rapae", groupe="Papillon",
             how="BioCLIP 2, score 0,20 ; corrigé par toi le 7 décembre 2026 (BioCLIP 2 proposait Pieris napi)"),
         obs(5, "Bellis perennis", groupe="Plante")]
    r = sciences.exporter(o, tmp_path / "sp", "Camargue")
    assert (r["pretes"], r["faune_france"], r["medias"]) == (5, 4, 1)
    # le chant, nommé d'après l'espèce et l'heure du fichier (iNaturalist ne lit pas l'heure d'un son)
    assert [p.name for p in (tmp_path / "sp" / "inaturalist").iterdir()] == ["Upupa epops - 2026-05-24 09h01.mp3"]
    f = feuille(tmp_path / "sp" / "faune-france.xlsx")
    assert f[1][:8] == ["24.05.2026", "09:01", "Upupa epops", "Huppe fasciée", "", "48.4", "2.7", "Mas"]  # nombre : à remplir
    assert f[2][2:4] == ["Phylloscopus sp.", ""]  # au genre : ni nom français, ni espèce
    assert f[2][8].startswith("Identifié au genre seulement : l'espèce n'est pas sûre (piste : Phylloscopus collybita).")
    assert len(f) == 5  # la pâquerette n'est pas un animal
    d = {x["scientificName"]: x for x in darwin(tmp_path / "sp" / "darwin-core.zip")}
    assert d["Upupa epops"]["samplingProtocol"] == "enregistrement sonore"
    assert d["Upupa epops"]["georeferenceRemarks"].startswith("position estimée")
    assert d["Bombus terrestris"]["identifiedBy"] == "BioCLIP 2, confirmé par l'observateur"
    assert d["Pieris rapae"]["identifiedBy"] == "l'observateur"  # corrigé : c'est le promeneur qui l'a nommé
    assert "par toi" not in json.dumps(d, ensure_ascii=False)
    assert sciences.description(dict(o[2], export="espèce")) == \
        "Reconnu sur mon ordinateur : BioCLIP 2, score 0,40 ; confirmé par moi."


def test_un_xmp_deja_la_est_remplace(tmp_path):
    p = write_photo(tmp_path / "IMG.jpg", lat=43.5, lon=4.6)
    une = sciences.avec_xmp(p.read_bytes(), "Ancien nom", "x")
    deux = sciences.avec_xmp(une, "Upupa epops", "y")
    assert deux.count(sciences.XMP) == 1 and b"Upupa epops" in deux and b"Ancien nom" not in deux
    assert deux.index(b"Exif\x00\x00") < deux.index(sciences.XMP)  # après l'EXIF, comme le veut la norme
    (tmp_path / "copie.jpg").write_bytes(deux)
    assert Image.open(tmp_path / "copie.jpg").getexif().get_ifd(0x8825)[1] == "N"
    assert sciences.avec_xmp(b"pas un jpeg", "x", "y") == b"pas un jpeg"


def test_un_carnet_d_avant_l_export(tmp_path):
    """Un carnet.json écrit avant cet export n'a ni l'heure complète ni la position : elles sont relues dans la balade."""
    balade = copie_mini_balade(tmp_path / "balade")
    (balade / "CREDITS.md").write_text("# Crédits\n", encoding="utf-8")  # une balade de démonstration
    vieux = [{"n": 1, "sci": "Polygonatum odoratum", "fr": "Sceau-de-Salomon odorant", "rank": "espèce", "kind": "photo",
              "confidence": "sûr", "how": "BioCLIP 2, score 0,91", "time": "10 h 24", "near": None,
              "files": ["IMG_20230518_102414.jpg"], "note": "", "doute": "", "piste": ""},
             {"n": 2, "sci": "Sylvia atricapilla", "fr": "Fauvette à tête noire", "rank": "espèce", "kind": "son",
              "confidence": "sûr", "how": "BirdNET, confiance 78 %", "time": "10 h 31", "near": "Croix du Calvaire",
              "files": ["REC_20230518_103112.mp3"], "note": "", "doute": "", "piste": ""}]
    js = tmp_path / "exemple-8b.json"
    js.write_text(json.dumps(vieux), encoding="utf-8")
    with pytest.raises(ValueError, match="--balade"):
        sciences.exporter_carnet(js)
    r = sciences.exporter_carnet(js, balade=balade, lieu="Forêt de Fontainebleau")
    assert (r["pretes"], r["faune_france"], r["medias"], r["demo"]) == (2, 1, 2, True)
    d = darwin(tmp_path / sciences.DOSSIER / "darwin-core.zip")
    assert [x["kingdom"] for x in d] == ["Plantae", "Animalia"]  # le règne retrouvé dans la liste des espèces de France
    assert d[1]["eventDate"] == "2023-05-18T10:31:12+02:00"
    mode = (tmp_path / sciences.DOSSIER / "LISEZ-MOI.txt").read_text(encoding="utf-8-sig")
    assert "BALADE DE DÉMONSTRATION" in mode and "N'envoie rien en ton nom" in mode
    # la ligne de commande fait la même chose
    sortie = subprocess.run([sys.executable, "-m", "carnet.sciences", str(js), "--balade", str(balade), "--sortie",
                             str(tmp_path / "cli")], cwd=ROOT, capture_output=True, text=True, timeout=120, encoding="utf-8")
    assert sortie.returncode == 0 and sortie.stdout.startswith("2 observation(s) prête(s) pour iNaturalist")
    sans = subprocess.run([sys.executable, "-m", "carnet.sciences", str(js)], cwd=ROOT, capture_output=True, text=True,
                          timeout=120, encoding="utf-8")
    assert sans.returncode == 1 and "--balade" in sans.stderr


def test_le_bouton_de_l_appli(base, tmp_path, monkeypatch):  # noqa: F811
    assert req(base + "/api/sciences", {})[0] == 409  # rien à partager tant que le carnet n'est pas écrit
    photo = "IMG_20230518_163036.jpg"

    def run(folder, out_dir, **kw):  # le faux agent de test_appli, qui écrit aussi son carnet.json
        c = faux_run(folder, out_dir, **kw)
        (pathlib.Path(out_dir) / "carnet.json").write_text(json.dumps([
            {"n": 1, "sci": "Juniperus communis", "fr": "Genévrier commun", "rank": "espèce", "kind": "photo",
             "confidence": "sûr", "how": "BioCLIP 2, score 0,80", "time": "16 h 30", "near": None, "files": [photo],
             "note": "", "doute": "", "piste": "", "groupe": "Conifère", "date": "2023-05-18T16:30:36+02:00",
             "lat": 48.41, "lon": 2.66}]), encoding="utf-8")
        return c
    monkeypatch.setattr(agent, "run", run)
    assert req(base + "/api/lancer", {"demo": "balade-fontainebleau"})[0] == 200
    assert req(base + "/api/seul", {})[0] == 200
    with urllib.request.urlopen(base + "/api/evenements", timeout=20) as flux:
        for ligne in flux:
            if ligne.startswith(b"data: ") and json.loads(ligne[6:])["type"] == "fin":
                break
    code, corps = req(base + "/api/sciences", {})
    r = json.loads(corps)
    assert code == 200 and (r["ok"], r["pretes"], r["espece"], r["gardees"], r["faune_france"], r["demo"]) == \
        (True, 1, 1, 0, 0, True)
    mode = req(base + r["lisez_moi"])[1].decode("utf-8-sig")
    assert mode.startswith("Tes observations pour les sciences participatives\nFontainebleau · jeudi 18 mai 2023")
    assert "BALADE DE DÉMONSTRATION" in mode  # la démo est faite des photos d'autres naturalistes
    assert [p.name for p in (tmp_path / "balade-fontainebleau" / sciences.DOSSIER / "inaturalist").iterdir()] == \
        ["Juniperus communis - 2023-05-18 16h30.jpg"]
    page = req(base + "/")[1].decode()
    assert 'id="sciences"' in page and 'post("/api/sciences")' in page
