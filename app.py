"""Local GramShield engineering console."""

import time
from core.report import export_site_card, prepare_card
from core.countermeasures import evaluate_countermeasures
from core.recommendations import treatments
from core.physics import required_distance
from core.sensitivity import tornado, REFERENCE, RANGES, rank_correlation
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from core.geo import CFG, VEHICLES, zones, read
from core.audit import audit_zone, corridor
from core.simulation import run, simulate
from core.report import export_csv, export_html_report, FOOT, CAVEAT


from visuals import (
    style,
    html,
    panel,
    metrics,
    chart,
    table,
    alignment,
    approach_profile,
    station_panel,
    profiles,
    COLORS,
)
from pathlib import Path
import website as site_ui
import drive_view

from html import escape
from core.geo import check_range

st.set_page_config(page_title="GramShield · Approach screening", layout="wide")
if "remote" in st.query_params:
    from controller import controller_page

    controller_page(st.query_params["remote"])
    st.stop()
style()
colors = COLORS
pages = site_ui.PAGES
revision = st.session_state.get("revision", 0)


def key(name):
    return f"{revision}_{name}"


def field(label, default, low, high, id, step=0.1):
    # Keep site-specific parameters when Streamlit retires a hidden widget.
    remembered = st.session_state.setdefault("remembered", {})
    if key(id) not in st.session_state and id in remembered:
        st.session_state[key(id)] = remembered[id]
    value = st.number_input(label, value=float(default), step=float(step), key=key(id))
    if value is not None:
        remembered[id] = value
    try:
        return check_range(label, value, low, high)
    except ValueError as error:
        st.error(str(error))
        invalid.append(str(error))
        return None


