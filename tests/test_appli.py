"""L'appli locale, sans aucun modèle : un faux agent publie ses étapes, peint une planche et pose une question ;
on y répond comme la page le ferait, puis on vérifie le carnet, le PDF et les garde-fous du serveur."""
import json
import pathlib
import threading
import types
import urllib.error
import urllib.request

import pytest

from carnet import agent, appli, evenements, render, voix
from conftest import FONTAINEBLEAU

PHOTO = FONTAINEBLEAU / "photos" / "IMG_20230518_163036.jpg"


def faux_run(folder, out_dir, **kw):
    """Ce que l'appli attend de l'agent : le journal, une question, une planche, puis le carnet."""
    assert kw["poser"] is True
    pathlib.Path(out_dir).mkdir(parents=True, exist_ok=True)
    J = agent.Journal()
    J.log("Je lis ta balade", "1 photo", "EXIF")
    # une décision de l'enquête : l'appli l'inscrit sur la photo et dans son tableau de bord
    J.log("J'enquête sur mes doutes", "1 photo(s) pas sûre(s)", "ministral-3:8b", doutes=1)
    J.log("Genévrier commun ? (16 h 30) · je conclus", "Je m'arrête à l'espèce : Genévrier commun (Juniperus communis).", "conclure",
          niveau=2, obs={"fichier": PHOTO.name, "genre": "photo", "heure": "16 h 30", "nom": "Genévrier commun",
                         "sci": "Juniperus communis", "depart": "BioCLIP : 80 % pour cette espèce, jugée « probable »"},
          refuse=False, bref="à l'espèce : Genévrier commun", verdict="espece", issue="espèce affirmée", taxon="Genévrier commun")
    r = evenements.repondre({"type": "photo", "fichier": str(PHOTO), "heure": "16 h 30", "confiance": "probable",
                             "candidats": [{"sci": "Juniperus communis", "fr": "genévrier commun", "rang": "",
                                            "choix": True, "correction": ""}]})
    evenements.planche({"n": 1, "fr": "Genévrier commun", "sci": r, "rank": "espèce", "group": "Plante", "kind": "photo",
                        "confidence": "sûr", "time": "16 h 30", "image": str(PHOTO),
                        "media": [types.SimpleNamespace(path=PHOTO)]})
    return {"titre": "Un genévrier", "date": "jeudi 18 mai 2023", "lieu": "Fontainebleau", "entries": [1]}


@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(appli, "SORTIE", tmp_path)
    monkeypatch.setattr(appli, "ENVOIS", tmp_path / "_envois")
    monkeypatch.setattr(agent, "run", faux_run)
    monkeypatch.setattr(render, "render", lambda c, out, credits="": open(out, "w", encoding="utf-8").write("<p>carnet</p>"))
    monkeypatch.setattr(render, "to_pdf", lambda c, pdf, credits="": None)
    monkeypatch.setattr(voix, "lire_carnet", lambda c, dossier: False)  # pas de voix ici : voir test_voix.py
    srv, _ = appli.serveur(types.SimpleNamespace(port=0, llm="none", peinture="opencv", cache=None))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    evenements.abonnes.clear()  # la console reprend la main pour les autres tests
    evenements.repondre = None


