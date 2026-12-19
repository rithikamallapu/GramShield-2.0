"""Checks for the presentation boundary between mapped and synthetic inputs."""

import json
from pathlib import Path
import pytest
import geographic
import website


def test_workspace_coverage():
    assert len(website.MODULES) == 4
    views = [page for _, _, pages, _ in website.MODULES for page in pages]
    assert sorted(views) == sorted(website.PAGES + website.EXTRAS)


def test_osm_signs_on_corridor():
    osm = json.loads(Path("data/route16.json").read_text())
    assert {row[1] for row in osm["places"]} >= {"Schaan", "Nendeln", "Schaanwald"}
    vertices = {
        tuple(point)
        for _, _, _, ref, line in osm["roads"]
        if ref == "16"
        for point in line
    }
    assert {row[0] for row in osm["signs"]} == {1165835622, 355295216, 413773768}
    assert all((y, x) in vertices for _, y, x in osm["signs"])


def test_station_layer_requires_sources(tmp_path, monkeypatch):
    monkeypatch.setattr(geographic, "ROOT", tmp_path)
    (tmp_path / "config").mkdir()
    path = tmp_path / "config/station_locations.json"
    path.write_text("[]")
    assert geographic.stations() == []
    place = json.loads(Path("data/route16.json").read_text())["places"][0]
    record = dict(
        station=1,
        lat=place[2],
        lon=place[3],
        quality="mapped",
        source=f"OSM node {place[0]}",
    )
    path.write_text(json.dumps([record]))
    assert geographic.stations() == [record]
    for change in (
        dict(source=""),
        dict(lat=91),
        dict(quality="assumed"),
        dict(station=True),
    ):
        path.write_text(json.dumps([record | change]))
        with pytest.raises(ValueError):
            geographic.stations()
