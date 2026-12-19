"""Prepare the NH 65 reference layer with pyosmium. No safety classifications inferred."""

import json
import math
import sys


def distance(a, b):
    dy, dx = b[0] - a[0], b[1] - a[1]
    return 111195 * math.hypot(dy, dx * math.cos(math.radians((a[0] + b[0]) / 2)))


def station(point, route):
    best = (float("inf"), 0)
    offset = 0
    for a, b in zip(route, route[1:]):
        scale = math.cos(math.radians(point[0]))
        v = (b[0] - a[0], (b[1] - a[1]) * scale)
        w = (point[0] - a[0], (point[1] - a[1]) * scale)
        length = distance(a, b)
        if not length:
            continue
        t = max(0, min(1, (v[0] * w[0] + v[1] * w[1]) / (v[0] ** 2 + v[1] ** 2)))
        best = min(
            best,
            (
                111195 * math.hypot(w[0] - t * v[0], w[1] - t * v[1]),
                offset + t * length,
            ),
        )
        offset += length
    return list(map(round, best))


def inside(lat, lon):
    return 17.18 <= lat <= 17.36 and 78.72 <= lon <= 79.02


def extract(source):
    import osmium

    roads = []
    places = []
    land = []
    segments = {}
    for e in osmium.FileProcessor(source).with_locations():
        t = e.tags
        name = t.get("name:en") or t.get("name", "")
        if e.is_node() and name and t.get("place") in ("town", "village", "hamlet"):
            y, x = e.location.lat, e.location.lon
            if inside(y, x):
                places.append([e.id, name, y, x, t["place"], t.get("name:te", "")])
        if not e.is_way():
            continue
        h = t.get("highway")
        kind = None
        if t.get("natural") == "water" or t.get("landuse") == "reservoir":
            kind = "lake"
        elif t.get("waterway") in ("stream", "river", "canal"):
            kind = "water"
        elif t.get("landuse") == "forest" or t.get("natural") in ("wood", "scrub"):
            kind = "woods"
        elif t.get("landuse") in ("residential", "industrial"):
            kind = "built"
        if not (kind or h) or not all(n.location.valid() for n in e.nodes):
            continue
        points = [[n.lat, n.lon] for n in e.nodes]
        if len(points) < 2 or not any(inside(*pt) for pt in points):
            continue
        if kind:
            if kind == "water" or points[0] == points[-1]:
                land.append([e.id, kind, points])
        elif h not in ("proposed", "construction"):
            ref = t.get("ref", "")
            roads.append([e.id, h, name, ref, points])
            if ref == "NH65" and points[-1][1] > points[0][1]:
                segments[e.nodes[0].ref] = (e.nodes[-1].ref, e.id, points)
    start, end = 2284186179, 5384775291
    node = start
    route = []
    ways = []
    while node != end:
        node, way, points = segments.pop(node)
        ways.append(way)
        route.extend(points[1:] if route else points)
    for place in places:
        place.extend(station(place[2:4], route))
    return dict(
        roads=roads,
        places=sorted(places, key=lambda p: p[6]),
        land=land,
        ways=ways,
        start=start,
        end=end,
        length=round(sum(distance(a, b) for a, b in zip(route, route[1:]))),
    )


if __name__ == "__main__":
    with open(sys.argv[2], "w", encoding="utf8") as out:
        json.dump(extract(sys.argv[1]), out, ensure_ascii=False, separators=(",", ":"))
