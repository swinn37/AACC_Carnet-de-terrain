"""Paint the map of the walk as a watercolor, from OpenStreetMap vector tiles.

Tiles (OpenFreeMap, OSM data) are cached on disk, so a region downloaded once
works offline. The route is rebuilt along the real forest paths between the
places where photos and recordings were taken.
"""
from __future__ import annotations

import bisect
import json
import math
import pathlib
import re

import requests

Z = 14
EXT = 4096
TILEJSON = "https://tiles.openfreemap.org/planet"
UA = {"User-Agent": "carnet-de-terrain/0.1"}

WASH = {  # landcover class -> (colour, opacity)
    "farmland": ("#e9d9a6", 0.55), "grass": ("#c9d48e", 0.55), "wood": ("#8fb07a", 0.62),
    "sand": ("#e8c98f", 0.75), "rock": ("#b9aea6", 0.75), "wetland": ("#9fc2b3", 0.6),
}
ROADS = {  # class -> (width, dash, colour)
    "secondary": (3.2, "", "#8a6a4f"), "tertiary": (2.6, "", "#8a6a4f"), "minor": (1.8, "", "#8a6a4f"),
    "service": (1.3, "", "#8a6a4f"), "track": (1.3, "5 4", "#7d6450"), "path": (1.0, "2 4", "#7d6450"),
}
ROUTABLE = {"secondary", "tertiary", "minor", "service", "track", "path"}


def lonlat_to_world(lat: float, lon: float) -> tuple[float, float]:
    n = 2 ** Z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x * EXT, y * EXT


def world_to_lonlat(x: float, y: float) -> tuple[float, float]:
    """L'inverse de lonlat_to_world : (lat, lon) d'un point de la carte."""
    n = 2 ** Z
    lon = x / EXT / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / EXT / n))))
    return lat, lon


def metres_per_unit(lat: float) -> float:
    return 40075016.686 * math.cos(math.radians(lat)) / (2 ** Z) / EXT


class TileCache:
    def __init__(self, cache_dir: pathlib.Path, online: bool = True):
        self.dir = pathlib.Path(cache_dir) / "tuiles"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.online = online
        self._url = None

    def url(self):
        if self._url is None:
            self._url = requests.get(TILEJSON, headers=UA, timeout=20).json()["tiles"][0]
        return self._url

    def get(self, x: int, y: int) -> dict:
        import mapbox_vector_tile
        f = self.dir / f"{Z}_{x}_{y}.pbf"
        if not f.exists():
            if not self.online:
                return {}
            r = requests.get(self.url().format(z=Z, x=x, y=y), headers=UA, timeout=30)
            r.raise_for_status()
            f.write_bytes(r.content)
        return mapbox_vector_tile.decode(f.read_bytes(), default_options={"y_coord_down": True})


def _to_world(geom: dict, tx: int, ty: int):
    from shapely.geometry import shape
    from shapely.affinity import affine_transform
    g = shape(geom)
    return affine_transform(g, [1, 0, 0, 1, tx * EXT, ty * EXT])


