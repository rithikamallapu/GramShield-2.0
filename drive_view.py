"""One session's synthetic drive, shared by the two engineering views."""

from html import escape
import pandas as pd
import streamlit as st

from core import drive_review, virtual
from core.report import export_csv
from visuals import html, table


def check_context(monitoring, zone, scenario, site):
    """Invalidate stale crossings on material site/input edits, not treatment sweeps."""
    s = st.session_state
    fields = (
        "vehicle",
        "weather",
        "visibility_m",
        "target_kmh",
        "v_kmh",
        "t_s",
        "a_mps2",
        "b_mps2",
        "t_read_min_s",
        "proposed_sign_legibility_m",
        "proposed_occlusion_m",
    )
    basis = (
        zone,
        tuple(scenario[k] for k in fields),
        tuple(
            site.get(k)
            for k in (
                "gradient_pct",
                "sign_distance_m",
                "sign_legibility_m",
                "occlusion_m",
            )
        ),
    )
    if s.get("drive_basis") is not None and s.drive_basis != basis:
        if s.get("virtual_run", {}).get("records"):
            s.drive_invalidated = True
        s.pop("virtual_run", None)
        s.pop("active_sim", None)
        s.pop("drive_basis", None)
        if "pairing" in s:
            from controller import relay

            relay().close(s.pop("pairing"))
    if monitoring:
        s.drive_basis = basis
        s.pop("drive_invalidated", None)


def signature(run):
    return run["token"], len(run["records"]), run["live"]["stage"]


@st.fragment(run_every=0.35)
def follow_remote(revision):
    """Keep the existing phone relay active while the laptop shows another tab."""
    from virtual_view import advance_manual

    s = st.session_state
    run = s.get("virtual_run", {})
    if "live" not in run or revision != s.get("sim_revision"):
        return
    before = signature(run)
    tick = advance_manual(run["config"], revision)
    if tick is None:
        return
    _, _, online, _ = tick
    run = s.virtual_run
    if signature(run) != before:
        st.rerun()
    live = run["live"]
    status = "Controller connected" if online else "Controller offline"
    st.caption(f"{status} · {live['stage']} · {live['v']*3.6:.1f} km/h")


def link():
    with st.container(key="drive_source", horizontal=True, vertical_alignment="center"):
        return _controls()


def _controls():
    s = st.session_state
    if s.get("drive_invalidated"):
        st.caption(
            "Inputs changed. The previous drive was cleared. Start a new run in Speed Monitoring to link readings."
        )
    run = s.get("virtual_run", {})
    if "live" in run:
        follow_remote(s.sim_revision)
    review = drive_review.update(run)
    if not review:
        if "live" in run and run["live"]["stage"] == "Running":
            st.info(
                "Waiting for station 1. The approach speed will update the calculations automatically."
            )
            st.stop()
        return None
    if s.get("source_token") != run["token"]:
        s.source_token = run["token"]
        s.follow_drive = True
        s.pop("link_widget", None)
    if "link_widget" not in s:
        s.link_widget = s.follow_drive
    s.follow_drive = st.toggle(
        "Use Speed Monitoring readings",
        key="link_widget",
        help="Switch off to use the original scenario and inventory. New drives link automatically.",
    )
    if not s.follow_drive:
        return None
    return review