invalid = []
with st.sidebar:
    html('<div class="mast">Scenario inputs</div>')
    st.button("Reset to defaults", on_click=site_ui.reset, width="stretch")
    st.button(
        "Close inputs",
        key="close_drawer",
        on_click=site_ui.toggle_drawer,
        width="stretch",
    )
    with st.container(key="routing"):
        page = st.radio(
            "Workspace",
            ["Home", "Workspace", *pages, *site_ui.EXTRAS],
            on_change=site_ui.select_from_drawer,
            key="screen",
            label_visibility="collapsed",
        )
    try:
        inventory = zones()
        irc = read("irc_baseline")
    except (ValueError, KeyError, OSError) as err:
        st.error(f"Check the corridor and configuration files. {err}")
        st.stop()
    if page in ("Home", "Workspace"):
        st.title("Corridor Overview")
    index = st.selectbox(
        "Approach zone",
        range(len(inventory)),
        format_func=lambda i: inventory[i]["zone_id"]
        + " · "
        + inventory[i]["name"].replace("Synthetic ", ""),
        key="zone_index",
        on_change=site_ui.change_weather,
    )
    original = inventory[index]
    from core import virtual

    monitoring = page in site_ui.EXTRAS
    vehicle = st.selectbox(
        "Vehicle class",
        list(VEHICLES),
        format_func=virtual.VEHICLE_LABELS.get,
        key=key("vehicle"),
    )
    weather = st.selectbox(
        "Conditions",
        ["dry", "fog", "night", "wet"],
        format_func=lambda w: virtual.WEATHER_LABELS[w.title()],
        key=key("weather"),
        on_change=site_ui.change_weather,
    )
    if monitoring:
        zone = original["zone_id"]
        c = VEHICLES[vehicle]
        v = field("Approach speed (km/h)", 80, 1, 200, "v", 1)
        target = field("Village target (km/h)", 30, 1, 130, "target", 1)
        remembered = st.session_state.setdefault("remembered", {})
        from_site = remembered.get(
            zone + "sign_distance_m", original["sign_distance_m"]
        )
        warning_default = from_site if from_site != original["sign_distance_m"] else 200
        warning = field(
            "Warning distance (m)",
            warning_default,
            1,
            3000,
            zone + "demo_warning" + str(warning_default),
            1,
        )
        st.caption(
            "Assumed virtual approach. Changing inputs clears the run. Start again to apply them."
        )
        with st.expander("Advanced Settings"):
            t = field("Reaction time (s)", c["t"][1], 0, 15, "time" + vehicle)
            accel = field(
                "Acceleration (m/s²)",
                virtual.ACCEL[vehicle],
                0.1,
                12,
                "accel" + vehicle,
            )
            a = field(
                "Comfort deceleration (m/s²)",
                c["a_wet" if weather == "wet" else "a_dry"][1],
                0.1,
                12,
                "a" + vehicle + str(weather == "wet"),
            )
            grade = field(
                "Gradient (%)", original["gradient_pct"], -12, 12, zone + "grade"
            )
            sight = field(
                "Usable sight distance (m)",
                virtual.SIGHT[weather.title()],
                1,
                2000,
                "sight" + weather,
                1,
            )
            b = field(
                "Stopping deceleration (m/s²)", c["b_stop"], 0.1, 12, "b" + vehicle
            )
            readtime = field("Reading time (s)", 1.5, 0, 10, "read")
            leg = field("Proposed legibility (m)", 100, 1, 1000, "leg", 1)
            occl = field("Proposed clear range (m)", 100, 1, 1000, "occl", 1)
            seed = field("Random seed", 42, 0, 2147483647, "demoseed", 1)
            if seed is not None and not seed.is_integer():
                invalid.append("Random seed must be a whole number.")
        edited = {
            **st.session_state.get("site_edits", {}).get(zone, {}),
            "gradient_pct": grade,
        }
    else:
        sight = field(
            "Usable sight distance (m)",
            dict(dry=100, fog=20, night=50, wet=50)[weather],
            1,
            2000,
            "sight" + weather,
            1,
        )
        target = field("Village target (km/h)", 30, 1, 130, "target", 1)
        c = VEHICLES[vehicle]
        with st.expander("Site geometry", expanded=page == pages[1]):
            st.caption("Edits are assumed. The source inventory stays unchanged.")
            zone = original["zone_id"]
            grade = field(
                "Gradient (%)", original["gradient_pct"], -12, 12, zone + "grade"
            )
            edited = {"gradient_pct": grade}
            for name, label, low in [
                ("sign_distance_m", "Warning distance (m)", 0),
                ("sign_legibility_m", "Legibility (m)", 0.01),
                ("occlusion_m", "Unobstructed range (m)", 0.01),
            ]:
                if original["sign_status"] == "confirmed_absent":
                    break
                if original[name] is None:
                    st.caption(label + " · unknown · survey required")
                else:
                    edited[name] = field(
                        label, original[name], low, 3000, zone + name, 1
                    )
            if original["sign_status"] == "confirmed_absent":
                st.caption("Sign confirmed absent")
        with st.expander("Single vehicle", expanded=page == pages[1]):
            v = field("Approach speed (km/h)", 80, 0, 200, "v", 1)
            t = field("Reaction time (s)", c["t"][1], 0, 15, "time" + vehicle)
            a = field(
                "Comfort deceleration (m/s²)",
                c["a_wet" if weather == "wet" else "a_dry"][1],
                0.1,
                12,
                "a" + vehicle + str(weather == "wet"),
            )
        with st.expander("Visibility & recognition"):
            b = field(
                "Stopping deceleration (m/s²)", c["b_stop"], 0.1, 12, "b" + vehicle
            )
            readtime = field("Reading time (s)", 1.5, 0, 10, "read")
            st.caption("Proposed signs only · assumed")
            leg = field("Proposed legibility (m)", 100, 1, 1000, "leg", 1)
            occl = field("Proposed clear range (m)", 100, 1, 1000, "occl", 1)
    with st.container(key="other_settings" if monitoring else "study_settings"):
        with st.expander("Simulation design"):
            compliance = st.slider(
                "Compliance", 0.0, 1.0, 0.75, 0.05, key=key("compliance")
            )
            cap = field("Feasible maximum (m)", 300, 0, 2000, "cap", 5)
            q = st.selectbox("Design quantile", [0.95, 0.90], key=key("q"))
            n = st.selectbox("Trials per group", [10000, 2000, 500], key=key("n"))
        with st.expander("Treatment assumptions", expanded=page == pages[3]):
            requested = field("Requested sign distance (m)", 300, 0, 2000, "request", 5)
            rumble = field("Rumble strips before entry (m)", 150, 0, 2000, "rumble", 5)
            speedcap = field("Table cap (km/h)", 25, 1, 100, "speedcap", 1)
            threshold = st.slider(
                "Screening threshold", 0.0, 1.0, 0.10, 0.01, key=key("threshold")
            )
        st.caption("Design seed 42 · Evaluation seed 43")
        st.caption(FOOT)
site_ui.navigation(page)
if page == "Home":
    site_ui.landing()
    st.stop()
if page == "Workspace":
    site_ui.workspace()
    st.stop()
if invalid:
    st.error("Correct the scenario inputs before screening. " + " ".join(invalid))
    st.stop()

