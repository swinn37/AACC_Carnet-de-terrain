"""Build a demo walk folder from real, openly licensed field data.

    python tools/fetch_demo_walk.py fontainebleau      (or: camargue, pyrenees, fontainebleau-automne)

Photos: one naturalist's real walk in the forest of Fontainebleau on 18 May 2023
(iNaturalist user "clementm", CC-BY). GPS and time come from the observation
records and are written back into the JPEG EXIF, as a phone would do.
Sounds: real bird recordings made in the forest of Fontainebleau (iNaturalist,
CC0 / CC-BY), renamed with a time slot of the walk as a phone recorder would.

The autumn walk on the same trail (fontainebleau-automne) is rebuilt: three photos
taken there by the same naturalist on 7 October 2023, the others taken in autumn by
other naturalists near the same trail. Each photo keeps its real GPS position; a photo
listed with a time slot gets that time on the walk's day, written in its EXIF.

The species names from iNaturalist are kept ONLY in ground_truth.json, used to
score the agent afterwards. The agent never sees them.
"""
import io, json, subprocess, sys, pathlib, datetime as dt
import requests, piexif
from PIL import Image

WALKS = {
    "fontainebleau": {
        "out": "demo/balade-fontainebleau", "day": "2023-05-18",
        "photos": [162322752, 162302736, 162329854, 162997030, 162332529, 162337497,
                   162338458, 162339695, 162340804, 162342975, 162343077, 162343325],
        # (iNat observation id, time slot on the walk)
        "sounds": [(157532022, "10:31:12"), (164472031, "11:05:40"), (109098334, "12:14:05"),
                   (345044409, "13:44:30"), (298744156, "15:06:50"), (356765295, "16:41:20")],
        "intro": ("Photos : balade réelle du 18 mai 2023 en forêt de Fontainebleau par l'utilisateur iNaturalist *clementm*. "
                  "L'heure et la position GPS de chaque observation ont été réécrites dans l'EXIF des JPEG.\n\n"
                  "Sons : enregistrements réels faits en forêt de Fontainebleau par d'autres naturalistes (dates diverses), "
                  "renommés sur un horaire de la balade, coupés à 75 s et convertis en MP3."),
    },
    "camargue": {
        "out": "demo/balade-camargue", "day": "2026-05-24",
        "photos": [369452613, 369452622, 369452631, 369452628, 369452633, 369452639, 369832952,
                   369472075, 369832960, 369832976, 369832981, 369833007, 369833012, 369833023],
        "sounds": [(366733667, "13:50:20"), (291298782, "14:01:40"), (279687479, "14:14:30"),
                   (416689837, "14:25:10"), (289385916, "14:39:50"), (122333968, "14:52:05")],
        "intro": ("Photos : balade réelle du 24 mai 2026 en Camargue, au bord des salins, par l'utilisateur iNaturalist "
                  "*donalddavesne*. L'heure et la position GPS de chaque observation ont été réécrites dans l'EXIF des JPEG.\n\n"
                  "Sons : enregistrements réels faits en Camargue par des naturalistes (dates diverses, dont le butor étoilé "
                  "enregistré le même jour par le même promeneur), renommés sur un horaire de la balade, coupés à 75 s et convertis en MP3."),
    },
    "pyrenees": {
        "out": "demo/balade-pyrenees", "day": "2026-07-29",
        "photos": [386429016, 386429017, 386429034, 386429070, 386429087, 386429119, 386429121,
                   386429120, 386429147, 386429005, 386429238, 386429264, 386429294, 386429304],
        "sounds": [(341515253, "12:18:40"), (122629215, "12:41:10"), (122634474, "13:12:30"),
                   (343274932, "13:48:50"), (335712551, "14:37:20"), (311037615, "15:36:00")],
        "intro": ("Photos : balade réelle du 29 juillet 2026 dans le massif du Néouvielle (Hautes-Pyrénées), vers 2 000 m, "
                  "du lac de Cap-de-Long au lac d'Orédon, par l'utilisateur iNaturalist *ddutrey*. "
                  "L'heure et la position GPS de chaque observation ont été réécrites dans l'EXIF des JPEG.\n\n"
                  "Sons : enregistrements réels faits dans les Pyrénées par d'autres naturalistes (Hautes-Pyrénées, Ariège, "
                  "Aude, Canigó ; dates diverses), renommés sur un horaire de la balade, coupés à 75 s et convertis en MP3."),
    },
    "fontainebleau-automne": {
        "out": "demo/balade-fontainebleau-automne", "day": "2023-10-07", "tz": "+02:00",
        # (iNat observation id, time slot on the walk or None for the real time, photo of the observation)
        "photos": [(320036034, "13:44:00", 0), (247076134, "13:52:10", 0), (247076137, "14:01:30", 1),
                   (414375720, "14:09:40", 0), (247076133, "14:16:20", 0), (414480885, "14:24:50", 0),
                   (319589232, "14:52:30", 0), (407231340, "15:01:10", 0), (186540587, None, 0),
                   (378442655, "16:58:40", 0), (186571431, None, 0), (186571305, None, 0)],
        "sounds": [(253392275, "14:05:20"), (334604118, "14:40:10"), (316758450, "15:30:40"),
                   (334721488, "16:12:30"), (409633026, "17:05:50"), (326358264, "17:58:20")],
        "intro": ("Photos : balade d'automne recomposée sur le même sentier que la balade du 18 mai 2023, de la Roche-Éponge "
                  "aux gorges de Franchard. Trois photos ont été prises sur ce sentier le 7 octobre 2023 par l'utilisateur "
                  "iNaturalist *clementm*, l'auteur des photos de mai ; les neuf autres, par d'autres naturalistes en automne "
                  "(de 2023 à 2026), au départ du sentier ou à côté de lui. Chaque photo garde sa position GPS réelle ; "
                  "l'heure est celle de la prise de vue pour les photos du 7 octobre 2023, un horaire de l'après-midi pour les "
                  "autres, réécrits dans l'EXIF des JPEG.\n\n"
                  "Sons : enregistrements réels faits en automne (septembre à novembre) par des naturalistes, en forêt de "
                  "Fontainebleau pour trois d'entre eux, dans d'autres forêts de France pour les autres (dates diverses), "
                  "renommés sur un horaire de la balade, coupés à 75 s et convertis en MP3."),
    },
}
NAME = sys.argv[1] if len(sys.argv) > 1 else "fontainebleau"
W = WALKS[NAME]
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else W["out"])
PHOTO_OBS, SOUND_OBS, DAY = W["photos"], W["sounds"], W["day"]
API = "https://api.inaturalist.org/v1/observations/"
S = requests.Session(); S.headers["User-Agent"] = "carnet-de-terrain-demo/0.1"

