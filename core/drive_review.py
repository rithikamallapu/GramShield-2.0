"""Link confirmed virtual crossings to screening without editing the site inventory."""

from math import ceil

from .audit import audit_zone
from . import virtual


def model_inputs(config, speed, reaction):
    """Assumed geometry and parameters of the virtual road only."""
    return dict(
        vehicle=config["vehicle"],
        weather=config["weather"].lower(),
        v_kmh=speed,
        fixed_approach_kmh=speed,
        target_kmh=config["target"],
        t_s=reaction,
        a_mps2=config["decel"],
        gradient_pct=config["grade"],
        visibility_m=config["sight"],
        b_mps2=config["stop"],
        t_read_min_s=config["read"],
        sign_status="present",
        sign_distance_m=config["warning"],
        sign_chainage_m=None,
        sign_legibility_m=config["leg"],
        occlusion_m=config["clear"],
        proposed_sign_legibility_m=config["leg"],
        proposed_occlusion_m=config["clear"],
        source="synthetic",
        quality="assumed",
    )


def advice(audit, model, target, entry, inside):
    """Explain the evidence for each suggestion. Never infer a cause from speed alone."""
    notes = []
    if not model["recognised"]:
        notes.append(
            "The model gives too little sign reading time. Check sight lines and legibility before changing the warning position."
        )
    if model["deficit"] > 0:
        notes.append(
            f"The model needs {model['deficit']:.1f} m more warning. Test an upstream position at least {ceil(model['D_req'] * 10) / 10:.1f} m from entry, subject to a site check."
        )
    if entry is None:
        if not notes:
            notes.append(
                "The model has enough slowing distance. Wait for the entrance reading to check the driver's response."
            )
        return notes
    if audit["rebound"]:
        notes.insert(
            0,
            f"Speed rose {inside-entry:.1f} km/h over the next 120 m. Review a speed reminder and pedestrian crossings inside the village.",
        )
    if audit["persistent"]:
        notes.insert(
            0,
            "All three speeds exceeded the target. Review speed management along the entire approach and through the village.",
        )
    if not audit["entry"]:
        text = f"Entry was {entry-target:.1f} km/h above target."
        if model["recognised"] and not model["deficit"]:
            text += " The model allows enough distance. Check driver response and gateway treatments before moving the sign."
        notes.append(text)
    if inside is None:
        notes.append("Awaiting the inside reading to check for rebound.")
    elif audit["sustained"]:
        notes.append(
            "Both village readings met the target. Repeat the test with different drivers and conditions before selecting a treatment."
        )
    return notes


def crossing_notice(rows, count):
    """Report confirmed outcomes only. Keep earlier warnings visible in a batch."""
    completed = [r for r in rows if r["complete"]]
    if not completed:
        return None
    flagged = [r for r in completed if not r["sustained"]]
    row = (flagged or completed)[-1]
    entry, inside, target = (
        row[k] for k in ("entrance_kmh", "inside_kmh", "target_kmh")
    )
    if row["rebound"]:
        title = "Speed rebound inside the village"
        detail = f"Speed rose {inside-entry:.1f} km/h over 120 m."
    elif row["persistent"]:
        title = "Speed above target at all three stations"
        detail = f"Inside speed exceeded the target by {inside-target:.1f} km/h."
    elif not row["compliant"]:
        title = "Village entry above target"
        detail = f"Entry speed exceeded the target by {entry-target:.1f} km/h."
    else:
        title = "Both village speeds within target"
        detail = "Entry and inside readings met the target."
    batch = (
        f" · {len(flagged)} flagged in {len(completed)} completed trips"
        if count > 1
        else ""
    )
    return dict(
        warning=bool(flagged),
        title=title,
        label=f"{row['run_id']} · synthetic{batch}",
        message=f"Entry {entry:.1f} → inside {inside:.1f} km/h · Target {target:g} km/h. {detail}",
    )


def review(run):
    """Produce one row per vehicle with an approach crossing, including partial trips."""
    records = run.get("records", [])
    if not records:
        return None
    cfg = virtual.settings(run["config"])
    # Generated records have already passed the shared validator at ingestion.
    result = run["result"]
    findings = {row["run_id"]: row for row in result["audit"]}
    by_car = {car["id"]: car for car in run["cars"]}
    groups = {}
    for record in records:
        if (
            record["source"] != "synthetic"
            or record["unit"] != "km/h"
            or record["scale"] != "full"
            or record["quality"] != "assumed"
            or record["run_id"] not in by_car
        ):
            raise ValueError(
                "The drive link requires synthetic virtual station messages in km/h."
            )
        gates = groups.setdefault(record["run_id"], {})
        if record["station_id"] != len(gates) + 1:
            raise ValueError("Expected station readings in travel order.")
        gates[record["station_id"]] = record
    rows = []
    for identity, gates in groups.items():
        a = findings[identity]
        car = by_car[identity]
        v, entry, inside = (gates.get(i, {}).get("speed") for i in (1, 2, 3))
        inputs = model_inputs(cfg, v, car["reaction"])
        model = audit_zone(inputs, {})
        notes = advice(a, model, cfg["target"], entry, inside)
        rows.append(
            dict(
                run_id=identity,
                driver=car["driver"],
                source="synthetic",
                approach_kmh=v,
                entrance_kmh=entry,
                inside_kmh=inside,
                **{
                    f"station_{i}_utc": gates.get(i, {}).get("timestamp")
                    for i in (1, 2, 3)
                },
                target_kmh=cfg["target"],
                effective_target_kmh=model["scenario_target"],
                warning_m=cfg["warning"],
                reaction_s=car["reaction"],
                model_required_m=model["D_req"],
                model_deficit_m=model["deficit"],
                model_entry_kmh=model["entry_kmh"],
                entry_minus_model_kmh=(
                    None if entry is None else entry - model["entry_kmh"]
                ),
                reduction_kmh=a["reduction"],
                inside_change_kmh=None if inside is None else inside - entry,
                compliant=a["entry"],
                sustained=a["sustained"],
                rebound=a["rebound"],
                persistent=a["persistent"],
                complete=inside is not None,
                finding=a["findings"],
                review=" ".join(notes),
            )
        )
    return dict(
        session=run["token"][:8],
        mode="Mobile Remote Control" if "live" in run else "Automatic Simulation",
        configuration=cfg,
        rows=rows,
        notice=crossing_notice(rows, cfg["count"]),
        readings=len(records),
        complete=result["complete"],
        compliant=result["compliant"],
        entries=result["entries"],
        sustained=result["sustained"],
        rebounds=result["rebounds"],
        inputs=inputs,
    )


def update(run):
    """Cache one review per set of crossings. A reset or restart gets a fresh run."""
    if not run.get("records"):
        run.pop("review", None)
        return None
    if run.get("review", {}).get("readings") != len(run["records"]):
        run["review"] = review(run)
    return run["review"]
