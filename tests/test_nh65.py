"""Integrity checks for the new reference layer. No field claims."""

import json
from pathlib import Path

from scripts.extract_nh65 import distance, station


def test_nh65_alignment():
    data = json.loads(Path("data/nh65.json").read_text())
    ways = {way: line for way, _, _, ref, line in data["roads"] if ref == "NH65"}
    path = []
    for key in data["ways"]:
        line = ways[key]
        if path:
            assert path[-1] == line[0]
        path.extend(line)
    assert path[-1][1] > path[0][1]
    assert (
        round(sum(distance(a, b) for a, b in zip(path, path[1:])))
        == data["length"]
        == 27631
    )
    assert {"Malkapur", "Tupranpet", "Choutuppal"} <= {p[1] for p in data["places"]}
    for _, name, y, x, _, _, offset, ch in data["places"]:
        assert name and 17.18 <= y <= 17.36 and 78.72 <= x <= 79.02
        assert station((y, x), path) == [offset, ch]
        assert 0 <= ch <= data["length"]


def test_local_satellite_asset():
    assert Path("static/map/nh65.jpg").read_bytes().startswith(b"\xff\xd8")
