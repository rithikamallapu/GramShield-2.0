"""Timing regressions for mobile control over irregular host updates."""

import pytest

import controller
from core import drive, virtual


def running():
    return drive.advance(drive.ready(virtual.DEFAULTS), 0, command="start")


def test_phone_tap_between_laptop_refreshes(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(controller, "monotonic", lambda: now[0])
    channel = controller.Relay()
    key = channel.create()
    now[0] = 1000.02
    channel.phone(key, "phone", dict(pedal=1))
    now[0] = 1000.09
    channel.phone(key, "phone", dict(pedal=0))
    now[0] = 1000.15
    events = []
    channel.host(key, events=events)
    run = running()
    assert drive.advance_inputs(run, 1000.0, now[0], {}, events) == 0
    assert run["live"]["v"] == pytest.approx(80 / 3.6 + 0.07)
    empty = []
    channel.host(key, events=empty)
    assert not empty


def test_no_stuck_pedal_after_delayed_update():
    run = running()
    inputs = {}
    assert drive.advance_inputs(run, 0, 0.2, inputs, [(0.1, "local", 1)]) == 1
    assert drive.advance_inputs(run, 0.2, 1.7, inputs, []) == 0
    assert run["live"]["v"] == pytest.approx(80 / 3.6 + drive.PEDAL_TIMEOUT)


def test_timing_does_not_change_crossing_measurements():
    a, b = running(), running()
    held = {}
    events = [
        (0.1, "phone", 1),
        (0.4, "local", -1),
        (0.5, "local", 0),
        (0.6, "phone", 0),
    ]
    drive.advance_inputs(a, 0, 2.5, {}, events)
    for i in range(25):
        drive.advance_inputs(
            b,
            i / 10,
            (i + 1) / 10,
            held,
            [e for e in events if i / 10 < e[0] <= (i + 1) / 10],
        )
    assert a["records"] and a["records"] == b["records"]
    assert a["live"]["v"] == pytest.approx(b["live"]["v"])