def draw(review, audit=False):
    row = review["rows"][-1]
    cfg = review["configuration"]
    notice = review.get("notice")
    if notice:
        severity = "warning" if notice["warning"] else "clear"
        role = "alert" if notice["warning"] else "status"
        html(f"""<section class="crossingNotice {severity}" role="{role}">
<strong>{'Warning · ' if notice['warning'] else ''}{escape(notice['title'])}</strong><small>{escape(notice['label'])}</small>
<div>{escape(notice['message'])}</div></section>""")
    cells, times = [], []
    for i, (label, k) in enumerate(
        [
            ("Approach", "approach_kmh"),
            ("Village entry", "entrance_kmh"),
            ("Inside village", "inside_kmh"),
        ],
        1,
    ):
        value, stamp = row[k], row[f"station_{i}_utc"]
        warn = i > 1 and value is not None and value > cfg["target"]
        val = f"{value:.1f} <small>km/h</small>" if value is not None else "Pending"
        when = stamp[11:23] if stamp else "Awaiting crossing"
        times.append(f"{label} · {when}")
        cells.append(
            f'<div class="{"over" if warn else ""}"><span>0{i} · {label}</span><b>{val}</b></div>'
        )
    delta = row["entry_minus_model_kmh"]
    compare = f'Model entry {row["model_entry_kmh"]:.1f} km/h'
    if delta is not None:
        compare += f"　·　Entry minus model {delta:+.1f} km/h"
    if row["inside_change_kmh"] is not None:
        compare += f'　·　Change inside {row["inside_change_kmh"]:+.1f} km/h'
    mode = escape(review["mode"])
    vehicle = virtual.VEHICLE_LABELS[cfg["vehicle"]]
    weather = virtual.WEATHER_LABELS[cfg["weather"]]
    if row["rebound"]:
        finding = f'Speed rebound · +{row["inside_change_kmh"]:.1f} km/h'
    elif row["persistent"]:
        finding = "Above target at all three stations"
    elif row["entrance_kmh"] is None:
        finding = "Waiting for village entry"
    elif not row["compliant"]:
        finding = f'Entry {row["entrance_kmh"]-cfg["target"]:.1f} km/h above target'
    elif not row["complete"]:
        finding = "Entry on target · waiting for station 3"
    else:
        finding = "Both village readings within target"
    details = f'{mode} · {escape(row["run_id"])} · {vehicle} · {weather} · Grade {cfg["grade"]:+g}% · Warning {cfg["warning"]:g} m · Assumed reaction {row["reaction_s"]:g} s · Braking {cfg["decel"]:g} m/s²'
    warning = row["rebound"] or row["compliant"] is False
    info = ""
    if row["effective_target_kmh"] < cfg["target"]:
        info = f'<p>Visibility limits the model target to {row["effective_target_kmh"]:.1f} km/h. Compliance uses the drive target.</p>'
    advice = escape(row["review"])
    html(f"""<section class="driveEvidence">
<div class="driveSpeeds">{''.join(cells)}<div><span>Drive target</span><b>{cfg["target"]:g} <small>km/h</small></b></div></div>
<div class="driveAdvice{' concern' if warning else ''}"><strong>{escape(finding)}</strong><span>synthetic · {escape(row["run_id"])}</span></div>
{info}
<details><summary>Drive details</summary>
<p>{escape(row["finding"])} · {compare}</p>
<p>{advice}</p>
<p>{details}</p><p>Virtual UTC · {" · ".join(times)}</p></details></section>""")
    if cfg["count"] > 1:
        st.caption(
            f"Latest vehicle with readings shown above. {review['complete']} of {cfg['count']} trips complete · {review['compliant']}/{review['entries']} entries compliant · {review['rebounds']} rebound events among complete trips."
            if review["entries"]
            else "First crossing recorded. Entry compliance is pending."
        )
        if len(review["rows"]) > 1:
            with st.expander("All monitored journeys"):
                table(
                    pd.DataFrame(review["rows"])[
                        [
                            "run_id",
                            "approach_kmh",
                            "entrance_kmh",
                            "inside_kmh",
                            "model_entry_kmh",
                            "finding",
                            "review",
                        ]
                    ]
                )
    if audit:
        st.download_button(
            "Download drive analysis CSV",
            export_csv(
                review["rows"],
                dict(config=cfg, session=review["session"], mode=review["mode"]),
                "synthetic",
            ),
            "drive-analysis.csv",
            "text/csv",
            on_click="ignore",
        )
