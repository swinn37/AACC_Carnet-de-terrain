"""La carte : projection, itinéraire recalé sur les sentiers, lieu-dit le plus proche, SVG aquarelle.
Les tuiles OpenStreetMap sont fabriquées ici et posées dans le cache : aucun réseau."""
import json
import math
import xml.etree.ElementTree as ET

import mapbox_vector_tile
import pytest

from carnet import mapping

TX, TY = 8315, 5666  # une tuile de la forêt de Fontainebleau, au zoom 14


def latlon(x: float, y: float, tx: int = TX, ty: int = TY) -> tuple[float, float]:
    """Point d'une tuile (0 à 4096, y vers le bas) -> latitude, longitude."""
    n = 2 ** mapping.Z * mapping.EXT
    X, Y = tx * mapping.EXT + x, ty * mapping.EXT + y
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n)))), X / n * 360 - 180


def pose_tuile(cache, layers: dict, tx: int = TX, ty: int = TY):
    d = cache / "tuiles"
    d.mkdir(parents=True, exist_ok=True)
    tile = mapbox_vector_tile.encode([{"name": k, "features": v} for k, v in layers.items()],
                                     default_options={"y_coord_down": True})
    (d / f"{mapping.Z}_{tx}_{ty}.pbf").write_bytes(tile)


def points(*xy):
    out = []
    for i, (x, y) in enumerate(xy, 1):
        lat, lon = latlon(x, y)
        out.append({"lat": lat, "lon": lon, "kind": "photo" if i % 2 else "son", "time": f"{9 + i} h 00", "n": str(i),
                    "path": f"media{i}"})
    return out


def test_projection():
    x, y = mapping.lonlat_to_world(0, 0)
    assert (x, y) == (pytest.approx(2 ** 13 * 4096), pytest.approx(2 ** 13 * 4096))
    lat, lon = latlon(1000, 3000)
    x, y = mapping.lonlat_to_world(lat, lon)
    assert (x - TX * 4096, y - TY * 4096) == (pytest.approx(1000, abs=1e-3), pytest.approx(3000, abs=1e-3))
    assert mapping.metres_per_unit(0) == pytest.approx(40075016.686 / 2 ** 14 / 4096)
    assert mapping.metres_per_unit(48.4) == pytest.approx(mapping.metres_per_unit(0) * math.cos(math.radians(48.4)))


def test_sans_tuiles_l_itineraire_va_en_ligne_droite(tmp_path):
    pts = points((1200, 2000), (2700, 2000))
    carte = mapping.build_map(pts, tmp_path, online=False)
    droit = 1500 * mapping.metres_per_unit(pts[0]["lat"]) / 1000
    assert carte["km"] == pytest.approx(droit, rel=1e-3)
    svg = ET.fromstring(carte["svg"])  # du SVG bien formé
    assert svg.get("viewBox") == f"0 0 {carte['width']} {carte['height']}"
    assert carte["width"] == 1100 and carte["height"] == pytest.approx(1100 / 1.5, abs=1)  # page à l'italienne 3:2
    assert carte["svg"].count('class="repere"') == 2
    assert "départ 10 h 00" in carte["svg"] and "arrivée 11 h 00" in carte["svg"]
    assert all("near" not in p for p in pts)


def test_itineraire_recale_sur_les_sentiers_et_lieu_dit(tmp_path):
    a, b = (1200, 2000), (2700, 2000)
    pose_tuile(tmp_path, {
        # le sentier contourne par le nord : 300 + 1500 + 300 unités au lieu de 1500 en ligne droite
        "transportation": [{"geometry": "LINESTRING (1200 2000, 1200 1700, 2700 1700, 2700 2000)", "properties": {"class": "path"}}],
        "landcover": [{"geometry": "POLYGON ((0 0, 4096 0, 4096 4096, 0 4096, 0 0))", "properties": {"class": "wood"}}],
        "poi": [{"geometry": "POINT (1250 2050)", "properties": {"name": "Belvedere", "name:fr": "Belvédère des Hirondelles",
                                                                 "class": "viewpoint"}},
                {"geometry": "POINT (2650 2050)", "properties": {"name": "Boulangerie", "class": "shop"}}],  # pas un repère
    })
    pts = points(a, b)
    carte = mapping.build_map(pts, tmp_path, online=False)
    mpu = mapping.metres_per_unit(pts[0]["lat"])
    assert carte["km"] == pytest.approx(2100 * mpu / 1000, rel=0.02)
    assert pts[0]["near"] == "Belvédère des Hirondelles"  # à 28 m
    assert "near" not in pts[1]  # le belvédère est à 570 m, la boulangerie n'est pas un lieu-dit
    assert "Belvédère des Hirondelles" in carte["svg"] and "Boulangerie" not in carte["svg"]
    assert 'fill="#8fb07a"' in carte["svg"]  # le lavis vert de la forêt
    ET.fromstring(carte["svg"])


