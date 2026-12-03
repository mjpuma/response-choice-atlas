"""Prepare simplified geometries and decision data for the map page."""
import json
import geopandas as gpd
import pandas as pd
from shapely.geometry.polygon import orient
from shapely.geometry import MultiPolygon, Polygon

import shapely

def d3wind(g):
    g = shapely.set_precision(g, 0.001)
    parts = [g] if isinstance(g, Polygon) else list(getattr(g, "geoms", []))
    parts = [orient(p, sign=-1.0) for p in parts if isinstance(p, Polygon) and p.area > 2e-5]
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else MultiPolygon(parts)

df = pd.read_csv("data/catalog_pilot.csv").fillna("")

def load(c, l, tol, keep=None):
    g = gpd.read_file(f"boundaries/{c}-{l}.geojson")[["shapeName", "geometry"]]
    if keep is not None:
        g = g[g.shapeName.isin(keep)]
    g["geometry"] = g.geometry.simplify(tol, preserve_topology=True).apply(d3wind)
    return g[g.geometry.notna()]


def line_feat(g, **props):
    g = shapely.set_precision(g, 0.001)
    if g.is_empty:
        return None
    return {"type": "Feature", "properties": props, "geometry": json.loads(gpd.GeoSeries([g]).to_json())["features"][0]["geometry"]}

def inner_borders(g):
    """Shared land borders between units, drawn once, so coastlines are not outlined."""
    geoms = list(g.geometry)
    out = []
    for i, a in enumerate(geoms):
        for b in geoms[i + 1:]:
            if a.distance(b) > 0.002:
                continue
            seg = a.boundary.intersection(b.buffer(0.002))
            seg = shapely.line_merge(shapely.unary_union([x for x in getattr(seg, "geoms", [seg]) if x.geom_type in ("LineString", "MultiLineString")]))
            if not seg.is_empty and seg.length > 0.005:
                out.append(seg)
    f = line_feat(shapely.unary_union(out))
    return [f] if f else []

def outline(g, tol, min_area):
    """Smoothed outline of a group of units, ignoring small islets."""
    u = shapely.unary_union(list(g.geometry)).buffer(0.01).buffer(-0.01).simplify(tol)
    parts = [x for x in getattr(u, "geoms", [u]) if x.area >= min_area]
    f = line_feat(shapely.unary_union([x.exterior for x in parts]))
    return [f] if f else []

# decision -> admin units
def units(geo):
    c, lvl, *names = geo.split("|")
    return c, lvl, names

counts = {}
for _, r in df.iterrows():
    c, lvl, names = units(r.geo)
    for n in names:
        counts.setdefault((c, lvl, n), []).append(r.entry_id)

def feats(g, c, lvl, extra=None):
    out = []
    for _, row in g.iterrows():
        ids = counts.get((c, lvl, row.shapeName), [])
        p = {"n": row.shapeName, "lvl": lvl, "ids": ids}
        if extra:
            p.update(extra(row.shapeName))
        out.append({"type": "Feature", "properties": p,
                    "geometry": json.loads(gpd.GeoSeries([row.geometry]).to_json())["features"][0]["geometry"]})
    return out

def rnd(o):
    if isinstance(o, float):
        return round(o, 3)
    if isinstance(o, list):
        return [rnd(x) for x in o]
    if isinstance(o, dict):
        return {k: rnd(v) for k, v in o.items()}
    return o

IPC4 = {"Port au Prince", "Cite Soleil", "Croix des Bouquets", "Anse a Galets", "Pointe a Raquette"}
hti1 = load("HTI", "ADM1", 0.002)
hti3 = load("HTI", "ADM3", 0.0015)
hti = {
    "adm1": feats(hti1, "HTI", "ADM1", lambda n: {"ipc": n == "Département de la Grande-Anse"}),
    "adm3": feats(hti3, "HTI", "ADM3", lambda n: {"ipc": n in IPC4}),
    "points": [
        {"n": "Martissant road (blocked corridor to the south)", "lon": -72.357, "lat": 18.529, "k": "conflict"},
        {"n": "Port-au-Prince port (container looted)", "lon": -72.350, "lat": 18.555, "k": "conflict"},
        {"n": "Toussaint Louverture airport (closed March to late May)", "lon": -72.295, "lat": 18.575, "k": "conflict"},
        {"n": "Cap-Haitien port and airport (alternative entry)", "lon": -72.200, "lat": 19.760, "k": "entry"},
    ],
}

CERF = {"Bicol Region", "Eastern Visayas", "Caraga"}
KAL = {"Western Visayas", "Central Visayas", "Eastern Visayas"}
phl1 = load("PHL", "ADM1", 0.008)
phl2 = load("PHL", "ADM2", 0.006)
phl3 = load("PHL", "ADM3", 0.002, keep=["Santa Praxedes", "Buguey"])
phl = {
    "adm1": feats(phl1, "PHL", "ADM1", lambda n: {"cerf": n in CERF, "kal": n in KAL}),
    "adm2": feats(phl2, "PHL", "ADM2"),
    "adm3": feats(phl3, "PHL", "ADM3"),
    "points": [{"n": "Fung-wong landfall, Dinalungan, Aurora, 9 Nov 2025", "lon": 121.84, "lat": 16.17, "k": "landfall"}],
}

cols = ["entry_id", "case", "org_name", "org_type", "decision_type", "response_option", "modality",
        "nutrition_link", "scale", "decision_date", "date_precision", "phase", "trigger_type", "trigger_detail",
        "info_cited", "constraints", "conflict_event", "alternatives_named", "geo", "geo_precision",
        "source_title", "source_url", "source_type", "passage", "rationale_timing", "reconstruction_flag",
        "flag_note", "confidence", "choice_group", "driver_group", "passage_status",
        "n_mentions", "reported_by", "conflict_note", "related_to"]
roads = json.load(open("data/roads.geojson"))["features"]
hti["borders"] = inner_borders(hti1)
phl["borders"] = inner_borders(phl1)
phl["cerf_line"] = outline(phl1[phl1.shapeName.isin(CERF)], 0.01, 0.03)
hti["roads"] = [f for f in roads if f["properties"]["country"] == "HTI"]
phl["roads"] = [f for f in roads if f["properties"]["country"] == "PHL"]
data = {"HTI": rnd(hti), "PHL": rnd(phl), "rows": df[cols].fillna("").to_dict("records")}
mentions = pd.read_csv("data/mentions.csv").fillna("")
data["mentions"] = mentions[["mention_id", "decision_id", "preferred", "match", "publisher", "reporter_type",
                             "source_title", "source_url", "source_date", "passage", "reports"]].to_dict("records")
data["shocks"] = pd.read_csv("data/shocks.csv").fillna("").to_dict("records")
s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
open("site/mapdata.json", "w").write(s)
print(len(s) // 1024, "KB")
print({k: len(v) for k, v in counts.items()})