def req(url, data=None, method=None, headers=None):
    corps = json.dumps(data).encode() if isinstance(data, dict) else data
    r = urllib.request.Request(url, corps, method=method, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(r, timeout=10) as f:
            return f.status, f.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_page_exemples_et_noms(base):
    code, page = req(base + "/")
    assert code == 200 and "Journal de l'agent".encode() in page
    assert b'id="tableau"' in page and b"function enquete(ev)" in page  # le tableau de bord de l'enquête, en direct
    assert {d["id"] for d in json.loads(req(base + "/api/demos")[1])} >= {"balade-fontainebleau", "balade-camargue"}
    assert json.loads(req(base + "/api/especes?q=genevrier")[1])[0]["sci"] == "Juniperus communis"  # sans accent
    assert json.loads(req(base + "/api/especes?q=branchipe%20stag")[1])[0]["sci"] == "Tanymastix stagnalis"  # deux débuts de mots


def test_garde_fous(base):
    # un autre site ouvert dans le navigateur ne peut rien demander au serveur
    assert req(base + "/api/lancer", {"demo": "balade-fontainebleau"}, headers={"Origin": "https://exemple.org"})[0] == 403
    # un envoi ne sort pas de son dossier, et ne garde que photos, sons et traces
    assert req(base + "/api/envoi/essai/..%2F..%2Fx.jpg", b"x", "PUT")[0] == 400
    assert req(base + "/api/envoi/essai/notes.exe", b"x", "PUT")[0] == 400
    # on ne lit rien en dehors de demo/ et sortie/
    assert req(base + "/demo/..%2Fcarnet%2Fappli.py")[0] == 404
    # un enregistrement se lit à partir de n'importe quel moment
    code, morceau = req(base + "/demo/balade-fontainebleau/photos/IMG_20230518_163036.jpg", headers={"Range": "bytes=0-9"})
    assert code == 206 and morceau == PHOTO.read_bytes()[:10]


def test_une_balade_de_bout_en_bout(base, tmp_path):
    # le dossier glissé dans la page arrive fichier par fichier, avec sa date
    assert req(base + "/api/envoi/Ma%20balade-1/photos/IMG.jpg", PHOTO.read_bytes(), "PUT", {"X-Date": "1684420000000"})[0] == 200
    envoye = tmp_path / "_envois" / "Ma-balade-1" / "photos" / "IMG.jpg"
    assert envoye.read_bytes() == PHOTO.read_bytes() and int(envoye.stat().st_mtime) == 1684420000
    assert req(base + "/api/lancer", {"envoi": "Ma balade-1"})[0] == 200
    assert req(base + "/api/lancer", {"envoi": "Ma balade-1"})[0] == 409  # une balade à la fois (une seule carte graphique)

    evs = []
    with urllib.request.urlopen(base + "/api/evenements", timeout=20) as flux:
        for ligne in flux:
            if ligne.startswith(b"data: "):
                evs.append(ev := json.loads(ligne[6:]))
                if ev["type"] == "question":  # la page répond à la place de la console
                    assert ev["genre"] == "photo" and ev["fichier"].startswith("/demo/")
                    assert req(base + "/api/reponse", {"id": ev["id"], "reponse": "Juniperus communis"})[0] == 200
                if ev["type"] == "fin":
                    break
    assert [e["type"] for e in evs if e["type"] != "console"] == \
        ["debut", "balade", "etape", "etape", "etape", "question", "reponse", "planche", "carnet", "pdf", "fin"]
    d = {e["type"]: e for e in evs}
    assert d["balade"]["photos"] == [{"nom": "IMG.jpg", "url": "/sortie/_envois/Ma-balade-1/photos/IMG.jpg"}]
    lu, enquete, decision = [e for e in evs if e["type"] == "etape"]
    assert lu["title"] == "Je lis ta balade" and enquete["doutes"] == 1
    assert (decision["niveau"], decision["obs"]["fichier"], decision["verdict"], decision["issue"]) == \
        (2, PHOTO.name, "espece", "espèce affirmée")  # tel quel jusqu'à la page
    assert d["planche"]["sci"] == "Juniperus communis" and d["planche"]["image"].startswith("/demo/")
    assert d["pdf"]["url"] == "" and d["pdf"]["erreur"]
    assert req(base + d["carnet"]["url"].split("?")[0])[1] == b"<p>carnet</p>"
    assert d["carnet"]["collection"].split("?")[0] == d["carnet"]["url"].split("?")[0].replace("carnet.html", "ma-collection.html")

    # la page rechargée en cours de route rejoue tout depuis le début
    with urllib.request.urlopen(base + "/api/evenements", timeout=20) as flux:
        premier = next(json.loads(x[6:]) for x in flux if x.startswith(b"data: "))
    assert premier["type"] == "debut"


CARNET_ECRIT = ('<html><head><title>Carnet de terrain · jeudi 18 mai 2023</title></head><body>'
                '<h1>Un genévrier</h1><div class="sub">Jeudi 18 mai 2023 · Fontainebleau</div>'
                '<a class="stat col" href="ma-collection.html" title="Ouvrir ma collection"><b>1</b> espèce dans ta collection</a>'
                '<footer>Modèles : BirdNET 2.4</footer></body></html>')


def test_carnet_a_envoyer(base, tmp_path, monkeypatch):
    assert req(base + "/api/partager", {})[0] == 409  # rien à envoyer tant que le carnet n'est pas écrit
    monkeypatch.setattr(render, "render", lambda c, out, credits="": pathlib.Path(out).write_text(CARNET_ECRIT, encoding="utf-8"))
    assert req(base + "/api/lancer", {"demo": "balade-fontainebleau"})[0] == 200
    assert req(base + "/api/seul", {})[0] == 200  # l'agent travaille seul : personne ne répond à sa question
    with urllib.request.urlopen(base + "/api/evenements", timeout=20) as flux:
        for ligne in flux:
            if ligne.startswith(b"data: ") and json.loads(ligne[6:])["type"] == "fin":
                break

    code, corps = req(base + "/api/partager", {})
    r = json.loads(corps)
    assert code == 200 and r["ok"] and r["nom"] == "Carnet de terrain - Fontainebleau - 18 mai 2023.html"
    assert r["taille"].endswith(" ko")  # le carnet d'un vrai agent se compte en Mo
    page = req(base + r["url"])[1].decode()
    assert 'href="ma-collection.html"' not in page and "espèce dans sa collection" in page
    assert (tmp_path / "balade-fontainebleau" / r["nom"]).is_file()


def test_aussi_en_anglais(base, monkeypatch):
    """La case « Aussi en anglais » de la page : le carnet est traduit avant d'être écrit (carnet/anglais.py)."""
    from carnet import anglais
    traduits = []
    monkeypatch.setattr(anglais, "traduire", lambda c, llm, cache: traduits.append((c["titre"], llm)) or {"titre": "A juniper"})
    vus = []
    monkeypatch.setattr(render, "render", lambda c, out, credits="": vus.append(c.get("en"))
                        or pathlib.Path(out).write_text("<p>carnet</p>", encoding="utf-8"))
    for anglais_aussi in (False, True):
        assert req(base + "/api/lancer", {"demo": "balade-fontainebleau", "anglais": anglais_aussi})[0] == 200
        assert req(base + "/api/seul", {})[0] == 200
        with urllib.request.urlopen(base + "/api/evenements", timeout=20) as flux:
            for ligne in flux:
                if ligne.startswith(b"data: ") and json.loads(ligne[6:])["type"] == "fin":
                    break
    assert traduits == [("Un genévrier", "none")] and vus == [None, {"titre": "A juniper"}]
