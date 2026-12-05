"""Railways for each case map, from OpenStreetMap via the Overpass API.

Writes site/data/rail/<CODE>.json (one small GeoJSON per case, loaded with the case). Lines are grouped by status as
OpenStreetMap records it: in service (railway=rail or narrow_gauge), out of use but with track in place
(railway=disused or disused:railway=rail) and under construction (railway=construction). Abandoned lines (track
removed), urban transit (subway, tram, light rail, monorail) and yard or siding tracks are left out. OSM status tags
lag reality in places, so the map says "as recorded in OpenStreetMap", and the date of the query is kept in the file.

The Chatham House report (Bailey and Wellesley 2017) names rail chokepoints only for the US and the Black Sea, so these
lines are our own addition from OSM, not the report's.

Run where the Overpass API can be reached:  python scripts/build_rail.py
"""
import datetime
import json
import os
import time
import urllib.parse
import urllib.request

import shapely
from shapely.geometry import LineString, box, mapping, shape

OVERPASS = os.environ.get("OVERPASS", "https://overpass-api.de/api/interpreter")
CASES = ("HTI", "PHL", "NGA", "CDC", "YEM", "SSD")
SKIP_SERVICE = {"yard", "siding", "spur", "crossover"}


def case_bbox(code, pad=0.4):
    g = json.load(open(f"site/data/{code}.json"))
    feats = g.get("fit") or g["adm1"]
    b = shapely.unary_union([shape(f["geometry"]) for f in feats]).bounds
    return (b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad)


def status(t):
    r = t.get("railway", "")
    if t.get("service") in SKIP_SERVICE:
        return None
    if r in ("rail", "narrow_gauge"):
        return "active"
    if r == "disused" or t.get("disused:railway") in ("rail", "narrow_gauge"):
        return "disused"
    if r == "construction" and t.get("construction", "rail") in ("rail", "narrow_gauge"):
        return "construction"
    return None


def fetch(b):
    s, w, n, e = b[1], b[0], b[3], b[2]
    q = f"""[out:json][timeout:300];
(way["railway"~"^(rail|narrow_gauge|disused|construction)$"]({s},{w},{n},{e});
 way["disused:railway"]({s},{w},{n},{e}););
out tags geom;"""
    req = urllib.request.Request(OVERPASS, data=urllib.parse.urlencode({"data": q}).encode(),
                                 headers={"User-Agent": "response-choice-atlas build_rail.py"})
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(req, timeout=360))["elements"]
        except Exception as ex:  # Overpass is busy at times; wait and retry
            if attempt == 3:
                raise
            print("retrying after", ex)
            time.sleep(30 * (attempt + 1))


def main():
    os.makedirs("site/data/rail", exist_ok=True)
    today = datetime.date.today().isoformat()
    for code in CASES:
        b = case_bbox(code)
        clip = box(*b)
        groups = {}
        for el in fetch(b):
            st = status(el.get("tags", {}))
            if not st or len(el.get("geometry", [])) < 2:
                continue
            ln = LineString([(p["lon"], p["lat"]) for p in el["geometry"]]).intersection(clip)
            if ln.is_empty:
                continue
            groups.setdefault(st, []).append(ln)
        feats = []
        for st in ("active", "disused", "construction"):
            if st not in groups:
                continue
            g = shapely.line_merge(shapely.unary_union(groups[st])).simplify(0.0004)
            g = shapely.set_precision(g, 0.0001)
            if not g.is_empty:
                feats.append({"type": "Feature", "properties": {"s": st}, "geometry": mapping(g)})
        out = {"type": "FeatureCollection", "source": f"OpenStreetMap contributors (ODbL), Overpass API, {today}",
               "features": feats}
        s = json.dumps(out, separators=(",", ":"))
        open(f"site/data/rail/{code}.json", "w").write(s)
        km = {f["properties"]["s"]: round(shape(f["geometry"]).length * 111) for f in feats}
        print(code, f"{len(s) // 1024} KB", "approx. km of line by status:", km)
        time.sleep(5)


if __name__ == "__main__":
    main()