# Persist each site's explicit edits, and keep original survey fields for audit provenance.
overrides = st.session_state.setdefault("site_edits", {})
overrides[zone] = {k: value for k, value in edited.items() if original[k] != value}
rows = []
for item in inventory:
    change = overrides.get(item["zone_id"], {})
    row = {**item, **change, "input_quality": "assumed" if change else item["quality"]}
    if "sign_distance_m" in change:
        row["sign_chainage_m"] = None
    rows.append(row)
z = rows[index]
scenario = dict(
    vehicle=vehicle,
    weather=weather,
    visibility_m=sight,
    target_kmh=target,
    v_kmh=v,
    t_s=t,
    a_mps2=a,
    b_mps2=b,
    t_read_min_s=readtime,
    compliance=compliance,
    feasible_max_m=cap,
    q_design=q,
    proposed_sign_legibility_m=leg,
    proposed_occlusion_m=occl,
)
g = {**z, **scenario}
provenance = "synthetic" if z["source"] == "synthetic" else z["quality"]
meta = dict(
    scenario=scenario,
    trials=n,
    vehicle_parameters=c,
    approach_triangle=CFG["approach_speed_kmh"],
    tolerance_kmh=1,
    irc=irc,
    treatment_assumptions=dict(
        requested_m=requested, rumble_m=rumble, table_kmh=speedcap, threshold=threshold
    ),
    site_edits={k: v for k, v in overrides.items() if v},
    original_sites=[r for r in inventory if overrides.get(r["zone_id"])],
)

drive_view.check_context(monitoring, zone, scenario, z)
linked = drive_view.link() if page in pages[1:] else None
using_drive = bool(linked and page != pages[4])
if linked:
    drive_view.draw(linked, audit=page == pages[4])
    meta["drive_review"] = linked
    if using_drive:
        # Build a separate what-if case. Never fill or change inventory records.
        z = dict(linked["inputs"], name="Virtual approach", zone_id=zone)
        scenario = dict(scenario, **linked["inputs"])
        g = {**z, **scenario}
        v, t = g["v_kmh"], g["t_s"]
        meta.update(scenario=scenario, approach_triangle=None, fixed_approach_kmh=v)
        provenance = "synthetic"
    else:
        st.caption(
            "The HTML report includes the drive separately. Site rankings and cards use the corridor study."
        )
if page in site_ui.EXTRAS:
    from core.sensors import synthetic, from_csv, behaviour, capture
else:
    if page == pages[0]:
        from geographic import render_map

        render_map(v, target, t, a)
        st.subheader("Approach screening")
        st.caption(
            "Synthetic study sites are separate from NH 65. Choose a sample to use throughout the simulations and audit."
        )

        def choose_sample():
            st.session_state.zone_index = st.session_state.sample_index

        st.session_state.sample_index = index
        st.selectbox(
            "Sample approach",
            range(len(inventory)),
            key="sample_index",
            format_func=lambda i: inventory[i]["zone_id"]
            + " · "
            + inventory[i]["name"],
            on_change=choose_sample,
        )
    if page == pages[4]:
        panel(
            "Corridor study",
            f"{vehicle.replace('_',' ').title()} · {weather} · target {target:g} km/h · {provenance} · assumed",
        )
    if not using_drive and page != pages[4]:
        tags = sorted(
            set(
                [provenance, z["quality"], "assumed"]
                + (["unknown"] if z["sign_status"] == "unknown" else [])
            )
        )
        badges = "".join(f'<span class="tag">{tag}</span>' for tag in tags)
        if page == pages[0]:
            context = f"<b>{escape(z['zone_id'])} · {escape(z['name'])}</b>　{escape(z['direction'])}　/　{vehicle.replace('_',' ')} · {weather} · {sight:g} m sight　/　target {target:g} km/h　/　grade {grade:+g}%"
        else:
            context = f"<b>{escape(z['zone_id'])} · {escape(z['name'].removeprefix('Synthetic '))}</b> · {escape(z['direction'])} · {virtual.VEHICLE_LABELS[vehicle]} · {virtual.WEATHER_LABELS[weather.title()]} · Target {target:g} km/h · Grade {grade:+g}%"
        html(
            f'<div class="context"><span>{context}</span><span class="tags">{badges}</span></div>'
        )
    if not using_drive and overrides[zone]:
        st.caption(
            "Site inputs changed · assumed · Original values retained in export metadata."
        )
    if (
        page in (pages[2], pages[4])
        and not using_drive
        and (
            z["sign_status"] == "unknown"
            or (
                z["sign_status"] == "present"
                and None in (z["sign_legibility_m"], z["occlusion_m"])
            )
        )
    ):
        st.warning(
            "Recorded sign · unknown · survey required. Proposed warnings use separate assumed reading ranges."
        )


