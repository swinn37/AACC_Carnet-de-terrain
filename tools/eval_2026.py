"""Check the identification on observations the agent has never seen: research-grade iNaturalist
observations made in France in 2026, a year left out of the "where and when" table and newer than
BioCLIP 2's training data. The demo walks are too small to tell a real gain from luck.

    python tools/eval_2026.py prepare            # draws the observations once (online), writes tools/eval_2026.json
    python tools/eval_2026.py run [--code DIR] [--seulement photos|sons] [--agent ollama:ministral-3:8b]

--code points to another copy of the project, to score an older version of the agent on the same set.
--agent lets the model investigate every doubtful observation with its tools (carnet/enquete.py), as in a walk.
Two scores: the best lead (is the species BioCLIP prefers the right one?) and what the notebook affirms
(a species, or only its genus, family... when the species is not sure): an affirmed rank must be right.
"""
import argparse, contextlib, datetime as dt, inspect, io, json, pathlib, sys, time

HERE = pathlib.Path(__file__).resolve().parent
LIST = HERE / "eval_2026.json"
CACHE = pathlib.Path.home() / ".cache" / "carnet-de-terrain" / "eval_2026"
API = "https://api.inaturalist.org/v1/observations"
PHOTOS = {"Plantae": 70, "Insecta": 50, "Aves": 30, "Fungi": 15, "Arachnida": 8, "Reptilia": 6, "Amphibia": 6,
          "Mollusca": 6, "Mammalia": 5, "Actinopterygii": 4}
SOUNDS = 60
PAR = 10 ** 6  # no walk budget here: every doubtful observation gets its own investigation


def prepare():
    import requests
    s = requests.Session(); s.headers["User-Agent"] = "carnet-de-terrain-eval/0.1"
    base = {"place_id": 6753, "quality_grade": "research", "rank": "species", "d1": "2026-01-01", "geoprivacy": "open",
            "taxon_geoprivacy": "open", "order_by": "random"}
    out = {"photos": [], "sons": []}
    for kind, group, n in [*(("photos", g, n) for g, n in PHOTOS.items()), ("sons", "Aves", SOUNDS)]:
        params = {**base, "iconic_taxa": group, "per_page": n, **({"photos": "true"} if kind == "photos" else {"sounds": "true"})}
        for o in s.get(API, params=params, timeout=60).json()["results"]:
            media = o["photos"][0]["url"].replace("/square.", "/large.") if kind == "photos" else o["sounds"][0]["file_url"]
            lat, lon = map(float, o["location"].split(","))
            out[kind].append({"id": o["id"], "sci": o["taxon"]["name"], "groupe": group, "date": o["observed_on"],
                              "lat": round(lat, 2), "lon": round(lon, 2), "url": media})
        print(kind, group, len(out[kind]), flush=True)
        time.sleep(1.5)
    LIST.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print("wrote", LIST)


def fetch(item) -> pathlib.Path | None:
    import requests
    ext = item["url"].split("?")[0].rsplit(".", 1)[-1]
    p = CACHE / f"{item['id']}.{ext}"
    if not p.exists():
        try:
            r = requests.get(item["url"], timeout=60, headers={"User-Agent": "carnet-de-terrain-eval/0.1"})
            r.raise_for_status()
        except Exception as e:
            print("  pas de média pour", item["id"], e)
            return None
        CACHE.mkdir(parents=True, exist_ok=True)
        p.write_bytes(r.content)
    return p


class Muet:
    def log(self, *a, **k):
        pass


