"""Prepare simplified geometries and decision data for the map page."""
import json
import os
os.environ.setdefault("OGR_GEOJSON_MAX_OBJ_SIZE", "0")  # full-detail Philippine files are over GDAL's default 200 MB object limit
import geopandas as gpd
import pandas as pd
from shapely.geometry.polygon import orient
from shapely.geometry import MultiPolygon, Polygon

import os
import shapely

# DETAIL scales every simplification tolerance (1 = the original outline map; 0.3 keeps more coastline detail so the
# boundaries sit closer to the street basemap). Use it with boundaries downloaded at full detail (FULL=1 get_boundaries.sh).
DETAIL = float(os.environ.get("DETAIL", "1"))
PREC = 0.001 if DETAIL >= 1 else 0.0002

def d3wind(g):
    g = shapely.set_precision(g, PREC)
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
    g["geometry"] = g.geometry.simplify(tol * DETAIL, preserve_topology=True).apply(d3wind)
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
        return round(o, 3 if DETAIL >= 1 else 4)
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

NE_STATES = ["Borno", "Yobe", "Adamawa", "Gombe", "Bauchi", "Taraba"]
BAY = {"Borno", "Adamawa", "Yobe"}
FLOODED = {"Maiduguri", "Jere"}
nga1 = load("NGA", "ADM1", 0.01)
_ne = gpd.read_file("boundaries/NGA-ADM1.geojson")
_ne = _ne[_ne.shapeName.isin(NE_STATES)].union_all()
nga2 = load("NGA", "ADM2", 0.003)
nga2 = nga2[nga2.geometry.representative_point().within(_ne)]
nga = {
    "adm1": feats(nga1, "NGA", "ADM1", lambda n: {"bay": n in BAY}),
    "adm2": feats(nga2, "NGA", "ADM2", lambda n: {"flood": n in FLOODED}),
    "fit": [f for f in feats(nga1, "NGA", "ADM1") if f["properties"]["n"] in NE_STATES],
    "points": [
        {"n": "Alau Dam (failed on the night of 9 to 10 September 2024)", "lon": 13.285, "lat": 11.724, "k": "conflict"},
        {"n": "Dikwa: therapeutic food airlifted on 27 September after the road flooded", "lon": 13.917, "lat": 12.036, "k": "entry"},
    ],
}

AA_MUNI = {"GTM": {"Jocotán", "Camotán", "San Luis Jilotepeque", "San Pedro Pinula"},
           "HND": {"Texiguat", "Vado Ancho", "Curaren", "Alubaren", "Reitoca"}}
gtm1, hnd1 = load("GTM", "ADM1", 0.006), load("HND", "ADM1", 0.006)
gtm2, hnd2 = load("GTM", "ADM2", 0.005), load("HND", "ADM2", 0.005)
cdc = {
    "adm1": feats(gtm1, "GTM", "ADM1") + feats(hnd1, "HND", "ADM1"),
    "adm2": feats(gtm2, "GTM", "ADM2", lambda n: {"aa": n in AA_MUNI["GTM"]}) + feats(hnd2, "HND", "ADM2", lambda n: {"aa": n in AA_MUNI["HND"]}),
    "points": [],
}

def ctx_of(codes):
    out = []
    for c, name in codes:
        g = gpd.read_file(f"boundaries/{c}-ADM0.geojson")[["geometry"]]
        g["geometry"] = g.geometry.simplify(0.01, preserve_topology=True).apply(d3wind)
        for geom in g.geometry.dropna():
            out.append({"type": "Feature", "properties": {"n": name},
                        "geometry": json.loads(gpd.GeoSeries([geom]).to_json())["features"][0]["geometry"]})
    return out

yem1, yem2 = load("YEM", "ADM1", 0.006), load("YEM", "ADM2", 0.005)
yem = {"adm1": feats(yem1, "YEM", "ADM1"), "adm2": feats(yem2, "YEM", "ADM2"),
       "points": [
           {"n": "Al Hudaydah port (closed 6 to 23 Nov, then aid only)", "k": "conflict", "lon": 42.94, "lat": 14.80},
           {"n": "Saleef port (closed 6 to 23 Nov)", "k": "conflict", "lon": 42.68, "lat": 15.31},
           {"n": "Sanaa airport (UN flights from 25 Nov)", "k": "conflict", "lon": 44.22, "lat": 15.48},
           {"n": "Aden port (reopened 12 Nov)", "k": "entry", "lon": 44.98, "lat": 12.80},
       ]}