def fmt(x, unit=""):
    return "—" if x is None or pd.isna(x) else f"{x:.2f} {unit}"


def summary(r, show_metrics=True):
    if r["survey_required"]:
        st.warning("Sign location or reading range unknown · survey required")
    elif r["D_available"] is None:
        st.warning("Confirmed absent · no warning response modelled")
    elif r["infeasible"]:
        st.error("Infeasible slowing on this grade. Approach speed retained.")
    elif r["late_recognition"]:
        st.warning("Late recognition · no response modelled")
    elif r["deficit"] > 0:
        st.warning(
            f"Modelled entry is {r['entry_kmh']-r['scenario_target']:.1f} km/h above target. The warning comes too late for the assumed braking rate."
            if page == pages[1]
            else f"Warning falls short by {r['deficit']:.1f} m under the selected assumptions."
        )
    elif page != pages[3] and not using_drive:
        st.success("A responding driver has enough distance to reach the model target.")
    if not show_metrics:
        return
    metrics(
        ("Required distance", fmt(r["D_req"], "m")),
        ("Available warning", fmt(r["D_available"], "m")),
        ("Distance deficit", fmt(r["deficit"], "m")),
        ("Model entry" if using_drive else "Entry speed", fmt(r["entry_kmh"], "km/h")),
    )


if page == pages[0]:
    result = audit_zone(g, {})
    summary(result)
    panel("Zone inventory", "Chainage increases eastward")
    table(
        pd.DataFrame(rows)[
            [
                "zone_id",
                "name",
                "direction",
                "entry_chainage_m",
                "sign_status",
                "sign_distance_m",
                "gradient_pct",
                "quality",
                "source",
            ]
        ]
    )
elif page == pages[1]:

    lab = g
    r = audit_zone(lab, {})
    summary(r)
    with st.container(key="alignment"):
        if r["D_available"] and r["recognised"] is not None:
            road, speeds = st.columns(2, gap="medium")
            with road:
                alignment(r, lab, profile=False)
            with speeds:
                approach_profile(
                    r, lab, readings=linked["rows"][-1] if using_drive else None
                )
        else:
            alignment(r, lab, profile=False)
    with st.expander("Driver response and calculations"):
        st.caption(
            "The model uses the approach reading and assumes a response to a readable warning."
            if using_drive
            else "Edit the site and vehicle in Scenario inputs. Comparative Simulation uses separate driver distributions."
        )
        metrics(
            ("Sight bound", fmt(r["v_vis"], "km/h")),
            ("Effective target", fmt(r["scenario_target"], "km/h")),
            ("Required braking", fmt(r["required_decel"], "m/s²")),
            ("SI · n = 4", fmt(r["SI"])),
        )
        st.write(
            "Recognition",
            (
                "No sign"
                if lab["sign_status"] == "confirmed_absent"
                else {True: "Readable", False: "Late", None: "survey required"}[
                    r["recognised"]
                ]
            ),
            " · Non-response",
            fmt(v, "km/h"),
        )
        st.caption(CAVEAT)
        if r["flags"]:
            st.write("Flags", ", ".join(r["flags"]).replace("_", " "))
        st.code(
            f"""A = {a} + 9.81 × {grade}/100 = {a+9.81*grade/100:.4f} m/s²
    Sight bound = 3.6 × (√(({b} × {t})² + 2 × {b} × {sight}) − {b} × {t})
    v = {v}/3.6   u = {r['scenario_target']:.4f}/3.6
    Required when v > u and A > 0 = v × {t} + (v² − u²)/(2A)
    Entry if responding above target = 3.6 × √max(u², v² − 2A × max(0, D − v × {t}))
    Required braking = max(0, (v² − u²)/(2 × (D − v × {t})) − 9.81 × {grade}/100)
    SI = (entry / effective target)⁴""",
            language=None,
        )
