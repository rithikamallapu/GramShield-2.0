"""Virtual sensors use the same schema and analysis as a serial burst or CSV."""

import io
import json
from math import isclose
import pandas as pd
import pytest
from core import sensors, virtual
from core.physics import entry_speed, required_distance
from virtual_view import process


def begin(**options):
    return process({}, dict(action="start", config={**virtual.DEFAULTS, **options}))


def crossing(state):
    return dict(action="cross", token=state["token"], index=len(state["records"]))


def next_gate(state):
    return process(state, crossing(state))


def run(**options):
    s = begin(**options)
    for _ in range(3 * len(s["cars"])):
        s = next_gate(s)
    return s


@pytest.mark.parametrize(
    "driver,expected,values",
    [
        ("Responsible driving", "Sustained speed compliance", [80, 30, 30]),
        ("Failure to slow down", "Failure to slow down", [80, 80, 80]),
        ("Speed rebound", "Speed rebound inside the village", [80, 30, 50]),
    ],
)
def test_demo_scenarios(driver, expected, values):
    s = run(driver=driver)
    assert expected in s["history"][-1]
    assert [m["speed"] for m in s["records"]] == values
    assert s["result"]["complete"] == 1
    assert s["result"]["compliant"] == int(values[1] <= 30)
    assert s["result"]["rebounds"] == int(values[-1] > values[1])


def test_incremental_ingestion_and_reset():
    s = begin()
    assert not s["records"] and s["result"] is None
    first = crossing(s)
    s = process(s, first)
    assert process(s, first) is s
    assert s["result"]["entries"] == 0
    row = s["result"]["audit"][0]
    assert row["entry"] is row["rebound"] is row["sustained"] is None
    assert len(s["records"]) == 1
    with pytest.raises(ValueError):
        process(s, {**first, "index": 2})
    second = crossing(s)
    s = next_gate(s)
    assert s["result"]["compliant"] == 1 and s["result"]["complete"] == 0
    assert s["result"]["audit"][0]["rebound"] is None
    s = next_gate(s)
    assert s["result"]["rebounds"] == 1
    with pytest.raises(ValueError):
        next_gate(s)
    assert process(process(s, dict(action="reset")), second) == {}
    fresh = begin()
    assert process(fresh, second) == fresh


def test_engine_replay_parity_and_provenance():
    s = run(count=3, driver=virtual.MIXED)
    raw = s["records"]
    assert len(raw) == 9
    assert all(
        list(m) == sensors.FIELDS
        and m["source"] == "synthetic"
        and m["scale"] == "full"
        and m["quality"] == "assumed"
        for m in raw
    )
    frame = sensors.validate(json.loads(json.dumps(raw)))
    assert frame.timestamp.is_monotonic_increasing and frame.timestamp.is_unique
    csv = sensors.from_csv(io.StringIO(pd.DataFrame(raw).to_csv(index=False)))
    pd.testing.assert_frame_equal(frame, csv)
    assert list(sensors.behaviour(csv, 30 / 3.6).findings) == [
        a["findings"] for a in s["result"]["audit"]
    ]
    with pytest.raises(ValueError):
        virtual.analyse([dict(raw[0], source="road")], 30)


def test_batch_seed():
    cfg = dict(virtual.DEFAULTS, count=9, driver=virtual.MIXED)
    p = virtual.plan(cfg)
    assert p == virtual.plan(cfg)
    assert p != virtual.plan(dict(cfg, seed=43))
    assert set(c["driver"] for c in p[:3]) == set(virtual.DRIVERS)


def test_weather_and_driver_are_inputs_not_findings():
    dry = begin()["cars"][0]
    wet = begin(weather="Wet")["cars"][0]
    assert wet["needed"] > dry["needed"]
    assert wet["speeds"][1] == pytest.approx(entry_speed(80, 30, 200, 2.5, 1.2, True))
    assert dry["needed"] == pytest.approx(required_distance(80, 30, 2.5, 2))
    assert not begin(weather="Fog")["cars"][0]["recognised"]
    assert begin(reaction=6)["cars"][0]["speeds"][1] > 30
    slow = run(speed=20, driver="Failure to slow down")
    assert slow["result"]["compliant"] == 1
    assert "Failure" not in slow["history"][-1]


@pytest.mark.parametrize(
    "speed,target,reaction", [(80, 30, 2.5), (140, 5, 6), (15, 50, 0), (35, 10, 0.2)]
)
def test_animation_matches_readings(speed, target, reaction):
    c = begin(speed=speed, target=target, reaction=reaction)["cars"][0]
    for x, t, s in zip(virtual.STATIONS, c["times"], c["speeds"]):
        part = next(p for p in c["segments"] if isclose(p["t"] + p["duration"], t))
        dt = part["duration"]
        assert part["x"] + part["v"] * dt + 0.5 * part["a"] * dt * dt == pytest.approx(
            x
        )
        assert 3.6 * (part["v"] + part["a"] * dt) == pytest.approx(s)


@pytest.mark.parametrize(
    "bad",
    [
        dict(speed=float("nan")),
        dict(reaction=-1),
        dict(target=0),
        dict(count=31),
        dict(count=1.5),
        dict(seed=True),
        dict(weather="unknown"),
        dict(driver="unknown"),
    ],
)
def test_invalid(bad):
    with pytest.raises(ValueError):
        begin(**bad)
