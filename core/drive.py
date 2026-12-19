"""Interactive vehicle dynamics, advanced only by the presentation session."""

from math import sqrt
from uuid import uuid4
from . import virtual


def ready(config):
    cfg = virtual.settings(config)
    return dict(
        token=uuid4().hex,
        config=cfg,
        records=[],
        result=None,
        history=[],
        cars=[
            dict(
                id=f"V{i+1:03}",
                driver="Manual",
                vehicle=cfg["vehicle"],
                **virtual.advisory(cfg, cfg["speed"], cfg["reaction"]),
            )
            for i in range(cfg["count"])
        ],
        live=dict(
            x=virtual.START, v=cfg["speed"] / 3.6, t=0, index=0, a=0, stage="Ready"
        ),
    )


def advance(run, dt, pedal=0, command=None):
    """Integrate constant pedal input, splitting on speed limits, gates and exits.

    dt is elapsed simulation time in seconds. No wall-clock timestamps enter the readings.
    """
    if (
        not 0 <= dt <= 1
        or pedal not in (-1, 0, 1)
        or command not in (None, "start", "pause", "reset")
    ):
        raise ValueError("Invalid driving input.")
    cfg, d = run["config"], run["live"]
    if command == "reset" or (command == "start" and d["stage"] == "Complete"):
        run = ready(cfg)
        d = run["live"]
    if command == "start":
        d["stage"] = "Running"
    if command == "pause" and d["stage"] == "Running":
        d["stage"] = "Paused"
    if d["stage"] != "Running":
        d["a"] = 0
        return run
    gates = [0, cfg["warning"], cfg["warning"] + 120, cfg["warning"] + 150]
    cap = 200 / 3.6
    while dt > 1e-9:
        car = run["cars"][d["index"]]
        j = len(run["records"]) - 3 * d["index"]
        x, v = d["x"], d["v"]
        a = (
            cfg["accel"]
            if pedal == 1
            else -(cfg["decel"] + 0.0981 * cfg["grade"]) if pedal == -1 else 0.0
        )
        if (a > 0 and v >= cap) or (a < 0 and v <= 0):
            a = 0.0
        step = dt
        if a:
            step = min(step, ((cap if a > 0 else 0) - v) / a)
        gap = gates[j] - x
        passed = v * step + 0.5 * a * step**2 >= gap
        if passed:
            final = sqrt(max(0.0, v * v + 2 * a * gap))
            step = 2 * gap / (v + final)
            d.update(x=gates[j], v=final)
        else:
            final = v + a * step
            if final < 1e-9:
                final = 0.0
            if final > cap - 1e-9:
                final = cap
            d.update(x=x + v * step + 0.5 * a * step**2, v=final)
        dt -= step
        d.update(t=d["t"] + step, a=a)
        if passed and j < 3:
            if j == 0:
                car.update(virtual.advisory(cfg, final * 3.6, cfg["reaction"]))
            run["records"].append(virtual.reading(car["id"], j, d["t"], final * 3.6))
            run["result"] = virtual.analyse(run["records"], cfg["target"])
            run["history"].append(run["result"]["audit"][-1]["findings"])
        elif passed:
            if d["index"] + 1 == cfg["count"]:
                d.update(stage="Complete", a=0)
                break
            d.update(x=virtual.START, v=cfg["speed"] / 3.6, index=d["index"] + 1)
    return run


PEDAL_TIMEOUT = 0.85


def advance_inputs(run, start, now, inputs, events):
    """Split a host update at each press, release and expiry, including short taps.

    All times are from the same server monotonic clock. An active local pedal
    takes priority over the phone. "inputs" holds the last event per device.
    """
    cursor = start

    def active(at):
        for device in ("local", "phone"):
            if device in inputs:
                stamp, pedal = inputs[device]
                if pedal and at < stamp + PEDAL_TIMEOUT:
                    return pedal
        return 0

    def integrate(end):
        nonlocal cursor
        while cursor < end:
            until = min(end, cursor + 1.0)
            for stamp, pedal in inputs.values():
                if pedal and cursor < stamp + PEDAL_TIMEOUT < until:
                    until = stamp + PEDAL_TIMEOUT
            advance(run, until - cursor, active(cursor))
            cursor = until

    for stamp, device, pedal in sorted(events, key=lambda e: e[0]):
        integrate(min(now, stamp))
        inputs[device] = (stamp, pedal)
    integrate(now)
    return active(now)