elif page in site_ui.EXTRAS:
    with st.container(key="legacy_source"):
        mode = st.radio(
            "Observation source",
            ["Simulation", "Sample data", "CSV Import", "Hardware"],
            horizontal=True,
            key="mode",
        )
    if mode == "Simulation":
        from virtual_view import demonstrate

        demonstrate(
            dict(
                vehicle=vehicle,
                weather=weather.title(),
                speed=v,
                target=target,
                reaction=t,
                grade=grade,
                warning=warning,
                accel=accel,
                decel=a,
                sight=sight,
                stop=b,
                read=readtime,
                leg=leg,
                clear=occl,
                seed=int(seed),
            )
        )
        st.stop()
    st.caption("Station readings are independent of the road screening results.")
    data = None
    try:
        if mode == "Sample data":
            data = synthetic()
        if mode == "CSV Import":
            file = st.file_uploader("Station CSV", type="csv", key="station_csv")
            if file:
                st.session_state.pop("upload", None)
                st.session_state.upload = from_csv(file)
            else:
                st.session_state.pop("upload", None)
            data = st.session_state.get("upload")
        if mode == "Hardware":
            st.caption(
                "Optional ESP32 · USB serial on the Streamlit host · 115200 baud · newline JSON"
            )
            port = st.text_input("USB serial port", placeholder="COM3 or /dev/ttyUSB0")
            if st.button("Read one burst"):
                st.session_state.pop("burst", None)
                st.session_state.burst = capture(port)
                st.session_state.burst_port = port
            data = (
                st.session_state.get("burst")
                if st.session_state.get("burst_port") == port
                else None
            )
            if data is None:
                st.info(
                    "Hardware disconnected or waiting for a capture. Simulation works without USB."
                )

        if data is None:
            station_panel()
        with st.expander("Three-station layout"):
            html(site_ui.road().replace("\n", ""))
            st.caption("Illustrative three-station layout · Spacing is schematic")
        if data is not None:
            first, second, third, last = st.columns(4)
            source = first.selectbox("Observation provenance", data.source.unique())
            data = data[data.source == source]
            scale = second.selectbox("Measurement scale", data.scale.unique())
            data = data[data.scale == scale]
            toy = scale == "toy"
            unit = "cm/s" if toy else "km/h"
            factor = 100 if toy else 3.6
            limit = (
                third.number_input("Toy threshold (cm/s)", 0.0, value=30.0)
                if toy
                else target
            )
            tol = last.number_input(f"Tolerance ({unit})", 0.0, value=0.0)
            if not toy:
                third.number_input("Road target (km/h)", value=target, disabled=True)
            origin = {
                "synthetic": "synthetic",
                "road": "Road observations",
                "tabletop": "Tabletop measurements",
            }[source]
            connection = {
                "Sample data": "Sample data · synthetic readings",
                "Hardware": "USB burst received · port released",
                "CSV Import": "CSV import · user-supplied provenance",
            }[mode]
            html(
                f'<div class="sourceLine"><span class="tag {"toy" if toy else source}">{origin} · {scale} scale</span><span>{connection}　 /　 {", ".join(data.quality.unique())}</span></div>'
            )
            out = behaviour(data, limit / factor, tol / factor)
            cols = ["approach", "entrance", "inside"]
            out[cols] *= factor
            panel("Three stations", "Latest sample per station")
            station_panel(data, factor, unit)
            metrics(
                ("Runs", len(out)),
                ("Complete", out[cols].dropna().shape[0]),
                (
                    "Sustained compliance",
                    int(out.findings.str.contains("Sustained speed compliance").sum()),
                ),
                (
                    "Speed rebound",
                    int(out.findings.str.contains("Speed rebound").sum()),
                ),
            )
            st.caption(
                f"Threshold {limit:g} {unit} · Median entrance {fmt(out.entrance.median(),unit)}"
            )
            ids = st.multiselect(
                "Trace runs", out.run_id, default=out.run_id.head(5).tolist()
            )
            profiles(out, ids, unit, limit + tol)
            st.caption(
                "Sustained compliance requires entrance and inside speeds within the limit plus tolerance. Rebound requires a rise above both the limit and entrance speed plus tolerance. Unknown quality suppresses findings."
            )
    except (ValueError, ConnectionError, TypeError) as error:
        st.error(str(error))
        station_panel()
    st.download_button(
        "Download synthetic CSV template",
        export_csv(
            synthetic(),
            "Generated station readings, full scale, no calibration",
            "synthetic",
        ),
        "stations.csv",
        "text/csv",
    )
