import json
from html import escape
import pandas as pd
from .geo import read
from .countermeasures import evaluate_countermeasures

VERSION = "2.0"
CAVEAT = read("i18n/en")["severity_caveat"]
FOOT = (
    "Screening tool for qualified engineers. Not an approved audit or driver advisory."
)
LIMITS = (
    "assumed · Vehicle distributions, compliance, visibility, reading time and treatment effects "
    "are uncalibrated. Local costs, geometry, sign inventory and treatment feasibility require field verification."
)


def baseline_label():
    baseline = read("irc_baseline")
    if (
        baseline.get("loaded") is True
        and baseline.get("edition")
        and baseline.get("clause")
        and baseline.get("distance_by_speed_kmh")
    ):
        return f"IRC {baseline['edition']} · {baseline['clause']} · user supplied, verify applicability"
    return "IRC baseline not loaded"


STYLE = """<!doctype html><meta charset="utf-8"><title>GramShield audit</title>
<style>body{font:15px/1.5 system-ui;color:#173445;margin:4%;overflow-wrap:anywhere}th{text-align:left}.card{max-width:780px;margin:auto;padding:24px}.card h1{border-top:5px solid #0b655f;padding-top:14px}.values{display:flex;gap:20px;margin:18px 0}.values div{flex:1;border-bottom:2px solid #0b655f;padding:8px 0}.values b{font-size:22px;display:block}pre{white-space:pre-wrap}@page{size:A4;margin:15mm}@media print{.card{padding:0;font-size:10pt}.card h1{font-size:20pt}.card h2{font-size:14pt}td,th{font-size:8pt;padding:3px}}
h1,h2{color:#08685e}table{border-collapse:collapse;font-size:13px}td,th{padding:7px;border-bottom:1px solid #cad9da}th{background:#e4f3f0}article{overflow:auto}small{display:block;margin:20px 0}@media print{article{overflow:visible}body{font-size:11pt}}</style>"""


def export_csv(results, assumptions, provenance):
    df = pd.DataFrame(results).copy()
    df["assumptions"] = json.dumps(assumptions, sort_keys=True, default=str)
    df["provenance"] = "synthetic" if "synthetic" in provenance.lower() else provenance
    if "quality" not in df:
        df["quality"] = "assumed"
    df["limitations"] = LIMITS
    df["baseline"] = baseline_label()
    if "survey_required" in df:
        df["survey_status"] = df.survey_required.map(
            {True: "survey required", False: ""}
        )
    df["version"] = VERSION
    df["caveat"] = CAVEAT
    for k, v in [("design_seed", 42), ("test_seed", 43)]:
        if k not in df:
            df[k] = v
    return df.to_csv(index=False, lineterminator="\n").encode()


def drive_section(assumptions):
    link = assumptions.get("drive_review") if isinstance(assumptions, dict) else None
    if not link:
        return ""
    data = pd.DataFrame(link["rows"])
    values = data[
        [
            "run_id",
            "approach_kmh",
            "entrance_kmh",
            "inside_kmh",
            "model_entry_kmh",
            "model_deficit_m",
            "finding",
        ]
    ].copy()
    for col in ("entrance_kmh", "inside_kmh"):
        values[col] = pd.to_numeric(values[col], errors="raise")
    values.columns = [
        "ID",
        "Approach",
        "Entry",
        "Inside",
        "Model entry",
        "Shortfall (m)",
        "Finding",
    ]
    reviews = "".join(
        f"<li>{escape(row['run_id'])} · {escape(row['review'])}</li>"
        for row in link["rows"]
    )
    return (
        "<h2>Speed Monitoring · synthetic drive</h2>"
        + f"<p>{escape(link['mode'])} · {link['complete']} complete journeys · {link['rebounds']} rebound events. "
        + "Speeds in km/h. Pending readings are excluded. These virtual crossings do not affect corridor priority.</p>"
        + values.to_html(
            index=False, float_format=lambda v: f"{v:.2f}", na_rep="Pending", border=0
        )
        + "<h3>For engineering review</h3><ul>"
        + reviews
        + "</ul><h2>Corridor study</h2>"
    )