def deg_to_dms(x):
    x = abs(x); d = int(x); m = int((x - d) * 60); s = round(((x - d) * 60 - m) * 60 * 100)
    return ((d, 1), (m, 1), (s, 100))

def get_obs(ids):
    r = S.get(API + ",".join(map(str, ids)), params={"locale": "fr"}, timeout=30); r.raise_for_status()
    return {o["id"]: o for o in r.json()["results"]}

def main():
    (OUT / "photos").mkdir(parents=True, exist_ok=True); (OUT / "sons").mkdir(exist_ok=True)
    truth, credits = {"photos": {}, "sons": {}}, []
    photos = [x if isinstance(x, tuple) else (x, None, 0) for x in PHOTO_OBS]
    obs = get_obs([x[0] for x in photos])
    for oid, slot, k in photos:
        o = obs[oid]; p = o["photos"][k]
        url = p["url"].replace("square", "large")
        img = Image.open(io.BytesIO(S.get(url, timeout=60).content)).convert("RGB")
        t = dt.datetime.fromisoformat(f"{DAY}T{slot}{W['tz']}" if slot else o["time_observed_at"])
        while (OUT / "photos" / f"IMG_{t.strftime('%Y%m%d_%H%M%S')}.jpg").exists():
            t += dt.timedelta(seconds=40)  # two photos noted in the same minute
        lat, lon = map(float, o["location"].split(","))
        exif = {"0th": {piexif.ImageIFD.Software: b"carnet-de-terrain demo"},
                "Exif": {piexif.ExifIFD.DateTimeOriginal: t.strftime("%Y:%m:%d %H:%M:%S").encode(),
                         piexif.ExifIFD.OffsetTimeOriginal: t.strftime("%z")[:3].encode() + b":" + t.strftime("%z")[3:].encode()},
                "GPS": {piexif.GPSIFD.GPSLatitudeRef: b"N" if lat >= 0 else b"S", piexif.GPSIFD.GPSLatitude: deg_to_dms(lat),
                        piexif.GPSIFD.GPSLongitudeRef: b"E" if lon >= 0 else b"W", piexif.GPSIFD.GPSLongitude: deg_to_dms(lon)}}
        name = f"IMG_{t.strftime('%Y%m%d_%H%M%S')}.jpg"
        img.save(OUT / "photos" / name, quality=88, exif=piexif.dump(exif))
        tx = o["taxon"]
        truth["photos"][name] = {"sci": tx["name"], "fr": tx.get("preferred_common_name"), "rank": tx["rank"], "inat": o["uri"],
                                 **({"photographed_on": o.get("observed_on")} if slot else {})}
        credits.append(f"| photos/{name} | {o['user']['login']} | {p['license_code'].upper()} | {o['uri']} |")
        print("photo", name, tx["name"])
    obs = get_obs([s[0] for s in SOUND_OBS])
    for oid, hhmmss in SOUND_OBS:
        o = obs[oid]; s = o["sounds"][0]
        raw = OUT / "sons" / "_tmp"
        raw.write_bytes(S.get(s["file_url"], timeout=120).content)
        name = f"REC_{DAY.replace('-', '')}_{hhmmss.replace(':', '')}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-t", "75", "-ac", "1", "-ar", "48000",
                        "-b:a", "96k", str(OUT / "sons" / name)], check=True)
        raw.unlink()
        tx = o["taxon"]
        truth["sons"][name] = {"sci": tx["name"], "fr": tx.get("preferred_common_name"), "inat": o["uri"], "recorded_on": o.get("observed_on")}
        credits.append(f"| sons/{name} | {o['user']['login']} | {s['license_code'].upper()} | {o['uri']} |")
        print("son", name, tx["name"])
    (OUT / "ground_truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "CREDITS.md").write_text(encoding="utf-8", data=
        "# Crédits de la balade de démonstration\n\n" + W["intro"] + "\n\n"
        "| Fichier | Auteur (iNaturalist) | Licence | Source |\n|---|---|---|---|\n" + "\n".join(credits) + "\n")

if __name__ == "__main__":
    main()
