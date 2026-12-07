"""Read a walk folder: photos (EXIF time + GPS), sound recordings, optional GPX."""
from __future__ import annotations

import datetime as dt
import pathlib
import re
from dataclasses import dataclass, field

from PIL import Image

PHOTO_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
SOUND_EXT = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac"}
TIME_IN_NAME = re.compile(r"(20\d\d)[-_]?(\d\d)[-_]?(\d\d)[-_T ]?(\d\d)[-_:hH]?(\d\d)[-_:mM]?(\d\d)")


@dataclass
class Media:
    kind: str  # "photo" or "son"
    path: pathlib.Path
    time: dt.datetime
    lat: float | None = None
    lon: float | None = None


@dataclass
class Walk:
    folder: pathlib.Path
    photos: list[Media] = field(default_factory=list)
    sounds: list[Media] = field(default_factory=list)
    track: list[tuple[dt.datetime, float, float]] = field(default_factory=list)

    @property
    def all(self) -> list[Media]:
        return sorted(self.photos + self.sounds, key=lambda m: m.time)

    def _heures(self) -> list[dt.datetime]:
        # la trace GPS du téléphone commence au départ, souvent avant la première photo ; dite à l'heure des photos
        tz = self.all[0].time.tzinfo if self.all else None
        return [m.time for m in self.all] + [t.astimezone(tz) for t, _, _ in self.track]

    @property
    def start(self) -> dt.datetime:
        return min(self._heures())

    @property
    def end(self) -> dt.datetime:
        return max(self._heures())

    @property
    def centre(self) -> tuple[float, float]:
        pts = [(m.lat, m.lon) for m in self.all if m.lat is not None]
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _dms(v) -> float:
    d, m, s = (float(x[0]) / float(x[1]) if isinstance(x, tuple) else float(x) for x in v)
    return d + m / 60 + s / 3600


def read_photo(path: pathlib.Path) -> Media | None:
    with Image.open(path) as img:
        exif = img.getexif()
    ifd = exif.get_ifd(0x8769)  # Exif
    gps = exif.get_ifd(0x8825)  # GPS
    raw = ifd.get(36867) or exif.get(306)  # DateTimeOriginal / DateTime
    if not raw:
        t = dt.datetime.fromtimestamp(path.stat().st_mtime).astimezone()
    else:
        t = dt.datetime.strptime(raw.strip("\x00"), "%Y:%m:%d %H:%M:%S")
        off = ifd.get(36881)  # OffsetTimeOriginal "+02:00"
        if off:
            sign = 1 if off[0] == "+" else -1
            hh, mm = off[1:].split(":")
            t = t.replace(tzinfo=dt.timezone(sign * dt.timedelta(hours=int(hh), minutes=int(mm))))
        else:
            t = t.astimezone()
    lat = lon = None
    if gps and 2 in gps and 4 in gps:
        lat = _dms(gps[2]) * (-1 if gps.get(1) == "S" else 1)
        lon = _dms(gps[4]) * (-1 if gps.get(3) == "W" else 1)
    return Media("photo", path, t, lat, lon)


def read_sound(path: pathlib.Path, tz) -> Media:
    m = TIME_IN_NAME.search(path.stem)
    if m:
        t = dt.datetime(*map(int, m.groups()), tzinfo=tz)
    else:
        t = dt.datetime.fromtimestamp(path.stat().st_mtime, tz)
    return Media("son", path, t)


def read_gpx(path: pathlib.Path):
    import gpxpy
    g = gpxpy.parse(path.read_text(encoding="utf-8"))
    utc = dt.timezone.utc  # une heure GPX sans fuseau est en temps universel
    pts = [(p.time if p.time.tzinfo else p.time.replace(tzinfo=utc), p.latitude, p.longitude)
           for t in g.tracks for s in t.segments for p in s.points if p.time]
    return sorted(pts, key=lambda p: p[0])


def _interpolate(t: dt.datetime, pts: list[tuple[dt.datetime, float, float]]):
    if not pts:
        return None, None
    if t <= pts[0][0]:
        return pts[0][1], pts[0][2]
    for (t0, a0, o0), (t1, a1, o1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            f = (t - t0).total_seconds() / max(1.0, (t1 - t0).total_seconds())
            return a0 + f * (a1 - a0), o0 + f * (o1 - o0)
    return pts[-1][1], pts[-1][2]


def scan(folder: str | pathlib.Path) -> Walk:
    folder = pathlib.Path(folder)
    walk = Walk(folder)
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    for p in files:
        if p.suffix.lower() in PHOTO_EXT:
            m = read_photo(p)
            if m:
                walk.photos.append(m)
        elif p.suffix.lower() == ".gpx":
            walk.track = read_gpx(p)
    tz = walk.photos[0].time.tzinfo if walk.photos else dt.datetime.now().astimezone().tzinfo
    for p in files:
        if p.suffix.lower() in SOUND_EXT:
            walk.sounds.append(read_sound(p, tz))
    walk.photos.sort(key=lambda m: m.time)
    walk.sounds.sort(key=lambda m: m.time)
    ref = walk.track or [(m.time, m.lat, m.lon) for m in walk.photos if m.lat is not None]
    for m in walk.photos + walk.sounds:
        if m.lat is None:
            m.lat, m.lon = _interpolate(m.time, ref)
    return walk
