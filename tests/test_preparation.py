"""Avant la balade : l'agent prépare la sortie (carnet/preparation.py), sans réseau ni modèle. iNaturalist et
OpenStreetMap sont simulés, Ministral aussi (ses appels d'outils sont écrits à l'avance) ; au retour, le carnet compare
ce qui était annoncé à ce qui a été vu."""
import base64
import datetime as dt
import json
import pathlib
import threading
import time
import types
import urllib.error
import zlib

import pytest
import requests
from bs4 import BeautifulSoup

from carnet import agent, appli, birds, evenements, preparation as P, render, vision
from conftest import copie_mini_balade

CAMARGUE = (43.45, 4.55)
JOUR = dt.date(2026, 5, 24)
# ce qu'iNaturalist « répond » autour des salins : des oiseaux, des plantes, un insecte, une tortue
COMPTES = {"Phoenicopterus roseus": 42, "Curruca conspicillata": 50, "Motacilla flava": 37, "Anthus campestris": 34,
           "Emberiza calandra": 29, "Himantopus himantopus": 22, "Chroicocephalus genei": 28, "Sternula albifrons": 13,
           "Bellardia trixago": 27, "Helichrysum stoechas": 14, "Asphodelus fistulosus": 10, "Lasiocampa trifolii": 12,
           "Emys orbicularis": 16, "Homo sapiens": 99}


class Reponse:
    def __init__(self, data, code=200):
        self.data, self.status_code = data, code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        return self.data


@pytest.fixture
def reseau(monkeypatch):
    """iNaturalist et Nominatim simulés ; chaque appel est noté."""
    appels = []

    def get(url, params=None, **kw):
        appels.append((url, dict(params or {})))
        if url == P.INAT:
            r = int(params["radius"])
            comptes = COMPTES if r >= 10 else dict(list(COMPTES.items())[:3])  # à 5 km, trop peu : l'agent élargit
            return Reponse({"results": [{"count": n, "taxon": {"name": s, "rank": "species"}} for s, n in comptes.items()]})
        if url == P.NOMINATIM:
            if "introuvable" in params["q"]:
                return Reponse([])
            return Reponse([{"name": "Saintes-Maries-de-la-Mer", "lat": "43.4523", "lon": "4.4286"}])
        raise AssertionError(url)
    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(P, "PEU", 5)
    return appels


def test_le_lieu(reseau, tmp_path):
    assert P.trouver_lieu("43,45 ; 4,55", tmp_path)["lat"] == 43.45  # des coordonnées : rien à chercher
    assert P.trouver_lieu("95, 4", tmp_path) is None
    lieu = P.trouver_lieu("Saintes-Maries-de-la-Mer", tmp_path)
    assert (lieu["lat"], lieu["source"]) == (43.4523, "OpenStreetMap")
    assert reseau[-1][1]["countrycodes"] == "fr"
    # gardé dans le cache : la même sortie se prépare ensuite hors-ligne, sans rien redemander
    n = len(reseau)
    assert P.trouver_lieu("saintes-maries-de-la-mer ", tmp_path, online=False)["lat"] == 43.4523 and len(reseau) == n
    assert P.trouver_lieu("Lieu introuvable", tmp_path) is None
    assert P.trouver_lieu("Ailleurs", tmp_path, online=False) is None


def test_les_especes_du_coin(reseau, tmp_path, cl):
    p = P.preparer("Salins", JOUR, "", "none", tmp_path / "cache", position=CAMARGUE, sortie=tmp_path / "fiche")
    inat = [a for u, a in reseau if u == P.INAT]
    # trop peu d'espèces à 5 km : 10 km ; le mois de la balade et ses voisins, jusqu'à la veille
    assert [a["radius"] for a in inat] == [5, 10] and inat[0]["month"] == "4,5,6" and inat[0]["d2"] == "2026-05-23"
    assert p["rayon"] == 10 and p["source"] == "à moins de 10 km, d'avril à juin"
    titres = {g["cle"]: [e["sci"] for e in g["especes"]] for g in p["groupes"]}
    assert titres["oiseaux"][:2] == ["Curruca conspicillata", "Phoenicopterus roseus"]  # du plus observé au moins observé
    assert "Homo sapiens" not in p["attendues"]
    assert titres["autres"] == ["Emys orbicularis"]
    # hors-ligne ensuite : la réponse d'iNaturalist est dans le cache
    n = len(reseau)
    p2 = P.preparer("Salins", JOUR, "", "none", tmp_path / "cache", online=False, position=CAMARGUE, sortie=tmp_path / "fiche2")
    assert len(reseau) == n and p2["attendues"] == p["attendues"]


