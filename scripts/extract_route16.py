"""Rebuild the bundled OSM subset from the Geofabrik extract. Requires osmium 4.4.0."""

import json
import sys
import osmium

p = sys.argv[1]
f = osmium.FileProcessor(p).with_locations()
roads = []
places = []
land = []
signs = []


def inside(x, y):
    return 9.486 < x < 9.59 and 47.152 < y < 47.235


for e in f:
    t = e.tags
    if e.is_node():
        x, y = e.location.lon, e.location.lat
        if inside(x, y):
            if t.get("place") in ("town", "village", "city"):
                places.append([e.id, t["name"], y, x, t["place"]])
            if t.get("traffic_sign") == "city_limit":
                signs.append([e.id, y, x])
    if not e.is_way():
        continue
    h = t.get("highway")
    kind = (
        "water"
        if t.get("waterway") in ("stream", "canal", "river")
        else (
            "rail"
            if t.get("railway") == "rail"
            else (
                "woods"
                if t.get("natural") == "wood" or t.get("landuse") == "forest"
                else "built" if t.get("landuse") == "residential" else None
            )
        )
    )
    if (
        h
        not in (
            "primary",
            "secondary",
            "tertiary",
            "residential",
            "unclassified",
            "motorway",
            "trunk",
            "motorway_link",
            "primary_link",
        )
        and not kind
    ):
        continue
    if not all(n.location.valid() for n in e.nodes):
        continue
    coords = [[n.lat, n.lon] for n in e.nodes]
    if not any(inside(x, y) for y, x in coords):
        continue
    if kind:
        if kind in ["woods", "built"] and coords[0] != coords[-1]:
            continue
        land.append([e.id, kind, coords])
        continue
    roads.append([e.id, h, t.get("name", ""), t.get("ref", ""), coords])

signs = [item for item in signs if item[0] in (355295216, 413773768, 1165835622)]
with open(sys.argv[2], "w", encoding="utf8") as output:
    json.dump(
        dict(roads=roads, land=land, places=places, signs=signs),
        output,
        separators=(",", ":"),
        ensure_ascii=False,
    )
