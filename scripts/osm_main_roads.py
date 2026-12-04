"""Reduce the HOT OpenStreetMap road exports to main roads, one output file per run.

Run where the downloads are (it reads the zips without unpacking them):
    python3 scripts/osm_main_roads.py ~/Downloads nga gtm hnd
    python3 scripts/osm_main_roads.py ~/Downloads yem ssd
Needs geopandas and pyogrio. Inputs, from HDX (OpenStreetMap contributors, ODbL):
    hotosm_<iso3>_roads_osm_shp.zip for each country named
Output: osm_main_roads_<codes>.geojson in the same folder (about 1 MB at most). Copy it into
boundaries/ and run scripts/build_roads.py, which reads every boundaries/osm_main_roads_*.geojson
and clips it to each case's area.

Nigeria and Yemen: motorway and trunk as national, primary as departmental.
Guatemala, Honduras and South Sudan: motorway, trunk and primary as national, secondary as
departmental (South Sudan has very few trunk segments in OpenStreetMap).
"""
import json, sys, pyogrio, shapely
from shapely.geometry import mapping
from shapely.ops import linemerge
DL = sys.argv[1]
CODES = sys.argv[2:] or ["nga", "gtm", "hnd"]
SPEC = {  # country: (bbox, national classes, departmental classes)
 "nga": ((8.4, 6.3, 14.8, 14.0), ["motorway","motorway_link","trunk","trunk_link"], ["primary","primary_link"]),
 "gtm": ((-92.4, 13.6, -88.1, 18.0), ["motorway","motorway_link","trunk","trunk_link","primary","primary_link"], ["secondary","secondary_link"]),
 "hnd": ((-89.4, 12.9, -83.1, 16.6), ["motorway","motorway_link","trunk","trunk_link","primary","primary_link"], ["secondary","secondary_link"]),
 "yem": ((41.5, 12.0, 54.8, 19.1), ["motorway","motorway_link","trunk","trunk_link"], ["primary","primary_link"]),
 "ssd": ((23.4, 3.4, 36.0, 12.3), ["motorway","motorway_link","trunk","trunk_link","primary","primary_link"], ["secondary","secondary_link"]),
}
out = []
for c in CODES:
    bbox, nat, dep = SPEC[c]
    allc = nat + dep
    g = pyogrio.read_dataframe(f"zip://{DL}/hotosm_{c}_roads_osm_shp.zip!roads_lines.shp", columns=["highway"], bbox=bbox,
                               where="highway IN (" + ",".join(f"'{h}'" for h in allc) + ")")
    print(c, len(g), g.highway.value_counts().to_dict(), flush=True)
    for cls, classes, tol in (("national", nat, 0.0015), ("departmental", dep, 0.0025)):
        sub = g[g.highway.isin(classes)]
        if not len(sub): continue
        merged = linemerge(shapely.set_precision(sub.geometry.union_all(), 0.0005)).simplify(tol)
        n = 0
        for part in getattr(merged, "geoms", [merged]):
            if part.length < 0.004: continue
            out.append({"type": "Feature", "properties": {"osm_country": c.upper(), "class": cls},
                        "geometry": json.loads(json.dumps(mapping(shapely.set_precision(part, 0.0001))))})
            n += 1
        print(c, cls, n, flush=True)
json.dump({"type": "FeatureCollection", "features": out}, open(f"{DL}/osm_main_roads_{'_'.join(CODES)}.geojson", "w"), separators=(",", ":"))
print("done")