def test_hors_ligne_la_liste_locale(tmp_path, cl):
    """Sans réseau ni cache : la liste des espèces de France et ses observations par zone d'environ 100 km et par mois."""
    p = P.preparer("Néouvielle", dt.date(2026, 7, 29), "", "none", tmp_path / "cache", online=False,
                   position=(42.83, 0.16), sortie=tmp_path / "fiche")
    assert p["rayon"] == 0 and p["source"].startswith("dans la région (zone d'environ 100 km)")
    assert "Marmota marmota" in p["comptes"] and len(p["paris"]) == 6
    assert any(s["title"] == "Je regarde ce qu'on observe autour, à cette saison" and "pas de réseau" in s["detail"] for s in p["journal"])
    with pytest.raises(ValueError, match="Je ne trouve pas"):
        P.preparer("Nulle part", JOUR, "", "none", tmp_path / "cache", online=False)


def test_la_regle_suit_tes_envies(reseau, tmp_path):
    p = P.preparer("Salins", JOUR, "Surtout les OISEAUX", "none", tmp_path / "cache", position=CAMARGUE,
                   sortie=tmp_path / "fiche", collection_dir=tmp_path / "collection")
    assert p["mode"] == "règle" and len(p["paris"]) == 6
    assert [e["groupe"] for e in p["paris"]][:3] == ["oiseaux"] * 3
    assert p["paris"][0]["pourquoi"].startswith("La plus observée de son groupe")
    assert "Au retour, je te dirai" in p["conseil"]
    # la fiche : une seule page, les espèces à guetter, les listes à cocher, le journal
    html = pathlib.Path(p["html"]).read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    assert len(soup.select("article.pari")) == 6 and soup.select_one("h1").get_text() == "Salins"
    assert "Fauvette à lunettes" in html and "Comment j'ai préparé ta sortie" in html and "src=\"http" not in html
    # gardée dans la collection : au retour, le carnet la retrouve
    gardee = json.loads((tmp_path / "collection" / "preparations" / f"{p['id']}.json").read_text(encoding="utf-8"))
    assert gardee["paris"][0]["sci"] == p["paris"][0]["sci"] and "image" not in gardee["paris"][0]


class FauxMinistral:
    """Ministral qui appelle ses outils comme prévu ; chaque tour reçoit les résultats du précédent."""
    kind, name, target = "ollama", "ministral-3:8b", "ministral-3:8b"

    def __init__(self, appels):
        self.appels, self.vus = list(appels), []

    def outils(self, messages, tools, max_tokens=200):
        self.vus.append([t["function"]["name"] for t in tools])
        if not self.appels:
            return {"role": "assistant", "content": "fini"}
        nom, args = self.appels.pop(0)
        return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": nom, "arguments": args}}]}


def test_ministral_choisit_ses_outils(reseau, tmp_path, monkeypatch):
    faux = FauxMinistral([
        ("especes_du_coin", {"groupe": "oiseaux"}),
        ("retenir", {"nom": "Phoenicopterus roseus", "raison": "facile"}),
        ("retenir", {"nom": "Aigle royal", "raison": "facile"}),  # pas observé ici : refusé
        ("retenir", {"nom": "Échasse blanche", "raison": "discrete"}),  # 6e oiseau du coin : discrète, c'est vrai
        ("retenir", {"nom": "Curruca conspicillata", "raison": "discrete"}),  # la plus observée : raison refusée
        ("saison", {"nom": "Motacilla flava"}),
        ("retenir", {"nom": "Bergeronnette printanière (Motacilla flava)", "raison": "saison"}),
        ("conclure", {"conseil": "Guette le Flamant rose près des salins. Tu verras 300 flamants. Cherche aussi l'Aigle royal."}),
    ])
    monkeypatch.setattr("carnet.llm.LLM", lambda spec, cache=None: faux)
    p = P.preparer("Salins", JOUR, "", "ollama:ministral-3:8b", tmp_path / "cache", position=CAMARGUE, sortie=tmp_path / "fiche")
    assert p["mode"] == "modèle" and p["modele"] == "ministral-3:8b"
    assert [e["sci"] for e in p["paris"]] == ["Phoenicopterus roseus", "Himantopus himantopus", "Curruca conspicillata", "Motacilla flava"]
    pourquoi = {e["sci"]: e["pourquoi"] for e in p["paris"]}
    # il choisit la raison, l'agent l'écrit d'après les faits ; une raison fausse est remplacée par le constat
    assert pourquoi["Phoenicopterus roseus"] == "Facile à croiser : 42 observations à moins de 10 km, d'avril à juin."
    assert pourquoi["Himantopus himantopus"].startswith("Plus discrète : 22 observations")
    assert pourquoi["Curruca conspicillata"].startswith("La plus observée de son groupe")
    assert pourquoi["Motacilla flava"].startswith("C'est sa saison : ")
    assert p["refus"] == 2  # l'aigle, et la fausse raison
    # le conseil : la phrase au chiffre inventé et celle qui nomme une espèce absente du coin sont retirées
    assert p["conseil"] == "Guette le Flamant rose près des salins." and p["phrases_retirees"] == 2
    sous = [s for s in p["journal"] if s.get("niveau") == 2]
    assert [s["tool"] for s in sous] == ["especes_du_coin", "retenir", "retenir", "retenir", "retenir", "saison", "retenir", "conclure"]
    assert [s["refuse"] for s in sous][:5] == [False, False, True, False, True]
    # sans collection, « jamais_vues » n'a rien à dire : il ne lui est pas proposé
    assert "jamais_vues" not in faux.vus[0] and "retenir" in faux.vus[0]