def test_detour_trop_long_refuse(tmp_path):
    # un sentier qui fait 6 fois la distance : l'agent garde la ligne droite plutôt que d'inventer un détour
    pose_tuile(tmp_path, {"transportation": [
        {"geometry": "LINESTRING (1200 2000, 1200 200, 2700 200, 2700 2000)", "properties": {"class": "track"}}]})
    pts = points((1200, 2000), (2700, 2000))
    carte = mapping.build_map(pts, tmp_path, online=False)
    assert carte["km"] == pytest.approx(1500 * mapping.metres_per_unit(pts[0]["lat"]) / 1000, rel=1e-3)


def test_boucle_un_seul_drapeau_et_reperes_ecartes(tmp_path):
    pts = points((2000, 2000), (2010, 2005), (2600, 2400), (2003, 2002))
    carte = mapping.build_map(pts, tmp_path, online=False)
    assert "départ 10 h 00 · retour 13 h 00" in carte["svg"] and "arrivée" not in carte["svg"]
    assert carte["svg"].count('class="repere"') == 4
    assert carte["svg"].count('r="2.5"') >= 2  # repères superposés : décalés, avec un trait vers leur vrai point


def test_nom_echappe_dans_le_svg(tmp_path):
    pose_tuile(tmp_path, {"water_name": [{"geometry": "POINT (1900 2100)", "properties": {"name": "Mare <aux> Fées & Cie"}}]})
    carte = mapping.build_map(points((1200, 2000), (2700, 2000)), tmp_path, online=False)
    assert "Mare &lt;aux&gt; Fées &amp; Cie" in carte["svg"]
    ET.fromstring(carte["svg"])


def test_couche_hors_du_cadre_sans_trace_vide(tmp_path):
    # un marais tout entier hors du cadre de la carte : avant, il laissait un <path d="MZ"> que le navigateur
    # signalait en erreur dans la console
    pose_tuile(tmp_path, {
        "landcover": [{"geometry": "POLYGON ((0 0, 4096 0, 4096 4096, 0 4096, 0 0))", "properties": {"class": "wood"}},
                      {"geometry": "POLYGON ((3950 40, 4050 40, 4050 120, 3950 120, 3950 40))", "properties": {"class": "wetland"}}],
        "transportation": [{"geometry": "LINESTRING (3960 60, 4040 100)", "properties": {"class": "track"}}],
    })
    carte = mapping.build_map(points((1200, 2000), (2700, 2000)), tmp_path, online=False)
    traces = [p.get("d") for p in ET.fromstring(carte["svg"]).iter("{http://www.w3.org/2000/svg}path")]
    assert traces and all(d and d not in ("M", "MZ") and len(d) > 3 for d in traces)
    assert 'fill="#8fb07a"' in carte["svg"]  # la forêt, elle, est bien peinte


def test_trace_d_une_geometrie_vide():
    from shapely.geometry import GeometryCollection, LineString, Polygon
    fx = lambda x, y: (x, y)  # noqa: E731
    assert mapping._path_d(Polygon(), fx) == "" and mapping._path_d(LineString(), fx) == ""
    assert mapping._path_d(GeometryCollection([Polygon(), LineString([(0, 0), (1, 1)])]), fx) == "M0.0,0.0L1.0,1.0"


def _film(carte):
    """Les clés du film [moment, part du trajet, heure] et les repères (numéro, moment où ils apparaissent)."""
    svg = ET.fromstring(carte["svg"])
    ns = "{http://www.w3.org/2000/svg}"
    obs = [(g.get("data-n"), float(g.get("data-u"))) for g in svg.iter(ns + "g") if g.get("class") == "obs"]
    return json.loads(svg.get("data-film")), obs


def _croissant(valeurs):
    return all(a <= b for a, b in zip(valeurs, valeurs[1:]))


