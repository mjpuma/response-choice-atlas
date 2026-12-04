"""Main roads for the map, written to data/roads.geojson.

Philippines: OpenStreetMap roads from the HOT export on HDX ("Philippines Roads
(OpenStreetMap Export)", hotosm_phl_roads, ODbL; unzip roads.gpkg into
boundaries/hotosm_phl_roads/). Motorway and trunk are drawn as national, primary
as secondary. Falls back to Natural Earth 10m roads if the file is missing.

Haiti: OpenStreetMap roads with official route codes, from the HDX dataset
"Haiti - Roads and Road Codes" (hti_road_all_unk_osm_2025, OpenStreetMap
contributors, ODbL). Download it from
https://data.humdata.org/dataset/ba335933-0f5f-4785-b6d3-1f9546af923f and unzip
into boundaries/. National routes (RN*) and other primary roads are drawn as
national; departmental routes (RD*) and secondary roads as departmental.
"""
import glob, json
import os
import urllib.request

import geopandas as gpd
import pandas as pd
import shapely
from shapely.geometry import LineString, mapping
from shapely.ops import linemerge

NE_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_roads.geojson"
NE_PATH = "boundaries/ne_10m_roads.geojson"
INCLUDE_SCHEMATIC_HAITI = False
HTI_OSM = "boundaries/hti_road_all_unk_osm_2025/hti_road_all_unk_osm_2025.shp"
PHL_OSM = "boundaries/hotosm_phl_roads/roads.gpkg"

# (lon, lat) waypoints through towns on each route; approximate.
HAITI = {
    "RN1": [(-72.335, 18.555), (-72.300, 18.610), (-72.270, 18.645), (-72.419, 18.734), (-72.512, 18.770),
            (-72.703, 18.950), (-72.694, 19.108), (-72.689, 19.447), (-72.484, 19.483), (-72.468, 19.598),
            (-72.400, 19.705), (-72.198, 19.759)],
    "RN2": [(-72.335, 18.548), (-72.365, 18.523), (-72.399, 18.534), (-72.527, 18.541), (-72.634, 18.511),
            (-72.769, 18.430), (-72.867, 18.431), (-73.090, 18.446), (-73.231, 18.374), (-73.398, 18.280),
            (-73.546, 18.262), (-73.655, 18.299), (-73.750, 18.193)],
    "RN3": [(-72.335, 18.555), (-72.226, 18.578), (-72.180, 18.660), (-72.105, 18.835), (-72.004, 19.143),
            (-72.115, 19.335), (-72.198, 19.437), (-72.243, 19.528), (-72.198, 19.759)],
    "RN7": [(-73.750, 18.193), (-73.867, 18.317), (-73.950, 18.483), (-74.114, 18.650)],
}
# where each route's shield sits (lon, lat), on the line
HAITI_SHIELDS = {"RN1": (-72.700, 19.030), "RN2": (-72.818, 18.430), "RN3": (-72.054, 18.990), "RN7": (-73.910, 18.400)}

def haiti_osm():
    g = gpd.read_file(HTI_OSM, columns=["highway", "code_route", "country"])
    g = g[g["country"] == "hti"]
    code = g["code_route"].fillna("")
    national = code.str.startswith("RN") | (g["highway"].isin(["primary", "primary_link"]) & ~code.str.startswith(("RD", "RC")))
    departmental = ~national & (code.str.startswith("RD") | g["highway"].isin(["secondary", "secondary_link"]))
    out = []
    for cls, mask, tol in (("national", national, 0.0006), ("departmental", departmental, 0.0012)):
        merged = linemerge(shapely.set_precision(g[mask].geometry.union_all(), 0.0002)).simplify(tol)
        for part in getattr(merged, "geoms", [merged]):
            if part.length < 0.002:
                continue
            out.append({"type": "Feature", "properties": {"country": "HTI", "ref": None, "class": cls, "schematic": False},
                        "geometry": mapping(part)})
    # one shield per national route, at the middle of its longest stretch
    rn = g[code.str.match(r"^RN\d+$")]
    for ref, sub in rn.groupby("code_route"):
        m = linemerge(shapely.set_precision(sub.geometry.union_all(), 0.0002))
        longest = max(getattr(m, "geoms", [m]), key=lambda x: x.length)
        if longest.length < 0.05:
            continue
        p = longest.interpolate(0.5, normalized=True)
        out.append({"type": "Feature", "properties": {"country": "HTI", "ref": ref, "class": "shield", "schematic": False,
                    "shield": [p.x, p.y]}, "geometry": None})
    return out

def phl_osm():
    import pyogrio
    g = pyogrio.read_dataframe(PHL_OSM, columns=["highway"],
        where="highway IN ('motorway','trunk','primary','motorway_link','trunk_link')")
    out = []
    groups = (("national", g["highway"].isin(["motorway", "trunk", "motorway_link", "trunk_link"]), 0.0025),
              ("departmental", g["highway"] == "primary", 0.004))
    for cls, mask, tol in groups:
        merged = linemerge(shapely.set_precision(g[mask].geometry.union_all(), 0.001)).simplify(tol)
        for part in getattr(merged, "geoms", [merged]):
            if part.length < (0.003 if cls == "national" else 0.01):
                continue
            out.append({"type": "Feature", "properties": {"country": "PHL", "ref": None, "class": cls, "schematic": False},
                        "geometry": mapping(part)})
    return out

NE_STATES = ["Borno", "Yobe", "Adamawa", "Gombe", "Bauchi", "Taraba"]

OSM_FILES = sorted(glob.glob("boundaries/osm_main_roads_*.geojson"))

def has_osm(code):
    return any(f"_{code.lower()}" in os.path.basename(f) for f in OSM_FILES)