def test_repli_sur_la_regle(reseau, tmp_path, monkeypatch):
    class Panne(FauxMinistral):
        def outils(self, messages, tools, max_tokens=200):
            raise urllib.error.URLError("connexion refusée")
    monkeypatch.setattr("carnet.llm.LLM", lambda spec, cache=None: Panne([]))
    p = P.preparer("Salins", JOUR, "", "ollama:ministral-3:8b", tmp_path / "cache", position=CAMARGUE, sortie=tmp_path / "fiche")
    assert p["mode"] == "repli" and len(p["paris"]) == 6
    assert any(s["title"] == "Je reviens à ma règle fixe" for s in p["journal"])


def test_la_liste_pour_le_telephone(reseau, tmp_path):
    p = P.preparer("Salins", JOUR, "", "none", tmp_path / "cache", position=CAMARGUE, sortie=tmp_path / "fiche")
    code = P.pour_telephone(p)
    data = json.loads(zlib.decompress(base64.urlsafe_b64decode(code + "=" * (-len(code) % 4)), -15))
    assert data["i"] == p["id"] and data["d"] == "2026-05-24" and data["l"] == "Salins"
    assert data["p"][0] == [p["paris"][0]["fr"], p["paris"][0]["etiquette"]]
    assert all(n not in {e["fr"] for e in p["paris"]} for _, noms in data["g"] for n in noms)  # pas deux fois
    assert P.qr_svg("https://exemple.org/#guetter=" + code).startswith("<svg")


def test_retrouver_la_preparation(tmp_path):
    col = tmp_path / "collection"
    (col / "preparations").mkdir(parents=True)
    prep = {"id": "2026-05-24_salins", "date": "2026-05-24", "lat": 43.45, "lon": 4.55}
    (col / "preparations" / "2026-05-24_salins.json").write_text(json.dumps(prep), encoding="utf-8")
    balade = tmp_path / "balade"
    balade.mkdir()
    # même jour, à quelques kilomètres : c'est elle ; trop loin, ou une semaine après : non
    assert P.trouver(balade, JOUR, 43.47, 4.50, col)["id"] == prep["id"]
    assert P.trouver(balade, JOUR, 48.40, 2.65, col) is None
    assert P.trouver(balade, JOUR + dt.timedelta(days=7), 43.45, 4.55, col) is None
    # emportée par le téléphone : son id est dans balade.json, quels que soient la date et le lieu
    (balade / "balade.json").write_text(json.dumps({"preparation": "2026-05-24_salins"}), encoding="utf-8")
    assert P.trouver(balade, JOUR + dt.timedelta(days=7), 48.40, 2.65, col)["id"] == prep["id"]
    # posée dans le dossier de la balade (les démos), ou donnée à la ligne de commande
    (balade / "preparation.json").write_text(json.dumps(dict(prep, id="dossier")), encoding="utf-8")
    assert P.trouver(balade, JOUR, 0, 0, col)["id"] == "dossier"
    autre = tmp_path / "autre.json"
    autre.write_text(json.dumps(dict(prep, id="explicite")), encoding="utf-8")
    assert P.trouver(balade, JOUR, 0, 0, col, autre)["id"] == "explicite"


