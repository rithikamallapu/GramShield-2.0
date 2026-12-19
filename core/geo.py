import csv, json, math
from pathlib import Path
from .physics import valid

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    path = ROOT / "config" / f"{name}.json"
    if name == "irc_baseline" and (not path.exists() or not path.read_text().strip()):
        return {}
    return json.loads(path.read_text(encoding="utf8"))


CFG = read("scenarios")
VEHICLES = read("vehicle_classes")


def geometry(name="corridor"):
    return json.loads((ROOT / "data" / f"{name}.geojson").read_text())["coordinates"]


def zones():
    with (ROOT / "data/zones.csv").open() as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("No approach zones in zones.csv")
    if len({z["zone_id"] for z in rows}) != len(rows):
        raise ValueError("Duplicate zone")
    for z in rows:
        for k in z:
            if k.endswith(("_m", "_pct", "_kmh")) or k in ("lat", "lon"):
                z[k] = float(z[k]) if z[k] else None
        if z.get("lat") is None or z.get("lon") is None:
            raise ValueError("Latitude and longitude are required")
        if z["gradient_pct"] is None:
            z.update(gradient_pct=0, gradient_quality="assumed")
        if not (
            abs(z["lat"]) <= 90
            and abs(z["lon"]) <= 180
            and abs(z["gradient_pct"]) <= 12
        ):
            raise ValueError("Invalid location or grade")
        if z["quality"] not in ("unknown", "observed", "mapped", "assumed") or z[
            "weather"
        ] not in ("dry", "wet", "fog", "night"):
            raise ValueError("Invalid category")
        for k in CFG["exposure_weights"]:
            if z[k].lower() not in ("true", "false", "unknown"):
                raise ValueError(f"Invalid {k} flag. Use true, false or unknown.")
            z[k] = {"true": True, "false": False, "unknown": None}[z[k].lower()]
        for k in ["visibility_m", "target_kmh"]:
            valid(z[k], True)
        for k in ["posted_kmh", "sign_legibility_m", "occlusion_m"]:
            if z[k] != None:
                valid(z[k], True)
        valid(z["entry_chainage_m"])
        validate_sign(z)
        if z["sign_chainage_m"] is not None:
            delta = z["entry_chainage_m"] - z["sign_chainage_m"]
            if not math.isclose(
                delta if z["direction"] == "eastbound" else -delta,
                z["sign_distance_m"],
                abs_tol=0.01,
            ):
                raise ValueError("Check upstream chainage")
    return rows


def validate_sign(z):
    status = z.get("sign_status")
    for field in ("sign_legibility_m", "occlusion_m"):
        if z.get(field) is not None:
            try:
                valid(z[field], True)
            except ValueError as exc:
                raise ValueError(f"{field} must be positive or unknown") from exc
    if status == "present":
        if z.get("sign_distance_m") is None:
            raise ValueError("Sign marked present without a distance — survey required")
        valid(z["sign_distance_m"])
    elif (
        status not in ("unknown", "confirmed_absent")
        or z.get("sign_distance_m") is not None
        or z.get("sign_chainage_m") is not None
    ):
        raise ValueError("Invalid sign data")


def check_range(label, value, minimum, maximum):
    """Check scalar input explicitly, including a blank or nonfinite reading."""
    try:
        result = float(valid(value, signed=True))
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{label} requires a finite number.") from exc
    if not minimum <= result <= maximum:
        raise ValueError(f"{label} must be between {minimum:g} and {maximum:g}.")
    return result