SSD_HIT = {"Jonglei", "Unity", "Northern Bahr el Ghazal", "Warrap"}
ssd1, ssd2 = load("SSD", "ADM1", 0.006), load("SSD", "ADM2", 0.004)
ssd = {"adm1": feats(ssd1, "SSD", "ADM1", lambda n: {"hit": n in SSD_HIT}), "adm2": feats(ssd2, "SSD", "ADM2"),
       "points": [{"n": "Renk (cholera declared 28 Oct)", "k": "entry", "lon": 32.78, "lat": 11.75}]}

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
# neighbouring countries drawn as plain land, so they do not read as sea
_ctx = []
for c, name in (("NER", "Niger"), ("TCD", "Chad"), ("CMR", "Cameroon"), ("BEN", "Benin")):
    g = gpd.read_file(f"boundaries/{c}-ADM0.geojson")[["geometry"]]
    g["geometry"] = g.geometry.simplify(0.01, preserve_topology=True).apply(d3wind)
    for geom in g.geometry.dropna():
        _ctx.append({"type": "Feature", "properties": {"n": name},
                     "geometry": json.loads(gpd.GeoSeries([geom]).to_json())["features"][0]["geometry"]})
nga["ctx"] = _ctx
nga["borders"] = inner_borders(nga1)
nga["bay_line"] = outline(nga1[nga1.shapeName.isin(BAY)], 0.01, 0.03)
nga["roads"] = [f for f in roads if f["properties"]["country"] == "NGA"]
_ctx = []
for c, name in (("SLV", "El Salvador"), ("NIC", "Nicaragua"), ("MEX", "Mexico"), ("BLZ", "Belize")):
    g = gpd.read_file(f"boundaries/{c}-ADM0.geojson")[["geometry"]]
    g["geometry"] = g.geometry.simplify(0.01, preserve_topology=True).apply(d3wind)
    for geom in g.geometry.dropna():
        _ctx.append({"type": "Feature", "properties": {"n": name},
                     "geometry": json.loads(gpd.GeoSeries([geom]).to_json())["features"][0]["geometry"]})
cdc["ctx"] = _ctx
cdc["borders"] = inner_borders(pd.concat([gtm1, hnd1], ignore_index=True))
cdc["roads"] = [f for f in roads if f["properties"]["country"] == "CDC"]
yem["ctx"] = ctx_of((("SAU", "Saudi Arabia"), ("OMN", "Oman"), ("ERI", "Eritrea"), ("DJI", "Djibouti"), ("SOM", "Somalia")))
yem["borders"] = inner_borders(yem1)
yem["roads"] = [f for f in roads if f["properties"]["country"] == "YEM"]
ssd["ctx"] = ctx_of((("SDN", "Sudan"), ("ETH", "Ethiopia"), ("KEN", "Kenya"), ("UGA", "Uganda"), ("COD", "DR Congo"), ("CAF", "Central African Republic")))
ssd["borders"] = inner_borders(ssd1)
ssd["roads"] = [f for f in roads if f["properties"]["country"] == "SSD"]
# IMF PortWatch ports (port IDs, port-page IDs, names, coordinates), retrieved 4 Dec 2026 from the PortWatch ports
# database API; see data/portwatch_ports.csv. Every port gets its own marker; the page nudges markers apart.
pw = pd.read_csv("data/portwatch_ports.csv")
for case, isos in ((hti, ["HTI"]), (phl, ["PHL"]), (cdc, ["GTM", "HND"]), (yem, ["YEM"])):
    case["ports"] = [{"id": r.pageid, "n": r.portname, "lon": round(r.lon, 4), "lat": round(r.lat, 4)}
                     for r in pw[pw.iso3.isin(isos)].itertuples()]
data = {"HTI": rnd(hti), "PHL": rnd(phl), "NGA": rnd(nga), "CDC": rnd(cdc), "YEM": rnd(yem), "SSD": rnd(ssd), "rows": df[cols].fillna("").to_dict("records")}
mentions = pd.read_csv("data/mentions.csv").fillna("")
data["mentions"] = mentions[["mention_id", "decision_id", "preferred", "match", "publisher", "reporter_type",
                             "source_title", "source_url", "source_date", "passage", "reports"]].to_dict("records")
data["shocks"] = pd.read_csv("data/shocks.csv").fillna("").to_dict("records")
s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
open("data/mapdata.json", "w").write(s)  # build_info.py adds the information layer and splits it into site/data/
print(len(s) // 1024, "KB")
print({k: len(v) for k, v in counts.items()})
