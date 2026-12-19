"""Screening suggestions derived from existing audit results and virtual readings."""

from math import ceil


def treatments(site, case, journeys=()):
    """Show each trigger once, with the latest matching vehicle in a batch."""
    found = {}
    for row in journeys or (None,):

        def add(key, title, text, cost="Low"):
            prefix = (
                f"{row['run_id']} · " if row is not None and len(journeys) > 1 else ""
            )
            found[key] = (title, prefix + text, cost)

        speed = row["approach_kmh"] if row else site["v_kmh"]
        entry = row["entrance_kmh"] if row else case["entry_kmh"]
        target = row["target_kmh"] if row else site["target_kmh"]
        need = row["model_required_m"] if row else case["D_req"]
        gap = row["model_deficit_m"] if row else case["deficit"]
        if (
            site["sign_status"] in ("unknown", "absent", "confirmed_absent")
            or case["survey_required"]
        ):
            status = {
                "confirmed_absent": "No sign is recorded",
                "absent": "No sign is recorded",
                "unknown": "Sign status is unknown",
            }.get(site["sign_status"], "The sign reading range is unknown")
            add(
                0,
                "Survey the sign",
                f"{status} at {site['name']}. A site survey is required before deciding on placement.",
            )
        if gap is not None and gap > 0 and need is not None:
            add(
                1,
                "Move the advance warning earlier",
                f"The warning is {gap:.2f} m short of the {need:.2f} m needed at an approach speed of {speed:.1f} km/h. Review a position at least {ceil(need*10)/10:g} m before the entrance.",
            )
        if entry is not None and entry > target:
            source = "Virtual" if row else "Modelled"
            add(
                2,
                "Add a speed reminder before the entrance",
                f"{source} entry speed was {entry:.1f} km/h against a {target:g} km/h target. Review a repeat {target:g} km/h sign or a speed-feedback display on the approach.",
            )
        if row and row["complete"] and row["rebound"]:
            add(
                3,
                "Add a reminder inside the village",
                f"Speed rose by {row['inside_change_kmh']:.1f} km/h over the 120 m after entry. Review a repeat speed sign and a pedestrian crossing warning inside the village.",
            )
        if (
            site["weather"].lower() == "night"
            and need is not None
            and site["visibility_m"] < need
        ):
            add(
                4,
                "Improve night visibility",
                f"Night sight distance is {site['visibility_m']:g} m. The vehicle needs {need:.1f} m to slow down. Check retroreflective signs, delineators and lighting at the entrance and crossing.",
                "Low to medium",
            )
        if row and row["complete"] and row["compliant"] and row["sustained"] is False:
            add(
                5,
                "Slow traffic along the full village length",
                "The driver met the entry target but exceeded it inside the village. Assess gateway rumble strips, a raised crossing or a narrower carriageway for local suitability.",
                "Medium",
            )
    return [found[k] for k in sorted(found)]
