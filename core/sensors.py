"""Observations remain in their native scale. Never feed them into road models."""

import json
import numpy as np
import pandas as pd

FIELDS = "run_id station_id timestamp speed unit source scale quality".split()


def validate(data):
    df = pd.DataFrame(data).copy()
    if df.empty or not set(FIELDS) <= set(df):
        raise ValueError("Required columns are " + ", ".join(FIELDS))
    df = df[FIELDS].copy()
    if df.isna().any().any():
        raise ValueError("Missing sensor field")
    df.run_id = df.run_id.astype(str)
    if not df.run_id.str.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}").all():
        raise ValueError("Invalid run ID")
    for key, choices in dict(
        station_id=[1, 2, 3],
        unit=["km/h", "m/s", "cm/s"],
        source=["synthetic", "road", "tabletop"],
        scale=["full", "toy"],
        quality=["observed", "assumed", "unknown"],
    ).items():
        if not df[key].isin(choices).all():
            raise ValueError(f"Invalid {key}")
    if (
        (df.source == "road") & (df.scale != "full")
        | (df.source == "tabletop") & (df.scale != "toy")
        | (df.source == "synthetic") & (df.quality != "assumed")
    ).any():
        raise ValueError("Inconsistent source, quality or scale")
    if (
        df.groupby("run_id")[["source", "scale"]].nunique().gt(1).any().any()
        or df.duplicated(["run_id", "station_id"]).any()
    ):
        raise ValueError("Mixed or duplicated run")
    if not df.timestamp.astype(str).str.contains(r"(?:Z|[+-]\d\d:\d\d)$").all():
        raise ValueError("Include a time zone")
    df.timestamp = pd.to_datetime(df.timestamp, utc=True, format="ISO8601")
    df.speed = pd.to_numeric(df.speed, errors="raise")
    if not np.isfinite(df.speed).all() or (df.speed < 0).any():
        raise ValueError("Invalid speed")
    df = df.sort_values(["run_id", "station_id"]).reset_index(drop=True)
    if (df.groupby("run_id").timestamp.diff() <= pd.Timedelta(0)).any():
        raise ValueError("Out-of-order timestamps")
    df["mps"] = df.speed * df.unit.map({"km/h": 1 / 3.6, "cm/s": 0.01, "m/s": 1})
    return df


def from_csv(file):
    return validate(pd.read_csv(file, dtype={"run_id": str}, keep_default_na=False))


def synthetic(seed=43):
    rng = np.random.default_rng(seed)
    rows = []
    for i, speeds in enumerate(
        [
            (80, 28, 26),
            (76, 27, 47),
            (65, 65, 66),
            (85, 52, 30),
            (29, 28, 28),
            (70, 30, None),
        ]
        + rng.integers([55, 20, 18], [95, 58, 50], (14, 3)).tolist()
    ):
        for j, v in enumerate(speeds, 1):
            if v is not None:
                rows.append(
                    [
                        f"D{i+1:02}",
                        j,
                        f"2026-01-01T00:{i:02}:{j*12:02}Z",
                        v,
                        "km/h",
                        "synthetic",
                        "full",
                        "assumed",
                    ]
                )
    return validate(pd.DataFrame(rows, columns=FIELDS))


def behaviour(df, target_mps, tolerance_mps=0):
    if (
        not np.isfinite([target_mps, tolerance_mps]).all()
        or min(target_mps, tolerance_mps) < 0
    ):
        raise ValueError("Invalid threshold")
    df = validate(df)
    if df.scale.nunique() != 1 or df.source.nunique() != 1:
        raise ValueError("Choose one source and scale")
    rows = []
    for key, r in df.groupby("run_id"):
        s = r.set_index("station_id").mps
        a, b, c = [s.get(i) for i in (1, 2, 3)]
        limit = target_mps + tolerance_mps
        flags = []
        if len(s) < 3:
            flags.append("Incomplete")
        if "unknown" in r.quality.values:
            flags.append("Quality unknown")
        elif b is not None:
            if a is not None and a > limit:
                flags.append(
                    "Failure to slow down"
                    if b >= a
                    else (
                        "Successful speed reduction"
                        if b <= limit
                        else "Partial reduction"
                    )
                )
            if b > limit:
                flags.append("Excessive village entry speed")
            if c is not None:
                if b <= limit and c <= limit:
                    flags.append("Sustained speed compliance")
                if c > b + tolerance_mps and c > limit:
                    flags.append("Speed rebound inside the village")
        rows.append(
            dict(
                run_id=key,
                approach=a,
                entrance=b,
                inside=c,
                findings=" · ".join(flags) or "Unclassified",
            )
        )
    return pd.DataFrame(rows)


def capture(port, baud=115200, lines=60):
    """Read a bounded newline JSON burst, stopping on timeout."""
    if not port:
        raise ConnectionError("Hardware disconnected")
    try:
        import serial
    except ImportError as exc:
        raise ConnectionError("Install requirements-hardware.txt") from exc
    from serial.tools.list_ports import comports

    if port not in [p.device for p in comports()]:
        raise ConnectionError("USB serial port unavailable")
    records = []
    try:
        with serial.Serial(port, baud, timeout=0.5) as stream:
            for _ in range(lines):
                line = stream.readline(2048)
                if not line:
                    break
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError("Expected one object per line")
                records.append(record)
    except OSError as exc:
        raise ConnectionError("Check USB connection and port access") from exc
    if not records:
        raise ConnectionError("No readings received")
    return validate(records)