elif page == pages[2]:
    m, entries, x = run(g, n=n)
    idx = m.set_index("policy")
    design_row = idx.loc["gramshield"]
    names = {
        "no_warning": "No warning",
        "entry_0m": "At entry",
        "fixed_100": "Fixed 100 m",
        "fixed_300": "Fixed 300 m",
        "recorded_sign": "Virtual sign" if using_drive else "Existing sign",
        "gramshield": "GramShield",
        "irc": "IRC",
    }
    metrics(
        ("Design distance", fmt(design_row.distance_m, "m")),
        ("Design exceedance", f"{design_row.p_exceed:.1%}"),
        ("Fixed 300 m exceedance", f"{idx.loc['fixed_300','p_exceed']:.1%}"),
        ("Trials per policy", f"{n:,}"),
    )
    panel(
        "Entries above the model target + 1 km/h",
        f"Approach {v:.1f} km/h" if using_drive else "Assumed traffic speeds",
    )
    fig = go.Figure(
        go.Bar(
            orientation="h",
            y=m.policy.map(names),
            x=m.p_exceed,
            marker_color=[
                "#146443" if p == "gramshield" else "#789e92" for p in m.policy
            ],
            error_x=dict(
                type="data",
                array=m.p_exceed_high - m.p_exceed,
                arrayminus=m.p_exceed - m.p_exceed_low,
                color="#254338",
            ),
            text=[f" {p:.1%}" for p in m.p_exceed],
            textposition="outside",
            hovertemplate="%{y} · %{x:.1%}<extra></extra>",
        )
    )
    fig.update_xaxes(
        tickformat=".0%", range=[0, 1.24], tickvals=[0, 0.25, 0.5, 0.75, 1]
    )
    fig.update_yaxes(autorange="reversed")
    chart(fig, 282)
    if idx.loc["fixed_300", "p_exceed"] <= design_row.p_exceed:
        st.caption(
            "A fixed 300 m warning matches or improves on the design exceedance rate. Check the extra distance under Results."
        )
    with st.expander("Results, distributions and CSV"):
        st.caption(
            "Bars show simulated exceedance with 95% Wilson intervals. "
            + (
                "Approach speed is fixed at the first reading. Reaction, braking and compliance vary. The existing warning is virtual."
                if using_drive
                else "Approach speeds follow a triangular distribution with a 50 km/h minimum, 80 km/h mode and 100 km/h maximum. Individual vehicle settings do not replace these draws."
            )
        )
        if "irc" not in m.policy.values:
            st.caption("IRC baseline not loaded")
        if "recorded_sign" not in m.policy.values:
            st.caption(
                "Existing warning · "
                + (
                    "confirmed absent"
                    if z["sign_status"] == "confirmed_absent"
                    else "survey required"
                )
            )
        table(m)
        st.caption(CAVEAT)
        st.download_button(
            "Download matched results",
            export_csv(m, dict(meta, zone=z), provenance),
            "comparison.csv",
            "text/csv",
            on_click="ignore",
        )
        left, right = st.columns(2)
        with left:
            st.subheader("Entry distribution")
            chart(
                px.box(
                    entries.rename(columns=names),
                    labels={"value": "km/h", "variable": ""},
                    points=False,
                )
            )
        with right:
            st.subheader("Excess lead among responders")
            chart(
                px.bar(
                    m.assign(policy=m.policy.map(names)),
                    x="policy",
                    y="mean_excess_lead_m",
                    labels={"mean_excess_lead_m": "Mean distance (m)", "policy": ""},
                )
            )
    with st.expander("Compliance and traffic mix"):
        if st.toggle("Run compliance and traffic mix sweep", key=key("mix_enabled")):
            weights = {
                k: col.number_input(k, 0.0, 1.0, w, key=key("mix_" + k))
                for col, (k, w) in zip(st.columns(5), CFG["traffic_mix"].items())
            }
            if sum(weights.values()):
                sweep = pd.concat(
                    [
                        simulate(
                            dict(
                                g, vehicle=k, compliance=p, b_mps2=VEHICLES[k]["b_stop"]
                            ),
                            ["fixed_300", "gramshield"],
                            n,
                        ).assign(compliance=p, weight=w / sum(weights.values()))
                        for k, w in weights.items()
                        for p in CFG["compliance_sweep"]
                    ]
                )
                table(
                    sweep[
                        [
                            "vehicle",
                            "compliance",
                            "policy",
                            "weight",
                            "p_exceed",
                            "distance_m",
                        ]
                    ]
                )
                mixed = (
                    sweep.assign(weighted=sweep.weight * sweep.p_exceed)
                    .groupby(["policy", "compliance"], as_index=False)
                    .weighted.sum()
                )
                chart(
                    px.line(
                        mixed,
                        x="compliance",
                        y="weighted",
                        color="policy",
                        markers=True,
                    )
                )
                st.caption(
                    "Weights normalised. Each class uses its own placement and default stopping parameter."
                )
            else:
                st.error("Enter at least one positive traffic weight.")
