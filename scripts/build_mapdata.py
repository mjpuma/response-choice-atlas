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
        {"n": "Martissant road (blocked corridor to the south)", "lon": -72.365, "lat": 18.523, "k": "conflict"},
        {"n": "Port-au-Prince port (container looted)", "lon": -72.350, "lat": 18.555, "k": "conflict"},
        {"n": "Toussaint Louverture airport (closed March to late May)", "lon": -72.292, "lat": 18.580, "k": "conflict"},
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
        "flag_note", "confidence", "choice_group", "driver_group", "passage_status"]
roads = json.load(open("data/roads.geojson"))["features"]
hti["roads"] = [f for f in roads if f["properties"]["country"] == "HTI"]
phl["roads"] = [f for f in roads if f["properties"]["country"] == "PHL"]
data = {"HTI": rnd(hti), "PHL": rnd(phl), "rows": df[cols].to_dict("records")}
s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
open("site/mapdata.json", "w").write(s)
print(len(s) // 1024, "KB")
print({k: len(v) for k, v in counts.items()})