def _path_d(geom, fx, closed=True) -> str:
    """Le tracé SVG d'une géométrie ; "" si elle est vide (un « MZ » seul, le navigateur le signale en erreur)."""
    out = []
    polys = getattr(geom, "geoms", [geom])
    for g in polys:
        if g.is_empty:  # une couche tout entière hors du cadre de la carte
            continue
        if g.geom_type == "Polygon":
            for ring in [g.exterior, *g.interiors]:
                pts = [fx(x, y) for x, y in ring.coords]
                if len(pts) >= 3:
                    out.append("M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in pts) + "Z")
        elif g.geom_type == "LineString":
            pts = [fx(x, y) for x, y in g.coords]
            if len(pts) >= 2:
                out.append("M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in pts))
        elif hasattr(g, "geoms"):
            out.append(_path_d(g, fx, closed))
    return "".join(out)


def build_map(points: list[dict], cache_dir, width: int = 1100, online: bool = True,
              trace: list[tuple[float, float]] | None = None, heures: tuple[str, str] | None = None,
              couleurs: tuple[str, str] = ("#c8505a", "#a3333d"), autres: list | None = None, drapeaux: bool = True) -> dict:
    """points: [{"lat", "lon", "n", "kind", "time", "t"}] in walk order ("t": seconds since midnight, optional).
    Returns svg + route length. trace: the phone's GPS track as (lat, lon) or (lat, lon, t) in walk order; the route
    then follows it, and only its gaps (screen off, no signal) are rebuilt along the paths. heures: start and end
    times for the flags. The svg also carries the replay of the walk (data-film), played by the notebook.
    couleurs: wash and ink of the route. autres: other routes painted under it, [(chemin en (lat, lon), (lavis, encre))]
    (the same trail at another season, carnet/saisons.py). drapeaux: False for no start / end labels."""
    from shapely.geometry import box, LineString, Point
    from shapely.ops import unary_union
    import networkx as nx
    from scipy.spatial import cKDTree

    wpts = [lonlat_to_world(p["lat"], p["lon"]) for p in points]
    lat0 = sum(p["lat"] for p in points) / len(points)
    mpu = metres_per_unit(lat0)
    temps_pts = [_secondes(p) for p in points]
    chemin, chemin_t = wpts, temps_pts
    if trace:
        chemin, chemin_t = [], []
        for pt in trace:  # one point every 12 m: GPS jitter neither draws loops nor adds distance
            q = lonlat_to_world(pt[0], pt[1])
            if not chemin or math.dist(q, chemin[-1]) * mpu >= 12:
                chemin.append(q)
                chemin_t.append(pt[2] if len(pt) > 2 else None)
        q = lonlat_to_world(*trace[-1][:2])
        if len(chemin) > 1 and q != chemin[-1]:
            chemin.append(q)
            chemin_t.append(trace[-1][2] if len(trace[-1]) > 2 else None)
        if len(chemin) < 2:  # le GPS n'a eu qu'un point : les observations font le chemin
            chemin, chemin_t = wpts, temps_pts
    if len(chemin) < 2:  # une seule observation : un trait de longueur nulle plutôt qu'une erreur
        chemin, chemin_t = chemin * 2, chemin_t * 2
    xs, ys = [p[0] for p in wpts + chemin], [p[1] for p in wpts + chemin]
    pad = max(0.12 * max(max(xs) - min(xs), max(ys) - min(ys)), 350 / mpu)
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    # landscape 3:2 page
    w, h = x1 - x0, y1 - y0
    if w / h < 1.5:
        d = (1.5 * h - w) / 2; x0 -= d; x1 += d
    else:
        d = (w / 1.5 - h) / 2; y0 -= d; y1 += d
    scale = width / (x1 - x0)
    height = int((y1 - y0) * scale)
    fx = lambda x, y: ((x - x0) * scale, (y - y0) * scale)  # noqa: E731
    clip = box(x0, y0, x1, y1)

    tiles = TileCache(cache_dir, online)
    cover: dict[str, list] = {}
    water, roads, labels, lines_for_graph = [], {}, [], []
    for tx in range(int(x0 // EXT), int(x1 // EXT) + 1):
        for ty in range(int(y0 // EXT), int(y1 // EXT) + 1):
            t = tiles.get(tx, ty)
            for f in t.get("landcover", {}).get("features", []):
                c = f["properties"].get("class")
                if c in WASH:
                    cover.setdefault(c, []).append(_to_world(f["geometry"], tx, ty))
            for f in t.get("water", {}).get("features", []):
                water.append(_to_world(f["geometry"], tx, ty))
            for f in t.get("transportation", {}).get("features", []):
                c = f["properties"].get("class")
                if c in ROADS:
                    g = _to_world(f["geometry"], tx, ty)
                    roads.setdefault(c, []).append(g)
                    if c in ROUTABLE and g.geom_type in ("LineString", "MultiLineString"):
                        lines_for_graph.append(g)
            for layer, kinds in (("water_name", None), ("mountain_peak", None), ("poi", {"attraction", "viewpoint", "place_of_worship", "information"})):
                for f in t.get(layer, {}).get("features", []):
                    pr = f["properties"]
                    if not pr.get("name") or (kinds and pr.get("class") not in kinds and pr.get("subclass") not in kinds):
                        continue
                    g = _to_world(f["geometry"], tx, ty)
                    c = g.centroid
                    if clip.contains(c):
                        labels.append({"name": pr.get("name:fr") or pr["name"], "x": c.x, "y": c.y, "layer": layer})

    def merged(geoms):
        u = unary_union([g.buffer(0) for g in geoms if not g.is_empty])
        return u.intersection(clip).simplify(2.0)

    # ---- route along the paths
    route, sommet = [chemin[0]], [0]  # sommet: where each point of the chemin lands in the route
    # following a GPS track, only a real gap is rebuilt, and without a long detour
    seuil, detour = (120, 1.6) if trace else (40, 2.5)
    graph_ok = bool(lines_for_graph)
    if graph_ok:
        net = unary_union([g for g in lines_for_graph])
        G = nx.Graph()
        for seg in getattr(net, "geoms", [net]):
            cs = [(round(x / 2) * 2, round(y / 2) * 2) for x, y in seg.coords]
            for a, b in zip(cs, cs[1:]):
                if a != b:
                    G.add_edge(a, b, w=math.dist(a, b))
        nodes = list(G.nodes)
        tree = cKDTree(nodes)
    for a, b in zip(chemin, chemin[1:]):
        straight = math.dist(a, b)
        seg = [b]
        if graph_ok and straight * mpu > seuil:
            da, ia = tree.query(a)
            db, ib = tree.query(b)
            if da * mpu < 160 and db * mpu < 160:
                try:
                    path = nx.shortest_path(G, nodes[ia], nodes[ib], weight="w")
                    plen = sum(math.dist(p, q) for p, q in zip(path, path[1:]))
                    if plen < detour * straight + (100 if trace else 300) / mpu:
                        seg = list(path) + [b]
                except nx.NetworkXNoPath:
                    pass
        route.extend(seg)
        sommet.append(len(route) - 1)
    route_len_km = sum(math.dist(p, q) for p, q in zip(route, route[1:])) * mpu / 1000
    route_ls = LineString(route).simplify(1.5)
    cumul = [0.0]
    for p, q in zip(route, route[1:]):
        cumul.append(cumul[-1] + math.dist(p, q))
    cles, u_chemin = _film([cumul[k] for k in sommet], chemin_t, temps_pts)
    # the moment each observation shows up: its own key when it makes the chemin, else its time along the track
    u_pts = u_chemin if chemin is wpts else [_u_a(cles, t) for t in temps_pts]

    # ---- nearest named place for every point (used in the notes)
    for p, (wx, wy) in zip(points, wpts):
        best = min(labels, key=lambda L: math.dist((L["x"], L["y"]), (wx, wy)), default=None)
        if best and math.dist((best["x"], best["y"]), (wx, wy)) * mpu < 450:
            p["near"] = best["name"]

    # ---- SVG
    parts = [f'<svg class="carte" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" '
             f'aria-label="Carte aquarelle de la balade" data-film="{json.dumps(cles, separators=(",", ":"))}">',
             '<defs>'
             '<filter id="wash" x="-10%" y="-10%" width="120%" height="120%">'
             '<feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves="3" seed="4" result="n"/>'
             '<feDisplacementMap in="SourceGraphic" in2="n" scale="22" xChannelSelector="R" yChannelSelector="G" result="d"/>'
             '<feGaussianBlur in="d" stdDeviation="2.2" result="b"/>'
             '<feMorphology in="b" operator="erode" radius="3" result="inner"/>'
             '<feComposite in="b" in2="inner" operator="out" result="rim"/>'
             '<feComponentTransfer in="rim" result="rim2"><feFuncA type="linear" slope="0.55"/></feComponentTransfer>'
             '<feTurbulence type="fractalNoise" baseFrequency="0.35" numOctaves="2" seed="9" result="g"/>'
             '<feColorMatrix in="g" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -0.7 1.15" result="ga"/>'
             '<feComposite in="b" in2="ga" operator="in" result="grain"/>'
             '<feMerge><feMergeNode in="grain"/><feMergeNode in="rim2"/></feMerge></filter>'
             '<filter id="wash2" x="-10%" y="-10%" width="120%" height="120%">'
             '<feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="2" seed="11" result="n"/>'
             '<feDisplacementMap in="SourceGraphic" in2="n" scale="14" xChannelSelector="G" yChannelSelector="R" result="d"/>'
             '<feGaussianBlur in="d" stdDeviation="3.5"/></filter>'
             '<filter id="ink"><feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="2" result="n"/>'
             '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.5" xChannelSelector="R" yChannelSelector="G"/></filter>'
             '<marker id="fleche" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             '<path d="M0,1 L9,5 L0,9" fill="none" stroke="#a3333d" stroke-width="1.6"/></marker>'
             '</defs>']
    for cls in ("farmland", "grass", "wood", "wetland", "sand", "rock"):
        if cls in cover:
            col, op = WASH[cls]
            d = _path_d(merged(cover[cls]), fx)
            if d:
                parts.append(f'<g opacity="{op * 0.55:.2f}" filter="url(#wash2)"><path d="{d}" fill="{col}"/></g>')
                parts.append(f'<g opacity="{op:.2f}" filter="url(#wash)"><path d="{d}" fill="{col}"/></g>')
    if water:
        d = _path_d(merged(water), fx)
        if d:
            parts.append(f'<g opacity="0.8" filter="url(#wash)"><path d="{d}" fill="#8fb8cf"/></g>')
    parts.append('<g filter="url(#ink)" fill="none" stroke-linecap="round" opacity="0.7">')
    for cls in ("path", "track", "service", "minor", "tertiary", "secondary"):
        if cls in roads:
            wdt, dash, col = ROADS[cls]
            d = _path_d(unary_union(roads[cls]).intersection(clip), fx)
            da = f' stroke-dasharray="{dash}"' if dash else ""
            if d:
                parts.append(f'<path d="{d}" stroke="{col}" stroke-width="{wdt}"{da} opacity="0.75"/>')
    parts.append("</g>")
    # route: a soft red wash under a dotted ink line (other routes first, underneath, in their own colours)
    for autre, (lavis, encre) in autres or []:
        if len(autre) < 2:
            continue
        ad = _path_d(LineString([lonlat_to_world(la, lo) for la, lo in autre]), fx)
        parts.append(f'<path d="{ad}" fill="none" stroke="{lavis}" stroke-width="16" opacity="0.3" stroke-linecap="round" stroke-linejoin="round" filter="url(#wash2)"/>')
        parts.append(f'<path d="{ad}" fill="none" stroke="{encre}" stroke-width="3.2" stroke-dasharray="7 6" stroke-linecap="round" stroke-linejoin="round" filter="url(#ink)"/>')
    rd = _path_d(route_ls, fx)
    parts.append('<g class="trajet">')
    parts.append(f'<path d="{rd}" fill="none" stroke="{couleurs[0]}" stroke-width="12" opacity="0.28" stroke-linecap="round" stroke-linejoin="round" filter="url(#wash2)"/>')
    parts.append(f'<path d="{rd}" fill="none" stroke="{couleurs[1]}" stroke-width="3.2" stroke-dasharray="1 7" stroke-linecap="round" stroke-linejoin="round" filter="url(#ink)"/>')
    parts.append('</g>')
    # labels, without collisions
    placed = []
    for L in sorted(labels, key=lambda L: {"mountain_peak": 0, "water_name": 1}.get(L["layer"], 2)):
        lx, ly = fx(L["x"], L["y"])
        bw = 7.5 * len(L["name"])
        bbox = (lx - bw / 2, ly - 12, lx + bw / 2, ly + 6)
        if any(not (bbox[2] < b[0] or bbox[0] > b[2] or bbox[3] < b[1] or bbox[1] > b[3]) for b in placed):
            continue
        if bbox[0] < 8 or bbox[2] > width - 8 or bbox[1] < 8 or bbox[3] > height - 8 or len(placed) >= 14:
            continue
        placed.append(bbox)
        style = "lieu-eau" if L["layer"] == "water_name" else "lieu"
        parts.append(f'<text class="{style}" x="{lx:.0f}" y="{ly:.0f}" text-anchor="middle">{_esc(L["name"])}</text>')
    # observation markers, nudged apart when they overlap
    placed_m = []
    for p, (wx, wy), u in zip(points, wpts, u_pts):
        if p.get("n") is None:
            continue
        px, py = fx(wx, wy)
        ox, oy = px, py
        k = 0
        while any(math.dist((px, py), q) < 27 for q in placed_m) and k < 24:
            k += 1
            ang = k * 2.4
            px, py = ox + 15 * math.sqrt(k) * math.cos(ang), oy + 15 * math.sqrt(k) * math.sin(ang)
        placed_m.append((px, py))
        col = p.get("couleur") or ("#2f6b4f" if p["kind"] == "photo" else "#2f5d8a")
        label = str(p["n"])
        r = 13 if len(label) <= 2 else 9 + 4.2 * len(label) / 1.6
        # one group per observation: the notebook's replay shows it when the walker gets there
        parts.append(f'<g class="obs" data-u="{u:.4f}" data-n="{label}" data-h="{_esc(str(p.get("time") or ""))}" data-x="{px:.1f}" '
                     f'data-y="{py:.1f}" style="transform-origin:{px:.1f}px {py:.1f}px">')
        if (px, py) != (ox, oy):
            parts.append(f'<path d="M{ox:.1f},{oy:.1f} L{px:.1f},{py:.1f}" stroke="{col}" stroke-width="1.2" opacity="0.7"/>')
            parts.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="2.5" fill="{col}"/>')
        parts.append(f'<g class="repere" transform="translate({px:.1f},{py:.1f})">'
                     f'<ellipse rx="{r:.1f}" ry="13" fill="#fbf6ea" stroke="{col}" stroke-width="2.2" filter="url(#ink)"/>'
                     f'<text y="5.5" text-anchor="middle" fill="{col}">{label}</text></g></g>')
    # start / end flags
    h0, h1 = heures or (points[0]["time"], points[-1]["time"])
    sx, sy = fx(*chemin[0]); ex, ey = fx(*chemin[-1])
    if not drapeaux:
        pass
    elif math.dist((sx, sy), (ex, ey)) > 160:
        parts.append(f'<text class="depart" x="{sx:.0f}" y="{sy - 20:.0f}" text-anchor="middle">départ {h0}</text>')
        parts.append(f'<text class="depart arrivee" x="{ex:.0f}" y="{ey + 32:.0f}" text-anchor="middle">arrivée {h1}</text>')
    else:  # a loop: one label, so that the two do not overlap
        parts.append(f'<text class="depart" x="{sx:.0f}" y="{min(sy, ey) - 22:.0f}" text-anchor="middle">'
                     f'départ {h0} · retour {h1}</text>')
    # scale bar and north
    km = 1 if (x1 - x0) * mpu > 3000 else 0.5
    L = km * 1000 / mpu * scale
    bx, by = 34, height - 30
    parts.append(f'<g class="echelle" filter="url(#ink)"><path d="M{bx},{by} h{L:.1f}" stroke="#4a3a2c" stroke-width="2.2"/>'
                 f'<path d="M{bx},{by - 6} v12 M{bx + L:.1f},{by - 6} v12 M{bx + L / 2:.1f},{by - 4} v8" stroke="#4a3a2c" stroke-width="1.6"/>'
                 f'<text x="{bx + L / 2:.0f}" y="{by - 10}" text-anchor="middle">{km:g} km</text></g>')
    parts.append(f'<g class="nord" transform="translate({width - 46},{58})" filter="url(#ink)">'
                 '<path d="M0,-30 L9,8 L0,2 L-9,8 Z" fill="#4a3a2c" opacity="0.85"/><text y="-36" text-anchor="middle">N</text></g>')
    parts.append(f'<text class="credit-carte" x="{width - 10}" y="{height - 8}" text-anchor="end">'
                 '© contributeurs OpenStreetMap · tuiles OpenFreeMap</text>')
    parts.append("</svg>")
    # le chemin suivi, en (lat, lon) arrondis au mètre près, un point tous les 25 m au plus : la collection le garde
    # pour reconnaître le même sentier à une autre saison (carnet/saisons.py)
    suivi = [world_to_lonlat(x, y) for x, y in route_ls.simplify(25 / mpu).coords]
    return {"svg": "".join(parts), "km": route_len_km, "width": width, "height": height,
            "chemin": [(round(la, 5), round(lo, 5)) for la, lo in suivi]}


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _secondes(p: dict) -> float | None:
    """Seconds since midnight of a point: its "t", else read from its time ("10 h 42")."""
    if p.get("t") is not None:
        return float(p["t"])
    m = re.match(r"\s*(\d{1,2})\D+(\d{2})", str(p.get("time") or ""))
    return int(m[1]) * 3600 + int(m[2]) * 60 if m else None


def _film(dist: list[float], temps: list[float | None], obs: list[float | None], n_max: int = 400) -> tuple[list, list]:
    """The walk replayed in a few seconds, for the notebook. dist: distance along the route at each point of the
    chemin; temps: its time (seconds since midnight, or None). Returns the keys [u, share of the route, time], u going
    from 0 to 1 during the replay, and the u of each point of the chemin. u mixes time and distance half and half: a
    long stop does not freeze the replay, a fast stretch is not skipped."""
    n, D = len(dist), dist[-1]
    connus = [t for t in obs if t is not None]
    if any(t is None for t in temps):  # a track without times: an even pace between the first and the last observation
        a, b = (min(connus), max(connus)) if connus else (0.0, 0.0)
        temps = [a + (b - a) * (d / D if D else (i / (n - 1) if n > 1 else 0)) for i, d in enumerate(dist)]
    temps = list(temps)
    for i in range(1, n):  # a clock that never goes back (walk across midnight: t keeps counting)
        temps[i] = max(temps[i], temps[i - 1])
    T = temps[-1] - temps[0]
    u = []
    for i, (d, t) in enumerate(zip(dist, temps)):
        parts = ([(t - temps[0]) / T] if T > 0 else []) + ([d / D] if D > 0 else [])
        u.append(sum(parts) / len(parts) if parts else (i / (n - 1) if n > 1 else 1.0))
    cles = [[round(a, 4), round(d / D, 4) if D else 0, round(t)] for a, d, t in zip(u, dist, temps)]
    if len(cles) > n_max:  # a long GPS track: enough keys for the eye, not 3000 in the page
        pas = (len(cles) - 1) / (n_max - 1)
        cles = [cles[round(i * pas)] for i in range(n_max)]
    return cles, u


def _u_a(cles: list, t: float | None) -> float:
    """When the replay reaches time t (seconds since midnight)."""
    if t is None or not cles:
        return 0.0
    temps = [k[2] for k in cles]
    i = bisect.bisect_right(temps, t) - 1
    if i < 0:
        return cles[0][0]
    if i >= len(cles) - 1:
        return cles[-1][0]
    (u0, _, t0), (u1, _, t1) = cles[i], cles[i + 1]
    return u0 + (u1 - u0) * (t - t0) / (t1 - t0) if t1 > t0 else u0
