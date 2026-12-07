"""Le modèle d'écriture local : appel à Ollama (simulé ici, sans réseau), cache des textes, mode sans modèle."""
import io
import json
import urllib.error

import pytest

from carnet.llm import LLM


class FausseReponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def ollama(monkeypatch):
    """Remplace le serveur Ollama : chaque requête est notée, la réponse est fixée."""
    calls = []

    def urlopen(req, timeout=None):
        calls.append({"url": req.full_url, "body": json.loads(req.data)})
        return FausseReponse(json.dumps({"message": {"content": "  La huppe dresse sa crête.  "},
                                         "eval_count": 7, "eval_duration": 50_000_000}).encode())
    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    return calls


def test_sans_modele():
    llm = LLM("none")
    assert llm.kind == "none" and llm.name.startswith("aucun")
    assert llm.chat("système", "question") == ""


def test_nom_d_un_fichier_gguf():
    llm = LLM("gguf:models/Ministral-3-8B-Instruct-2512-Q4_K_M.gguf")
    assert llm.kind == "gguf" and llm.name == "Ministral-3-8B-Instruct-2512-Q4_K_M"
    assert llm.model is None  # le fichier n'est lu qu'au premier texte


def test_requete_envoyee_a_ollama(ollama, monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    llm = LLM("ollama:ministral-3:8b")
    assert llm.name == "ministral-3:8b"
    assert llm.chat("Tu es un naturaliste.", "Écris une note.", max_tokens=70, temperature=0.2) == "La huppe dresse sa crête."
    (call,) = ollama
    assert call["url"] == "http://127.0.0.1:11434/api/chat"
    b = call["body"]
    assert b["model"] == "ministral-3:8b" and b["stream"] is False
    assert b["messages"] == [{"role": "system", "content": "Tu es un naturaliste."}, {"role": "user", "content": "Écris une note."}]
    assert b["options"] == {"num_predict": 70, "temperature": 0.2}
    assert llm.tokens == 7 and llm.gen_seconds == pytest.approx(0.05)


def test_ollama_ailleurs(ollama, monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://192.168.1.20:11434")
    LLM("ollama:ministral-3:8b").chat("s", "u")
    assert ollama[0]["url"] == "http://192.168.1.20:11434/api/chat"


def test_cache_des_textes(ollama, tmp_path):
    llm = LLM("ollama:ministral-3:8b", tmp_path)
    a = llm.chat("s", "u", max_tokens=70, temperature=0.2)
    b = llm.chat("s", "u", max_tokens=70, temperature=0.2)  # même demande : reprise du cache
    assert a == b and len(ollama) == 1 and llm.hits == 1
    llm.chat("s", "u", max_tokens=70, temperature=0.5)  # autre réglage : nouveau texte
    assert len(ollama) == 2
    # une nouvelle exécution retrouve le texte sur le disque
    again = LLM("ollama:ministral-3:8b", tmp_path)
    assert again.chat("s", "u", max_tokens=70, temperature=0.2) == a and again.hits == 1 and len(ollama) == 2
    # un autre modèle ne reprend pas les textes du premier
    LLM("ollama:ministral-3:14b", tmp_path).chat("s", "u", max_tokens=70, temperature=0.2)
    assert len(ollama) == 3


def test_ollama_verifie_avant_de_commencer(monkeypatch):
    from carnet.llm import verifier_ollama
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    modeles = {"models": [{"name": "ministral-3:8b"}, {"name": "llava:latest"}]}
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=None: FausseReponse(json.dumps(modeles).encode()))
    assert verifier_ollama("ollama:ministral-3:8b") is None
    assert verifier_ollama("ollama:llava") is None  # sans étiquette, Ollama dit « latest »
    manque = verifier_ollama("ollama:ministral-3:14b")
    assert "pas encore dans Ollama" in manque and "ollama pull ministral-3:14b" in manque and "--llm none" in manque

    def eteint(req, timeout=None):
        raise urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
    monkeypatch.setattr("urllib.request.urlopen", eteint)
    arret = verifier_ollama("ollama:ministral-3:8b")
    assert "Ollama ne répond pas à http://127.0.0.1:11434" in arret and "https://ollama.com" in arret
    assert "ollama pull ministral-3:8b" in arret and "--llm none" in arret


def test_ollama_qui_s_arrete_en_route_ne_fait_pas_tout_tomber(monkeypatch):
    appels = []

    def eteint(req, timeout=None):
        appels.append(req)
        raise urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
    monkeypatch.setattr("urllib.request.urlopen", eteint)
    monkeypatch.setattr("carnet.llm.PAUSE_AVANT_REESSAI", 0)
    llm = LLM("ollama:ministral-3:8b")
    assert llm.chat("s", "u") == ""  # l'agent écrira ses phrases types
    assert llm.kind == "none" and "Connection refused" in llm.panne
    assert len(appels) == 2  # un essai de plus, au cas où Ollama relance le modèle
    assert llm.chat("s", "u2") == "" and len(appels) == 2  # puis on ne réessaie plus à chaque texte


def test_ollama_qui_relance_son_modele_apres_un_plantage(monkeypatch):
    reponses = [urllib.error.HTTPError("http://ollama", 500, "Internal Server Error", {}, None),
                FausseReponse(json.dumps({"message": {"content": "La huppe dresse sa crête."}}).encode())]

    def urlopen(req, timeout=None):
        r = reponses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    monkeypatch.setattr("carnet.llm.PAUSE_AVANT_REESSAI", 0)
    llm = LLM("ollama:ministral-3:8b")
    assert llm.chat("s", "u") == "La huppe dresse sa crête." and llm.kind == "ollama" and not llm.panne