elif page == pages[3]:
    case = audit_zone(g, {})
    journeys = linked["rows"] if using_drive else ()
    suggestions = treatments(g, case, journeys)
    panel(
        "Recommended treatments",
        (
            "Latest matching vehicle per trigger · assumed costs"
            if len(journeys) > 1
            else "Assumed cost tiers"
        ),
    )
    if suggestions:
        html(
            '<section class="treatmentAdvice">'
            + "".join(
                f"<article><strong>{escape(title)}</strong><span>{escape(tier)}</span><p>{escape(message)}</p></article>"
                for title, message, tier in suggestions
            )
            + "</section>"
        )
    elif journeys and not journeys[-1]["complete"]:
        st.caption("No treatment triggered yet. Waiting for the remaining stations.")
    else:
        st.caption("No treatment triggered under these conditions.")
    st.caption(
        "Screening output only. Treatments need engineering review and an approved road safety audit."
    )
    if (
        case["survey_required"]
        or case["infeasible"]
        or case["late_recognition"]
        or case["D_available"] is None
    ):
        summary(case, show_metrics=False)
    options = evaluate_countermeasures(
        z,
        dict(
            scenario,
            n_per_group=n,
            requested_m=requested,
            rumble_m=rumble,
            table_kmh=speedcap,
        ),
        p_threshold=threshold,
    )
    if options:
        base = simulate(g, ["recorded_sign"], n).iloc[0]
        names = {
            "shift_sign": "Move warning sign",
            "repeat_sign": "Add a second sign",
            "rumble_strips": "Rumble strips",
            "speed_table": "Speed table",
        }
        opts = pd.DataFrame(options)
        opts["params"] = opts.params.astype(str)
        feasible = [o for o in options if o["sufficient"]]
        panel(
            "Village entry treatments",
            f"{n:,} simulated trials per option · assumed effects",
        )
        if feasible:
            st.success(
                f"First option meeting the entry criteria · {names[feasible[0]['name']]}"
            )
        else:
            st.info(
                "No option meets all entry criteria. Review the warning placement and treatment settings."
            )

        def treatment_row(name, rate, deficit, cost, result, passes=False):
            distance = fmt(deficit, "m")
            return f'<tr><th scope="row">{escape(name)}</th><td data-label="Above target + 1 km/h">{rate:.1%}</td><td data-label="Median shortfall">{distance}</td><td data-label="Cost">{escape(cost)}</td><td data-label="Entry check" class="{"passed" if passes else ""}">{result}</td></tr>'

        body = treatment_row(
            "Current warning", base.p_exceed, base.median_deficit_m, "—", "Baseline"
        )
        for opt in options:
            body += treatment_row(
                names[opt["name"]],
                opt["p_exceed"],
                opt["deficit"],
                opt["cost_tier"].capitalize(),
                "Meets criteria" if opt["sufficient"] else "Falls short",
                opt["sufficient"],
            )
        html(
            '<table class="treatments" aria-label="Village entry screening"><thead><tr><th>Option</th><th>Above target + 1 km/h</th><th>Median shortfall</th><th>Cost tier</th><th>Entry check</th></tr></thead><tbody>'
            + body
            + "</tbody></table>"
        )
        st.caption(
            f"To qualify, no more than {threshold:.0%} of trials may exceed the target by over 1 km/h. Median shortfall must be zero and all trials feasible."
            + (" Inside-village speeds are assessed separately." if using_drive else "")
        )
        if any(opt["warning"] for opt in options):
            html(
                '<div class="tableCaution">Speed tables require engineering approval. Check braking needs and risks for heavy vehicles and two-wheelers.</div>'
            )
        with st.expander("Treatment assumptions, costs and CSV"):
            st.caption(
                f"Requested warning {requested:g} m · Rumble strips {rumble:g} m before entry · Speed table cap {speedcap:g} km/h. Change these in Scenario inputs."
            )
            st.caption(
                "The model assumes independent responses to repeated signs. A second sign needs a feasible downstream location. Strips alert every non-responder. Speed tables cap entry speed but do not remove a distance deficit. Gateway and feedback signs are recorded only."
            )
            if using_drive:
                st.caption(
                    f"Each trial starts at {v:.1f} km/h. Driver response varies. Options model entry only."
                )
            st.caption(f"Baseline severity index {base.SI_4:.2f}. {CAVEAT}")
            table(opts)
            preferred = st.selectbox(
                "Option to cost", opts.name.tolist(), format_func=names.get
            )
            cost = st.number_input(
                "Optional local estimate (INR)",
                min_value=0.0,
                value=None,
                key="cost" + z["zone_id"] + preferred,
            )
            opts["cost_inr"] = opts.name.map({preferred: cost})
            st.download_button(
                "Download candidate comparison",
                export_csv(
                    opts,
                    dict(
                        meta,
                        zone=z,
                        threshold=threshold,
                        requested_m=requested,
                        rumble_m=rumble,
                        table_kmh=speedcap,
                    ),
                    provenance,
                ),
                "options.csv",
                "text/csv",
                on_click="ignore",
            )
    else:
        st.caption(
            "Confirm the warning location and reading range to compare treatments."
        )
    with st.expander("What changes the distance most?"):
        reference = REFERENCE
        if using_drive:
            reference = dict(
                v_kmh=v,
                target_kmh=linked["rows"][-1]["effective_target_kmh"],
                t_s=t,
                a_mps2=a,
                gradient_pct=grade,
            )
            st.caption(
                "The dashed line is the linked drive. Each bar varies one input over the study range."
            )
        else:
            st.caption(
                "Reference car · 80 to 30 km/h · 2.5 s · 2 m/s² · level · 100 m visibility"
            )
        tor = tornado(reference, RANGES)
        chart(
            go.Figure(
                go.Bar(
                    y=tor.input.map(
                        {
                            "t_s": "Reaction time",
                            "v_kmh": "Approach speed",
                            "a_mps2": "Braking",
                            "gradient_pct": "Grade",
                            "target_kmh": "Target speed",
                        }
                    ),
                    base=tor[["d_req_low", "d_req_high"]].min(axis=1),
                    x=tor.swing,
                    orientation="h",
                )
            )
            .update_layout(
                xaxis_title="Required distance (m)", yaxis_autorange="reversed"
            )
            .add_vline(x=required_distance(**reference), line_dash="dot")
        )
        table(tor)
        _, entries, x = run(g, ["gramshield"], n)
        st.subheader("Spearman correlations · selected scenario")
        x["entry"] = entries.gramshield
        corr = pd.DataFrame(
            {
                k: rank_correlation(x[["v", "t", "a", "draw", k]], k)
                for k in ["need", "entry"]
            }
        )
        if using_drive:
            st.caption(
                "Approach speed is fixed, so its correlation is undefined. Other inputs still vary."
            )
        chart(
            px.bar(
                corr,
                barmode="group",
                labels={
                    "index": "v = approach, t = reaction, a = comfort, draw = compliance uniform",
                    "value": "Correlation",
                },
            )
        )
