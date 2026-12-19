"""Bidirectional Streamlit bridge. Only acknowledged crossings appear in the audit."""

from pathlib import Path
from uuid import uuid4
import streamlit as st
from time import monotonic
from core import drive, virtual, drive_review
from controller import relay

_panel = st.components.v1.declare_component(
    "virtual_stations", path=str(Path(__file__).with_name("virtual_panel"))
)


def process(state, event):
    if not isinstance(event, dict):
        raise ValueError("Malformed simulation event.")
    action = event.get("action")
    if action == "reset":
        return {}
    if action == "start":
        config = event.get("config")
        return dict(
            token=uuid4().hex,
            config=config,
            cars=virtual.plan(config),
            records=[],
            result=None,
        )
    if action != "cross":
        raise ValueError("Unknown simulator command.")
    if not state or event.get("token") != state["token"]:
        return state
    index = event.get("index")
    if type(index) is not int or index < 0 or index > len(state["records"]):
        raise ValueError(
            "Station event arrived out of sequence. Reset the demonstration."
        )
    if index < len(state["records"]):
        return state
    # Reconstruct measurements from the validated plan, never accept browser-supplied speeds.
    record = virtual.message(state["cars"], index)
    records = [*state["records"], record]
    result = virtual.analyse(records, state["config"]["target"])
    return dict(
        state,
        records=records,
        result=result,
        history=[*state.get("history", []), result["audit"][-1]["findings"]],
    )


def panel_key():
    generation = st.session_state.get("panel_generation", 0)
    return f"virtual_events_{generation}" if generation else "virtual_events"


def reload_panel():
    # Remount only the browser component. Keep confirmed crossings and inputs.
    s = st.session_state
    s.panel_generation = s.get("panel_generation", 0) + 1
    s.sim_revision = uuid4().hex
    if "live" in s.get("virtual_run", {}):
        if s.virtual_run["live"]["stage"] == "Running":
            s.manual_command = "pause"
        s.pop("local_pedal", None)
        s.pop("held_inputs", None)


def current_event(revision):
    """Reject queued component messages after mode changes and resets."""
    s = st.session_state
    event = s.get(panel_key())
    if (
        revision == s.get("sim_revision")
        and isinstance(event, dict)
        and event.get("revision") == revision
    ):
        return event.copy()
    return None


def _event(config, revision):
    session = st.session_state
    event = current_event(revision)
    if not event or "live" in session.get("virtual_run", {}):
        return
    session.pop("virtual_error", None)
    try:
        if event.get("action") == "start":
            event["config"] = config
        session.virtual_run = process(session.get("virtual_run", {}), event)
    except (TypeError, ValueError, OverflowError) as error:
        session.virtual_error = str(error)


def render(config, revision, **kwargs):
    s = st.session_state
    drive_review.update(s.get("virtual_run", {}))
    _panel(
        key=panel_key(),
        on_change=kwargs.pop("callback"),
        state=s.get("virtual_run", {}),
        config=config,
        revision=revision,
        error=s.get("virtual_error"),
        changed=s.get("changed_run", False),
        label=virtual.VEHICLE_LABELS[config["vehicle"]],
        weather=virtual.WEATHER_LABELS[config["weather"]],
        driver=virtual.DRIVER_LABELS[config["driver"]],
        **kwargs
    )


def automatic(config, revision):
    advice = virtual.advisory(config, config["speed"], config["reaction"])
    render(config, revision, callback=lambda: _event(config, revision), preview=advice)


def manual_event(revision):
    s = st.session_state
    event = current_event(revision)
    if not event or not s.get("pairing") or "live" not in s.get("virtual_run", {}):
        return
    if event.get("command") in ("start", "pause", "reset"):
        s.manual_command = event["command"]
    if event.get("pedal") in (-1, 0, 1):
        s.local_pedal = (monotonic(), "local", event["pedal"])
        s.local_ack = event.get("request", 0)


