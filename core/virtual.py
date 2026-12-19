"""Deterministic kinematics and sensor ingestion for the virtual vehicle demonstration."""

from datetime import datetime, timedelta, timezone
from math import isfinite, sqrt
import random
import pandas as pd

from . import sensors
from .geo import VEHICLES
from .physics import entry_speed, required_distance
from .visibility import sign_recognised, visibility_bound

DRIVERS = ("Responsible driving", "Failure to slow down", "Speed rebound")
MIXED = "Mixed drivers"
PARTIAL = "Partial speed reduction"
DRIVER_LABELS = dict(
    zip(
        (*DRIVERS, PARTIAL, MIXED),
        (
            "Responsible driver",
            "Failure to slow down",
            "Speed rebound inside the village",
            PARTIAL,
            "Random mixed traffic",
        ),
    )
)
VEHICLE_LABELS = dict(
    car="Car",
    two_wheeler="Motorcycle",
    bus="Bus",
    truck_loaded="Truck",
    tractor="Tractor",
)
ACCEL = dict(car=1.0, two_wheeler=1.8, bus=0.7, truck_loaded=0.6, tractor=0.4)
WEATHER_LABELS = dict(Dry="Clear daytime", Wet="Rain", Fog="Fog", Night="Night")
SIGHT = {"Dry": 100, "Wet": 50, "Fog": 20, "Night": 50}
DEFAULTS = dict(
    speed=80,
    target=30,
    reaction=2.5,
    weather="Dry",
    driver=DRIVERS[2],
    count=1,
    seed=42,
)
LIMITS = dict(
    speed=(1, 200),
    target=(1, 130),
    reaction=(0, 15),
    count=(1, 30),
    seed=(0, 2147483647),
)
EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)
STATIONS = (0, 200, 320)
START, END = -40, 350
MPS = 1 / 3.6


OPTIONAL = dict(
    grade=(-12, 12),
    warning=(1, 3000),
    accel=(0.1, 12),
    decel=(0.1, 12),
    sight=(1, 2000),
    stop=(0.1, 12),
    read=(0, 10),
    leg=(1, 3000),
    clear=(1, 3000),
)


def check(config):
    if (
        not isinstance(config, dict)
        or not DEFAULTS.keys() <= config.keys()
        or config.keys() - DEFAULTS.keys() - OPTIONAL.keys() - {"vehicle"}
    ):
        raise ValueError("Supply all virtual sensor settings.")
    if config.get("vehicle", "car") not in tuple(VEHICLE_LABELS):
        raise ValueError("Choose a listed vehicle.")
    for field, (low, high) in {**LIMITS, **OPTIONAL}.items():
        if field not in config:
            continue
        value = config[field]
        if (
            type(value) not in (int, float)
            or not isfinite(value)
            or not low <= value <= high
        ):
            raise ValueError(f"{field.title()} must be between {low} and {high}.")
        if field in ("count", "seed") and type(value) is not int:
            raise ValueError(f"{field.title()} must be a whole number.")
    if config["driver"] not in (*DRIVERS, PARTIAL, MIXED) or config[
        "weather"
    ] not in tuple(SIGHT):
        raise ValueError("Choose a listed driver and weather preset.")


def settings(config):
    check(config)
    key = config.get("vehicle", "car")
    weather = config["weather"]
    model = VEHICLES[key]
    cfg = dict(
        vehicle=key,
        accel=ACCEL[key],
        grade=0.0,
        warning=200.0,
        decel=model["a_wet" if weather == "Wet" else "a_dry"][1],
        sight=SIGHT[weather],
        read=1.5,
        leg=100.0,
        clear=100.0,
        stop=model["b_stop"],
    )
    cfg.update(config)
    if cfg["decel"] + 9.81 * cfg["grade"] / 100 <= 0:
        raise ValueError(
            "This downhill gradient cancels braking. Increase deceleration or reduce the downhill grade before driving."
        )
    return cfg


def advisory(cfg, speed, reaction):
    return dict(
        needed=required_distance(
            speed, cfg["target"], reaction, cfg["decel"], cfg["grade"]
        ),
        recognised=sign_recognised(
            speed, cfg["leg"], cfg["sight"], cfg["clear"], cfg["read"]
        ),
        sight_bound=visibility_bound(cfg["sight"], reaction, cfg["stop"]),
        braking=cfg["decel"],
        reaction=reaction,
    )


def trajectory(run_id, driver, speed, target, reaction, weather, start, cfg=None):
    """Piecewise constant acceleration. Positions and times are in metres and seconds."""
    if cfg is None:
        cfg = settings(
            dict(
                DEFAULTS,
                driver=driver,
                speed=speed,
                target=target,
                reaction=reaction,
                weather=weather,
            )
        )
    advice = advisory(cfg, speed, reaction)
    responds = advice["recognised"] and driver != DRIVERS[1]
    approach, entrance, inside = 0, cfg["warning"], cfg["warning"] + 120
    grade = cfg["grade"]
    decel = cfg["decel"] + 9.81 * grade / 100
    goal = (target + speed) / 2 if driver == PARTIAL and speed > target else target
    needed = required_distance(speed, goal, reaction, cfg["decel"], grade)
    entry = entry_speed(speed, goal, entrance, reaction, cfg["decel"], responds, grade)
    segments = []
    x, now, v = START, start, speed / 3.6

    def travel(to, acceleration=0.0):
        nonlocal x, now, v
        if to <= x:
            return
        final = sqrt(v * v + 2 * acceleration * (to - x))
        duration = 2 * (to - x) / (v + final)
        segments.append(dict(x=x, t=now, v=v, a=acceleration, duration=duration))
        x, now, v = to, now + duration, final

    travel(approach)
    times = [now]
    if responds and speed > target:
        travel(min(entrance, v * reaction))
        travel(min(entrance, needed), -decel)
    travel(entrance)
    times.append(now)
    # Re-accelerate within the remaining 120 m at the assumed net acceleration.
    if driver == DRIVERS[2] and entry < speed:
        cap = min(speed, target + 20) / 3.6
        if cap > v:
            travel(
                min(inside, entrance + (cap * cap - v * v) / (2 * cfg["accel"])),
                cfg["accel"],
            )
    travel(inside)
    times.append(now)
    interior = entry if abs(v * 3.6 - entry) < 1e-8 else v * 3.6
    travel(inside + 30)
    return dict(
        id=run_id,
        driver=driver,
        start=start,
        end=now,
        segments=segments,
        times=times,
        speeds=[speed, entry, interior],
        vehicle=cfg["vehicle"],
        **advice,
    )