else:
    start = time.perf_counter()
    with st.expander("Filter by evidence quality"):
        selected = st.multiselect(
            "Evidence quality",
            ["assumed", "observed", "mapped", "unknown"],
            default=sorted({r["quality"] for r in rows}),
            key=key("quality"),
        )
    df = corridor([r for r in rows if r["quality"] in selected], scenario, n)
    if df.empty:
        st.info("No sites match this filter.")
    else:
        st.caption(
            "Sites are ranked by exceedance, then shortfall and exposure. Unknown sign data requires a survey."
        )
        table(
            df[
                [
                    "priority",
                    "name",
                    "quality",
                    "sign_status",
                    "exposure_tier",
                    "p_exceed",
                    "deficit",
                    "entry_kmh",
                    "flags",
                ]
            ]
        )
        with st.container(key="audit_downloads", horizontal=True):
            st.download_button(
                "Audit CSV",
                export_csv(df, meta, provenance),
                "audit.csv",
                "text/csv",
                on_click="ignore",
            )
            st.download_button(
                "HTML report",
                export_html_report(df, meta, provenance, time.perf_counter() - start),
                "audit.html",
                "text/html",
                on_click="ignore",
            )
        with st.expander("Printable site card"):
            site = st.selectbox(
                "Print site card",
                df.name.tolist(),
                key=key("card" + zone),
                index=(
                    df.name.tolist().index(z["name"])
                    if z["name"] in df.name.values
                    else 0
                ),
            )
            record = df[df.name == site].iloc[0].to_dict()
            card_site = next(row for row in rows if row["zone_id"] == record["zone_id"])
            record = prepare_card(
                card_site, record, scenario, n, meta["treatment_assumptions"]
            )
            st.download_button(
                "Printable site card",
                export_site_card(record),
                "site.html",
                "text/html",
                on_click="ignore",
            )
st.divider()
st.caption(FOOT)

bundle = Path("/workspace/output/GramShield.zip")
if (
    page == pages[4]
    and Path(__file__).resolve().parent == Path("/workspace/work/GramShield")
    and bundle.is_file()
):
    with st.expander("Project files"):
        st.download_button(
            "Download GramShield ZIP",
            bundle.read_bytes(),
            "GramShield.zip",
            "application/zip",
            on_click="ignore",
        )