def export_html_report(results, assumptions, provenance, runtime=0):
    df = pd.DataFrame(results)
    cols = [
        k
        for k in [
            "name",
            "quality",
            "sign_status",
            "D_req",
            "D_available",
            "deficit",
            "entry_kmh",
            "p_exceed",
            "exposure_tier",
            "priority",
            "flags",
        ]
        if k in df
    ]
    displayed = df[cols].copy()
    if "flags" in displayed:
        displayed["flags"] = displayed["flags"].map(
            lambda flags: (
                ", ".join(str(f).replace("_", " ") for f in flags)
                if isinstance(flags, list)
                else str(flags)
            )
        )
    displayed = displayed.rename(
        columns={
            "D_req": "Required (m)",
            "D_available": "Available (m)",
            "deficit": "Deficit (m)",
            "p_exceed": "Exceedance",
            "entry_kmh": "Entry (km/h)",
            "exposure_tier": "Exposure",
            "sign_status": "Sign",
        }
    )
    table = displayed.to_html(
        index=False, float_format=lambda v: f"{v:.3f}", na_rep="—", border=0
    )
    return (
        STYLE
        + f"""<h1>GramShield {VERSION} · Corridor audit</h1>
    {escape(provenance)} · Seeds 42 / 43 · Runtime {runtime:.3f} s
    <p>{escape(baseline_label())}</p>{drive_section(assumptions)}<article>{table}</article>
    <p>A dash indicates an unavailable or inapplicable value. Unknown sign or reading range · survey required.</p>
    <p>{LIMITS}</p>
    <h2>Method</h2>Convert speeds to m/s. Effective slowing A = a + 9.81 × grade / 100.
    For v &gt; u, required distance = vt + (v² − u²)/(2A). Deficit = max(0, required − available).
    Responding entry = max(u, √max(0, v² − 2A max(0, D − vt))). For non-response retain v. Unknown response is left unspecified.
    Sight bound = √((bt)² + 2bS) − bt. Recognition requires min(read ranges) ≥ v × reading time.
    p_exceed is the simulated fraction above scenario target plus tolerance. Priority sorts this fraction, deficit and exposure descending within a group.
    SI = (entry / target)⁴. {CAVEAT}
    <h2>Assumptions</h2><pre>{escape(json.dumps(assumptions,default=str,ensure_ascii=False,indent=2))}</pre>
    <h2>Inputs and results by site</h2>"""
        + "".join(
            "<details><summary>"
            + escape(str(r.get("name", "Zone")))
            + "</summary>"
            + "<pre>"
            + escape(
                json.dumps(
                    json.loads(pd.Series(r).to_json()), indent=2, ensure_ascii=False
                )
            )
            + "</pre>"
            + "</details>"
            for r in df.to_dict("records")
        )
        + f"<small>{FOOT}</small>"
    )


def export_site_card(zone_result, lang="en"):
    import re

    r = zone_result
    words = read("i18n/en")
    if re.fullmatch("[a-z]{2}", lang):
        try:
            words.update(read("i18n/" + lang))
        except FileNotFoundError:
            pass
    key = (
        "survey"
        if r["survey_required"]
        else (
            "absent"
            if r["sign_status"] == "confirmed_absent"
            else (
                "infeasible"
                if r["infeasible"]
                else (
                    "late"
                    if r["late_recognition"]
                    else "short" if r["deficit"] else "covered"
                )
            )
        )
    )

    def clean(x):
        return escape(str(x))

    html = (
        STYLE
        + '<main class="card">'
        + f"<h1>{clean(r['name'])}</h1><p>GramShield 2.0 · {clean(r['source'])} / {clean(r['quality'])} · Seeds 42 / 43</p><h2>{words[key]}</h2>"
    )
    html += '<div class="values">'
    for k, label in zip(["D_req", "deficit", "entry_kmh"], words["labels"]):
        html += (
            f"<div>{label}<b>"
            + ("—" if pd.isna(r[k]) else f"{r[k]:.2f}")
            + "</b></div>"
        )
    return (
        html
        + f"</div><h2>{words['review']}</h2>"
        + clean(r.get("treatments", "Field survey"))
        + "<small>Assumptions · "
        + clean(r.get("assumptions", "Constant braking, responsive driver if readable"))
        + "</small>"
        + f"<small>{escape(baseline_label())} · {LIMITS}</small>"
        + words["footer"]
        + "</main>"
    )


def prepare_card(site, record, scenario, trials, options):
    """Compute candidates with the same parameters used for the treatment comparison."""
    cfg = dict(
        scenario,
        n_per_group=trials,
        requested_m=options["requested_m"],
        rumble_m=options["rumble_m"],
        table_kmh=options["table_kmh"],
    )
    candidates = evaluate_countermeasures(site, cfg, p_threshold=options["threshold"])
    if candidates:
        shortlist = " · ".join(
            f"{r['name'].replace('_',' ')} ({r['cost_tier']}, exceedance {r['p_exceed']:.1%})"
            for r in candidates[:3]
        )
        if not any(r["sufficient"] for r in candidates):
            shortlist += ". No candidate meets the screening criteria."
        if any(r["name"] == "speed_table" for r in candidates[:3]):
            shortlist += " Speed table requires engineering review for heavy vehicles and two-wheelers."
    else:
        shortlist = (
            "Field survey and engineering review required before comparing changes."
        )

    def measure(k):
        return "unknown" if site.get(k) is None else f"{site[k]:g} m"

    params = (
        f"{cfg['vehicle']}, {cfg['weather']}, sight {cfg['visibility_m']:g} m, grade {site['gradient_pct']:g}%, "
        f"{cfg['v_kmh']:g} to {record['scenario_target']:.2f} km/h, reaction {cfg['t_s']:g} s, "
        f"comfort {cfg['a_mps2']:g} m/s², stopping {cfg['b_mps2']:g} m/s², reading {cfg['t_read_min_s']:g} s. "
        f"Sign {site['sign_status'].replace('_',' ')}, distance {measure('sign_distance_m')}, "
        f"legibility {measure('sign_legibility_m')}, clear range {measure('occlusion_m')}. "
        f"Compliance {cfg['compliance']:.0%}, {trials} draws, threshold {options['threshold']:.0%}. "
        f"Shift {cfg['requested_m']:g} m, maximum {cfg['feasible_max_m']:g} m, strips {cfg['rumble_m']:g} m, table {cfg['table_kmh']:g} km/h."
    )
    return dict(record, assumptions=params, treatments=shortlist)