def plan(config):
    cfg = settings(config)
    rng = random.Random(config["seed"])
    cars = []
    start = 0
    order = []
    for i in range(config["count"]):
        driver = config["driver"]
        if driver == MIXED:
            if not order:
                order = list(DRIVERS)
                rng.shuffle(order)
            driver = order.pop()
        speed = config["speed"]
        reaction = config["reaction"]
        if config["count"] > 1:
            speed = round(rng.uniform(max(1, speed - 5), min(200, speed + 5)), 2)
            reaction = round(
                rng.uniform(max(0, reaction - 0.25), min(15, reaction + 0.25)), 3
            )
        car = trajectory(
            f"V{i+1:03}",
            driver,
            speed,
            config["target"],
            reaction,
            config["weather"],
            start,
            cfg,
        )
        cars.append(car)
        start = car["end"]
    return cars


def message(cars, index):
    """Emit exactly one ESP32-schema message at the indexed crossing."""
    if type(index) is not int or not 0 <= index < 3 * len(cars):
        raise ValueError("Invalid virtual sensor sequence.")
    i, j = divmod(index, 3)
    car = cars[i]
    return reading(car["id"], j, car["times"][j], car["speeds"][j])


def reading(vehicle_id, j, when, speed):
    stamp = EPOCH + timedelta(seconds=when)
    return dict(
        run_id=vehicle_id,
        station_id=j + 1,
        timestamp=stamp.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        speed=round(speed, 8),
        unit="km/h",
        source="synthetic",
        scale="full",
        quality="assumed",
    )


def analyse(records, target):
    """Same validation and speed flags as the serial and CSV paths. No inferred samples."""
    data = sensors.validate(records)
    if not (data.source == "synthetic").all() or not (data.scale == "full").all():
        raise ValueError("Only synthetic full-scale messages belong in this session.")
    limit = target * MPS
    out = sensors.behaviour(data, limit)
    entries = out.entrance.dropna()
    audit = []
    for row in out.itertuples():
        notes = row.findings.split(" · ")
        # Keep the underlying sensor flag intact. In the demo, a vehicle that
        # never slowed and stayed above target is persistent excess, not recovery.
        if (
            "Speed rebound inside the village" in notes
            and pd.notna(row.approach)
            and row.entrance >= row.approach > limit
            and row.inside > row.entrance
        ):
            notes.remove("Speed rebound inside the village")
            notes.append("Persistent excessive speed")
        audit.append(
            dict(
                run_id=row.run_id,
                entry=None if pd.isna(row.entrance) else row.entrance <= limit,
                rebound=(
                    None
                    if pd.isna(row.inside)
                    else "Speed rebound inside the village" in notes
                ),
                sustained=(
                    None
                    if pd.isna(row.inside)
                    else "Sustained speed compliance" in notes
                ),
                reduction=(
                    None
                    if pd.isna(row.entrance)
                    else (row.approach - row.entrance) * 3.6
                ),
                persistent=(
                    None
                    if pd.isna(row.inside)
                    else min(row.approach, row.entrance, row.inside) > limit
                ),
                findings=" · ".join(notes),
            )
        )
    complete = out.dropna(subset=["approach", "entrance", "inside"])
    total = len(complete)
    excessive = int((complete.entrance > limit).sum())
    rebound = sum(a["rebound"] is True for a in audit)
    persistent = sum(a["persistent"] is True for a in audit)
    concerns = []
    measures = []
    if excessive:
        concerns.append(f"{excessive} above target at entry")
        measures.append(
            "Review advance warning distance, sign visibility and gateway markings."
        )
    if persistent:
        concerns.append(f"{persistent} above target at every station")
        measures.append("Check corridor-wide speed management and crossing needs.")
    if rebound:
        concerns.append(f"{rebound} speed rebound events")
        measures.append(
            "Review repeated speed reminders and appropriate traffic calming inside the village."
        )
    if not concerns and total:
        measures.append(
            "Verify approach and interior speeds in a field survey before selecting treatments."
        )
    return dict(
        summary=dict(
            total=total,
            incomplete=len(out) - total,
            monitored=len(out),
            excessive=excessive,
            compliant=total - excessive,
            persistent=persistent,
            concerns=concerns,
            measures=measures,
            means=[
                float(complete[k].mean() * 3.6) if total else None
                for k in ("approach", "entrance", "inside")
            ],
        ),
        audit=audit,
        entries=len(entries),
        compliant=int((entries <= limit).sum()),
        complete=int(out.inside.notna().sum()),
        rebounds=sum(a["rebound"] is True for a in audit),
        sustained=sum(a["sustained"] is True for a in audit),
    )