def osm3(area, codes, country):
    """Main roads from the HOT OpenStreetMap exports, reduced by scripts/osm_main_roads.py and clipped to the case area."""
    g = pd.concat([gpd.read_file(f) for f in OSM_FILES])
    g = g[g.osm_country.isin(codes) & g.intersects(area)].copy()
    g["geometry"] = g.geometry.intersection(area)
    out = []
    for cls, sub in g.groupby("class"):
        merged = linemerge(shapely.set_precision(sub.geometry.union_all(), 0.001)).simplify(0.002 if cls == "national" else 0.003)
        for part in getattr(merged, "geoms", [merged]):
            if part.geom_type == "LineString" and part.length >= (0.01 if cls == "national" else 0.03):
                out.append({"type": "Feature", "properties": {"country": country, "ref": None, "class": cls, "schematic": False},
                            "geometry": mapping(part)})
    return out

def nga_ne():
    """Northeast Nigeria: OpenStreetMap main roads (see osm3); Natural Earth 10m roads if that file is missing."""
    a1 = gpd.read_file("boundaries/NGA-ADM1.geojson")
    area = a1[a1.shapeName.isin(NE_STATES)].union_all().buffer(0.05)
    return osm3(area, ["NGA"], "NGA") if has_osm("NGA") else ne_roads(area, "NGA")

def cdc_ne():
    """Guatemala and Honduras (Dry Corridor case): OpenStreetMap main roads, as for Nigeria."""
    area = pd.concat([gpd.read_file(f"boundaries/{c}-ADM1.geojson") for c in ("GTM", "HND")]).union_all().buffer(0.02)
    return osm3(area, ["GTM", "HND"], "CDC") if has_osm("GTM") else ne_roads(area, "CDC")

def yem_ne():
    """Yemen: OpenStreetMap main roads (see osm3); Natural Earth 10m roads if no extract is present."""
    area = gpd.read_file("boundaries/YEM-ADM1.geojson").union_all().buffer(0.02)
    return osm3(area, ["YEM"], "YEM") if has_osm("YEM") else ne_roads(area, "YEM")

def ssd_ne():
    """South Sudan: OpenStreetMap main roads (see osm3); Natural Earth 10m roads if no extract is present."""
    area = gpd.read_file("boundaries/SSD-ADM1.geojson").union_all().buffer(0.02)
    return osm3(area, ["SSD"], "SSD") if has_osm("SSD") else ne_roads(area, "SSD")

def ne_roads(area, country):
    if not os.path.exists(NE_PATH):
        os.makedirs("boundaries", exist_ok=True)
        urllib.request.urlretrieve(NE_URL, NE_PATH)
    r = gpd.read_file(NE_PATH)
    s = r[r.intersects(area)].copy()
    s["geometry"] = s.geometry.intersection(area)
    out = []
    for cls, mask, tol in (("national", (s["type"] == "Major Highway") | (s["scalerank"] <= 4), 0.003),
                           ("departmental", (s["type"] != "Major Highway") & (s["scalerank"] > 4) & (s["scalerank"] <= 7), 0.004)):
        if not mask.any():
            continue
        merged = linemerge(shapely.set_precision(s[mask].geometry.union_all(), 0.002)).simplify(tol)
        for part in getattr(merged, "geoms", [merged]):
            if part.geom_type != "LineString" or part.length < 0.02:
                continue
            out.append({"type": "Feature", "properties": {"country": country, "ref": None, "class": cls, "schematic": False},
                        "geometry": mapping(part)})
    return out

def main():
    feats = []
    feats += nga_ne()
    feats += cdc_ne()
    feats += yem_ne()
    feats += ssd_ne()
    # Schematic Haiti routes are switched off: not accurate enough. Set to True only for a rough sketch.
    for ref, pts in (HAITI.items() if INCLUDE_SCHEMATIC_HAITI else []):
        feats.append({"type": "Feature", "properties": {"country": "HTI", "ref": ref, "schematic": True,
                      "shield": list(HAITI_SHIELDS[ref])}, "geometry": mapping(LineString(pts))})
    if os.path.exists(HTI_OSM):
        feats += haiti_osm()
    if os.path.exists(PHL_OSM):
        feats += phl_osm()
        return write(feats)
    if not os.path.exists(NE_PATH):
        os.makedirs("boundaries", exist_ok=True)
        urllib.request.urlretrieve(NE_URL, NE_PATH)
    r = gpd.read_file(NE_PATH)
    phl = gpd.read_file("boundaries/PHL-ADM1.geojson").union_all()
    s = r[r.intersects(phl)]
    s = s[(s["type"] == "Major Highway") | ((s["type"] == "Road") & (s["scalerank"] == 3))]
    merged = linemerge(shapely.set_precision(s.geometry.union_all(), 0.002)).simplify(0.003)
    for g in getattr(merged, "geoms", [merged]):
        if g.length < 0.004:
            continue
        feats.append({"type": "Feature", "properties": {"country": "PHL", "ref": None, "class": "main", "schematic": False},
                      "geometry": mapping(g)})
    return write(feats)

def write(feats):
    out = {"type": "FeatureCollection", "features": feats}
    def rnd(o):
        if isinstance(o, float):
            return round(o, 3)
        if isinstance(o, (list, tuple)):
            return [rnd(x) for x in o]
        if isinstance(o, dict):
            return {k: rnd(v) for k, v in o.items()}
        return o
    json.dump(rnd(out), open("data/roads.geojson", "w"), separators=(",", ":"))
    print(len(feats), "features,", os.path.getsize("data/roads.geojson") // 1024, "KB")

if __name__ == "__main__":
    main()