def test_film_de_la_balade(tmp_path):
    # trois observations sur une ligne droite, à 10 h, 11 h et 12 h : 1500 unités puis 200
    pts = points((1200, 2000), (2700, 2000), (2900, 2000))
    carte = mapping.build_map(pts, tmp_path, online=False)
    cles, obs = _film(carte)
    assert cles[0] == [0, 0, 10 * 3600] and cles[-1] == [1, 1, 12 * 3600]
    # à 11 h, la moitié du temps mais 88 % du chemin : le film avance de la moyenne des deux
    assert cles[1][1] == pytest.approx(1500 / 1700, abs=1e-3) and cles[1][0] == pytest.approx((0.5 + 1500 / 1700) / 2, abs=1e-3)
    assert [n for n, _ in obs] == ["1", "2", "3"] and [u for _, u in obs] == pytest.approx([k[0] for k in cles], abs=1e-4)
    # un repère par observation, l'itinéraire à part pour être dévoilé, l'arrivée montrée à la fin
    assert carte["svg"].count('class="obs"') == 3 and carte["svg"].count('class="repere"') == 3
    assert carte["svg"].count('class="trajet"') == 1 and 'class="depart arrivee"' in carte["svg"]


def test_film_suit_les_heures_de_la_trace(tmp_path):
    # la trace GPS avec ses heures : 30 min de marche, une halte de 30 min au milieu, 30 min de marche
    pts = points((1200, 2000), (1950, 2000), (2700, 2000))
    for p, t in zip(pts, (9 * 3600, 9 * 3600 + 45 * 60, 10 * 3600 + 30 * 60)):
        p["t"] = t
    trace = []
    for i in range(101):
        t = 9 * 3600 + i * 36 + (1800 if i > 50 else 0)
        trace.append((*latlon(1200 + i * 15, 2000), t))
    trace.insert(51, (*latlon(1950, 2000), 9 * 3600 + 50 * 36 + 1800))  # toujours au même endroit, une demi-heure après
    carte = mapping.build_map(pts, tmp_path, online=False, trace=trace)
    cles, obs = _film(carte)
    for i in range(3):
        assert _croissant([k[i] for k in cles])
    assert (cles[0][2], cles[-1][2]) == (9 * 3600, 10 * 3600 + 30 * 60)
    # pendant la halte, le trajet n'avance pas mais le film, lui, continue (l'heure tourne)
    a, b = max(zip(cles, cles[1:]), key=lambda ab: ab[1][2] - ab[0][2])
    assert b[2] - a[2] >= 1800 and b[1] - a[1] < 0.04 and b[0] - a[0] > 0.15  # un sixième du film, à moins de 4 % du chemin
    # la photo de la halte apparaît pendant la halte, à son heure
    u = dict(obs)
    assert u["1"] == 0 and u["3"] == 1 and a[0] < u["2"] < b[0]


def test_film_d_une_trace_sans_heures(tmp_path):
    pts = points((1200, 2000), (2700, 2000))
    trace = [latlon(1200 + i * 15, 2000) for i in range(101)]
    cles, obs = _film(mapping.build_map(pts, tmp_path, online=False, trace=trace))
    assert _croissant([k[0] for k in cles]) and _croissant([k[1] for k in cles])
    assert (cles[0][2], cles[-1][2]) == (10 * 3600, 11 * 3600)  # au pas régulier, de la première observation à la dernière
    assert [u for _, u in obs] == [0, 1]


def test_film_d_une_longue_trace_allege():
    cles, u = mapping._film([float(i) for i in range(3000)], [36000.0 + i for i in range(3000)], [36000.0])
    assert len(u) == 3000 and len(cles) == 400 and cles[0] == [0, 0, 36000] and cles[-1] == [1, 1, 38999]
    assert mapping._u_a(cles, 36000 + 1500) == pytest.approx(0.5, abs=0.01)
    assert mapping._u_a(cles, 0) == 0 and mapping._u_a(cles, 10 ** 6) == 1 and mapping._u_a(cles, None) == 0
    # une seule observation, à une seule heure : le film ne divise pas par zéro
    assert mapping._film([0.0, 0.0], [36000.0, 36000.0], [36000.0]) == ([[0, 0, 36000], [1, 0, 36000]], [0.0, 1.0])
    assert mapping._secondes({"time": "0 h 40"}) == 2400 and mapping._secondes({"time": "?"}) is None
