"""Small world outline for the front-page globe (Natural Earth 1:110m countries, public domain).

Writes site/world.json: one feature per country with its ISO3 code, coordinates
rounded to 0.1 degree, and rings wound the way d3's spherical paths expect
(exterior rings clockwise), so no country fills the whole sphere.
"""
import json, os, urllib.request

URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
SRC = "boundaries/ne_110m_admin_0_countries.geojson"
OUT = "site/world.json"


def area(r):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:]))


def ring(r, exterior):
    out = []
    for x, y in r:
        p = [round(x, 1), round(y, 1)]
        if not out or p != out[-1]:
            out.append(p)
    if len(out) < 4:
        return None
    if out[0] != out[-1]:
        out.append(out[0])
    a = area(out)
    if a == 0:
        return None
    if (a > 0) == exterior:  # d3: exterior clockwise (negative planar area), holes counter-clockwise
        out.reverse()
    return out


def poly(rings):
    ext = ring(rings[0], True)
    if not ext:
        return None
    return [ext] + [h for h in (ring(r, False) for r in rings[1:]) if h]


def main():
    if not os.path.exists(SRC):
        urllib.request.urlretrieve(URL, SRC)
    src = json.load(open(SRC))
    feats = []
    for f in src["features"]:
        p, g = f["properties"], f["geometry"]
        code = p["ADM0_A3"] if p["ISO_A3"] in ("-99", None) else p["ISO_A3"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        polys = [q for q in (poly(r) for r in polys) if q]
        if polys:
            feats.append({"type": "Feature", "id": code, "properties": {"name": p["NAME"]},
                          "geometry": {"type": "MultiPolygon", "coordinates": polys}})
    json.dump({"type": "FeatureCollection", "features": feats}, open(OUT, "w"), separators=(",", ":"))
    print(len(feats), "countries;", os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