def run(code: str | None, only: str | None = None, agent: str | None = None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.path.insert(0, str(pathlib.Path(code).resolve() if code else HERE.parent))
    from carnet import birds, checklist, ingest
    from carnet.vision import PhotoIdentifier
    cl = checklist.load()
    items = json.loads(LIST.read_text(encoding="utf-8"))
    if only == "sons":
        items["photos"] = []
    pid = PhotoIdentifier() if items["photos"] else None
    takes_place = pid is not None and "lat" in inspect.signature(pid.identify).parameters
    E = None
    if agent:
        from carnet import vision
        from carnet.enquete import Enquete, Repli
        from carnet.llm import LLM
        from carnet.vlm import VisionChecker
        E = Enquete(LLM(agent, CACHE.parent), cl, pid, None, VisionChecker(agent, CACHE.parent), Muet(), poser=False)
        E.reste = PAR
    from carnet.vision import KINGDOMS
    taxo = {}  # genus -> (family, order, class, kingdom), from BioCLIP's own tree, to check what is affirmed above the genus
    for t in (pid.clf.txt_names if pid else []):
        taxo.setdefault(t[0][5], (t[0][4], t[0][3], t[0][2], KINGDOMS.get(t[0][0], t[0][0])))
    res, affirme = {}, {}
    for it in items["photos"]:
        p = fetch(it)
        if not p:
            continue
        kw = {"lat": it["lat"], "lon": it["lon"], "date": dt.date.fromisoformat(it["date"])} if takes_place else {}
        with contextlib.redirect_stderr(io.StringIO()):
            d = pid.identify(p, cl, **kw)
            if E and d["confidence"] != "sûr":
                d["media"] = ingest.Media("photo", p, dt.datetime.fromisoformat(it["date"] + "T12:00"), it["lat"], it["lon"])
                try:
                    E.photo(d)
                except Repli as err:  # Ollama ne répond plus : la règle décide, comme dans une balade
                    print("  repli", it["id"], err)
                    vision.trancher(d, d.get("plafond", "espèce"))
        piste = d.get("piste", d["sci"])  # older versions affirm their best lead
        exact = piste == it["sci"]
        genus = piste.split()[0] == it["sci"].split()[0]
        r = res.setdefault(it["groupe"], [0, 0, 0, {"sûr": [0, 0], "probable": [0, 0], "à confirmer": [0, 0]}])
        r[0] += exact; r[1] += genus; r[2] += 1
        r[3][d["confidence"]][0] += exact; r[3][d["confidence"]][1] += 1
        tg = it["sci"].split()[0]
        truth = {"espèce": it["sci"], "genre": tg, **dict(zip(("famille", "ordre", "classe", "règne"), taxo.get(tg, (None,) * 4)))}
        ok = None if truth.get(d["rank"]) is None else d["sci"] == truth[d["rank"]]
        a = affirme.setdefault(d["rank"], [0, 0, 0])
        a[0 if ok else 1 if ok is False else 2] += 1
        if not exact or ok is False:
            print(f"  {'✗' if ok is False else '·'} {it['id']} {it['sci']} → piste {piste}, affirmé : {d['rank']} {d['sci']} ({d['confidence']})")
    del pid
    tot = [sum(r[i] for r in res.values()) for i in range(3)]
    if only == "sons" or not tot[2]:
        tot[2] = 1
    print("\nPhotos, par groupe (juste à l'espèce / au moins au genre / total) :")
    for g, r in res.items():
        print(f"  {g:15s} {r[0]:3d} {r[1]:3d} {r[2]:3d}")
    print(f"  {'total':15s} {tot[0]:3d} {tot[1]:3d} {tot[2]:3d}  → {100 * tot[0] / tot[2]:.1f} % à l'espèce")
    conf = {c: [sum(r[3][c][i] for r in res.values()) for i in range(2)] for c in ("sûr", "probable", "à confirmer")}
    print("  justes selon la certitude affichée : " + ", ".join(f"{c} {v[0]}/{v[1]}" for c, v in conf.items()))
    print("\nCe que le carnet affirme (juste / faux / non vérifiable) :")
    for rang, a in affirme.items():
        print(f"  {rang:8s} {a[0]:3d} {a[1]:3d} {a[2]:3d}")
    if E:
        print(f"  enquête : {PAR - E.reste} outils appelés, {E.llm.tokens} jetons, {E.llm.hits} réponses reprises du cache")

    if only == "photos":
        return
    lst = birds.BirdListener()
    if E:
        E.listener = lst
    ok = extra = n = 0
    for it in items["sons"]:
        p = fetch(it)
        if not p:
            continue
        day = dt.datetime.fromisoformat(it["date"] + "T12:00")
        m = ingest.Media("son", p, day, it["lat"], it["lon"])
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                heard = lst.listen([m], it["lat"], it["lon"], day)
                for h in [h for h in heard if E and h["confidence"] != "sûr"]:
                    try:
                        if not E.son(h, it["lat"], it["lon"], day):
                            heard.remove(h)
                    except Repli:
                        pass  # Ollama ne répond plus : le chant reste, comme dans une balade
        except Exception as e:
            print("  illisible", it["id"], type(e).__name__)
            continue
        names = [h["sci"] for h in heard]
        n += 1; ok += it["sci"] in names; extra += len(names) - (it["sci"] in names)
        if it["sci"] not in names:
            print(f"  ✗ {it['id']} {it['sci']} → {', '.join(names) or 'rien'}")
    print(f"\nChants : {ok}/{n} trouvés ({100 * ok / max(n, 1):.1f} %), {extra} autres espèces annoncées en plus")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["prepare", "run"])
    ap.add_argument("--code", default=None)
    ap.add_argument("--seulement", choices=["photos", "sons"], default=None)
    ap.add_argument("--agent", default=None, help="ollama:<modèle> : l'agent enquête sur chaque doute avec ses outils")
    a = ap.parse_args()
    prepare() if a.action == "prepare" else run(a.code, a.seulement, a.agent)
