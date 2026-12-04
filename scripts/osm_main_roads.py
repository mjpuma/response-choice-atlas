"""Reduce the HOT OpenStreetMap road exports for Nigeria, Guatemala and Honduras to main roads.

Run where the downloads are (it reads the zips without unpacking them):
    python3 scripts/osm_main_roads.py ~/Downloads
Needs geopandas and pyogrio. Inputs, from HDX (OpenStreetMap contributors, ODbL):
    hotosm_nga_roads_osm_shp.zip, hotosm_gtm_roads_osm_shp.zip, hotosm_hnd_roads_osm_shp.zip
Output: osm_main_roads_nga_gtm_hnd.geojson (about 1 MB) in the same folder. Copy it into
boundaries/ and run scripts/build_roads.py, which clips it to each case's area.

Nigeria: motorway and trunk (federal roads) as national, primary (state roads) as departmental.
Guatemala and Honduras: motorway, trunk and primary as national, secondary as departmental.
"""
import json, sys, pyogrio, shapely
from shapely.geometry import mapping
from shapely.ops import linemerge
DL = sys.argv[1]
SPEC = {  # country: (bbox, national classes, departmental classes)
 "nga": ((8.4, 6.3, 14.8, 14.0), ["motorway","motorway_link","trunk","trunk_link"], ["primary","primary_link"]),
 "gtm": ((-92.4, 13.6, -88.1, 18.0), ["motorway","motorway_link","trunk","trunk_link","primary","primary_link"], ["secondary","secondary_link"]),
 "hnd": ((-89.4, 12.9, -83.1, 16.6), ["motorway","motorway_link","trunk","trunk_link","primary","primary_link"], ["secondary","secondary_link"]),
}
out = []
for c, (bbox, nat, dep) in SPEC.items():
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
json.dump({"type": "FeatureCollection", "features": out}, open(f"{DL}/osm_main_roads_nga_gtm_hnd.geojson", "w"), separators=(",", ":"))
print("done")