def test_attendu_vu_dans_le_carnet(tmp_path, cl):
    """La mini-balade de Fontainebleau, préparée la veille : le pinson était un pari, le sceau-de-Salomon une surprise."""
    from test_agent import FauxBioclip, FauxBirdnet
    balade = copie_mini_balade(tmp_path / "balade")
    prep = {"id": "2023-05-18_fontainebleau", "lieu": "Forêt de Fontainebleau", "lat": 48.4, "lon": 2.65, "date": "2023-05-18",
            "date_fr": "jeudi 18 mai 2023", "creee_fr": "17 mai 2023", "source": "à moins de 5 km, d'avril à juin", "rayon": 5,
            "paris": [{"sci": "Fringilla coelebs", "fr": "Pinson des arbres"}, {"sci": "Dendrocopos major", "fr": "Pic épeiche"}],
            "groupes": [{"cle": "oiseaux", "titre": "Oiseaux", "especes": [{"sci": "Fringilla coelebs", "fr": "Pinson des arbres"},
                                                                         {"sci": "Dendrocopos major", "fr": "Pic épeiche"}]}],
            "attendues": ["Fringilla coelebs", "Dendrocopos major", "Lullula arborea"],
            "comptes": {"Fringilla coelebs": 40, "Dendrocopos major": 30, "Lullula arborea": 12, "Polygonatum odoratum": 3}}
    (balade / "preparation.json").write_text(json.dumps(prep), encoding="utf-8")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(vision, "PhotoIdentifier", FauxBioclip)
        mp.setattr(birds, "BirdListener", FauxBirdnet)
        c = agent.run(str(balade), str(tmp_path / "sortie"), llm_spec="none", cache_dir=str(tmp_path / "cache"), online=False,
                      poser=False, peinture="opencv")
    a = c["attendu"]
    # l'alouette lulu, « à confirmer », ne compte pas encore
    assert [o["fr"] for o in a["vues"]] == ["Pinson des arbres"] and a["paris_tenus"] == 1
    assert [(o["fr"], o["rarete"]) for o in a["surprises"]] == [
        ("Sceau-de-Salomon odorant", "seulement 3 observations à moins de 5 km à cette saison")]
    assert [e["fr"] for e in a["manquees"]] == ["Pic épeiche"]  # l'ancolie, arrêtée au genre, ne compte pas
    etape = next(s for s in c["journal"] if s["title"] == "Je compare à ce que j'avais annoncé")
    assert etape["detail"] == "sur 3 espèces attendues, 1 vue ou entendue ; 1 pari tenu sur 2 ; 1 surprise : Sceau-de-Salomon odorant"
    page = tmp_path / "carnet.html"
    render.render(c, str(page))
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    section = soup.select_one("#attendu")
    assert section and "Pari tenu" in soup.select_one("#planche-2 .annonce").get_text()
    assert soup.select_one("#planche-1 .annonce.surprise").get_text() == "Surprise"
    assert [x["href"] for x in section.select("a")] == ["#planche-2", "#planche-1"]


def faux_preparer(lieu, date, envies, llm_spec, cache_dir, online, sortie=None, suivre=None, **kw):
    suivre({"title": "Je situe ta balade", "detail": lieu, "tool": "", "seconds": 0.0})
    time.sleep(0.2)
    sortie = pathlib.Path(sortie)
    sortie.mkdir(parents=True)
    (sortie / "preparation.html").write_text("<p>fiche</p>", encoding="utf-8")
    return {"id": f"{date.isoformat()}_x", "lieu": lieu, "date": date.isoformat(), "date_fr": P.date_fr(date), "conseil": "Pars tôt.",
            "mode": "règle", "modele": "", "source": "à moins de 5 km", "collection": 0, "attendues": ["Fringilla coelebs"],
            "paris": [{"fr": "Pinson des arbres", "sci": "Fringilla coelebs", "etiquette": "Oiseau", "pourquoi": "Facile.",
                       "nouvelle": True}], "groupes": [], "html": str(sortie / "preparation.html")}


def test_l_appli_prepare_la_sortie(tmp_path, monkeypatch):
    monkeypatch.setattr(appli, "SORTIE", tmp_path)
    monkeypatch.setattr(P, "preparer", faux_preparer)
    srv, _ = appli.serveur(types.SimpleNamespace(port=0, llm="none", peinture="opencv", cache=None))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    from test_appli import req
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        page = req(base + "/")[1].decode()
        assert 'id="prep-lancer"' in page and "Avant de partir, prépare ta sortie" in page
        assert req(base + "/api/preparer", {"lieu": ""})[0] == 409
        assert req(base + "/api/preparer", {"lieu": "Salins", "date": "demain"})[0] == 409
        assert req(base + "/api/preparer", {"lieu": "Salins", "date": "2026-05-24", "envies": "oiseaux"})[0] == 200
        assert json.loads(req(base + "/api/preparer", {"lieu": "Salins"})[1])["raison"] == "Je prépare déjà une sortie."
        for _ in range(50):
            e = json.loads(req(base + "/api/preparation")[1])
            if e["fini"]:
                break
            time.sleep(0.1)
        r = e["resultat"]
        assert e["etapes"][0]["detail"] == "Salins" and r["paris"][0]["fr"] == "Pinson des arbres"
        assert r["fiche"].startswith("/sortie/preparations/2026-05-24_salins/preparation.html")
        assert r["qr"].startswith("<svg") and "#guetter=" in r["lien"]
        assert req(base + r["fiche"].split("?")[0])[1] == b"<p>fiche</p>"
    finally:
        srv.shutdown()
        evenements.abonnes.clear()  # la console reprend la main pour les autres tests (questions...)
        evenements.repondre = None