def advance_manual(config, revision):
    s = st.session_state
    room = s.get("pairing")
    r = s.get("virtual_run", {})
    if not room or revision != s.get("sim_revision") or "live" not in r:
        return None
    channel = relay()
    events = []
    connected, _, cmd = channel.host(room, events=events)
    if "local_pedal" in s:
        events.append(s.pop("local_pedal"))
    now = monotonic()
    last = s.get("last_tick", now)
    inputs = s.setdefault("held_inputs", {})
    cmd = s.pop("manual_command", cmd)
    if now - last > 3.5 or (s.get("was_paired") and not connected):
        if r["live"]["stage"] == "Running" and cmd != "reset":
            cmd = "pause"
        inputs.clear()
        events.clear()
        last = now
    pedal = drive.advance_inputs(r, last, now, inputs, events)
    if cmd:
        inputs.clear()
        pedal = 0
        r = drive.advance(r, 0, 0, cmd)
    s.last_tick = now
    s.was_paired = connected
    s.virtual_run = r
    d = r["live"]
    review = drive_review.update(r)
    channel.publish(
        room,
        dict(
            notice=review["notice"] if review else None,
            speed=d["v"] * 3.6,
            stage=d["stage"],
            target=config["target"],
            vehicle=virtual.VEHICLE_LABELS[config["vehicle"]],
            driver=r["cars"][d["index"]]["id"],
        ),
    )
    return now, pedal, connected, room


@st.fragment
def simulation_panel(config, revision, remote):
    # One fragment owns this panel. A delayed phone tick cannot mount a
    # second fragment over the automatic simulator after a mode change.
    s = st.session_state
    if revision != s.get("sim_revision"):
        return
    if not remote:
        automatic(config, revision)
        return
    tick = advance_manual(config, revision)
    if tick is None:
        return
    now, pedal, connected, room = tick
    render(
        config,
        revision,
        callback=lambda: manual_event(revision),
        room=room,
        tick=now,
        pedal=pedal,
        ack=s.get("local_ack", 0),
        connected=connected,
    )


def demonstrate(inputs):
    s = st.session_state
    modes = ["Automatic Simulation", "Mobile Remote Control"]
    with st.container(
        key="drive_options", horizontal=True, vertical_alignment="bottom"
    ):
        if "operation" not in s:
            s.operation = s.get("last_mode", modes[0])
        mode = st.radio(
            "Operating mode",
            modes,
            horizontal=True,
            key="operation",
            label_visibility="collapsed",
        )
        if mode is None:
            mode = s.last_mode
        s.last_mode = mode
        remote = mode == modes[1]
        driver = s.get("last_driver", virtual.DRIVERS[2])
        # Keep both widgets mounted in the same slots across mode changes.
        # Streamlit discards widget state when a widget disappears on a rerun.
        if "driving" not in s:
            s.driving = driver
        driver = st.selectbox(
            "Driver behaviour",
            list(virtual.DRIVER_LABELS),
            format_func=virtual.DRIVER_LABELS.get,
            key="driving",
            width=275,
            label_visibility="collapsed",
        )
        s.last_driver = driver
        if "fleet" not in s:
            s.fleet = s.get("last_count", 1)
        st.markdown("**Vehicles**", width="content")
        count = st.number_input(
            "Number of vehicles",
            1,
            30,
            key="fleet",
            width=120,
            label_visibility="collapsed",
        )
        s.last_count = count
        bundle = Path("/workspace/output/GramShield.zip")
        if (
            remote
            and Path(__file__).resolve().parent == Path("/workspace/work/GramShield")
            and bundle.is_file()
        ):
            st.download_button(
                "Download Wi-Fi ZIP",
                bundle.read_bytes(),
                "GramShield.zip",
                "application/zip",
                on_click="ignore",
                key="wifi_download",
                help="Run on a laptop and pair on the same trusted network without ChatGPT sign-in.",
            )
    try:
        config = virtual.settings(dict(inputs, driver=driver, count=count))
    except ValueError as err:
        st.error(str(err))
        return
    if (config, mode) != s.get("active_sim") or (
        remote and (not s.get("pairing") or "live" not in s.get("virtual_run", {}))
    ):
        previous = s.get("virtual_run", {})
        s.changed_run = bool(
            previous.get("token") and previous.get("live", {}).get("stage") != "Ready"
        )
        s.active_sim = (config, mode)
        s.sim_revision = uuid4().hex
        for k in (
            "last_tick",
            "held_inputs",
            "local_ack",
            "local_pedal",
            "manual_command",
            "virtual_error",
            "was_paired",
        ):
            s.pop(k, None)
        s.virtual_run = drive.ready(config) if remote else {}
        if s.get("pairing") and not remote:
            relay().close(s.pop("pairing"))
        if remote and not s.get("pairing"):
            s.pairing = relay().create()
    simulation_panel(config, s.sim_revision, remote)
    st.button(
        "Reload simulator",
        key="retry_simulator",
        on_click=reload_panel,
        help="Reload just the road display. Confirmed station readings and scenario settings are kept. An active drive pauses.",
        width="content",
    )
    st.caption(
        "Illustrative road · Distances and vehicle parameters assumed · Synthetic UTC starts 1 January 2026. Safety Simulation and Safety Analysis follow this drive. Site inventory stays separate."
    )
