"""Session-scoped rendezvous over the existing Streamlit WebSockets."""

from pathlib import Path
from threading import RLock
from collections import deque
from core.drive import PEDAL_TIMEOUT
from time import monotonic
from secrets import token_urlsafe
import streamlit as st


class Relay:
    def __init__(self):
        self.rooms = {}
        self.lock = RLock()

    def create(self):
        with self.lock:
            now = monotonic()
            self.rooms = {k: r for k, r in self.rooms.items() if now - r["host"] < 120}
            key = token_urlsafe(24)
            self.rooms[key] = dict(
                host=now,
                phone=-100,
                pedal=0,
                command=None,
                display={},
                client=None,
                ack=None,
                events=deque(maxlen=64),
            )
            return key

    def close(self, key):
        with self.lock:
            self.rooms.pop(key, None)

    def host(self, key, display=None, events=None):
        with self.lock:
            r = self.rooms.get(key)
            if not r:
                return False, 0, None
            now = monotonic()
            r["host"] = now
            if display is not None:
                r["display"] = display
            if events is not None:
                events.extend(r["events"])
            r["events"].clear()
            connected = now - r["phone"] < 3.5
            cmd = r["command"]
            r["command"] = None
            return (
                connected,
                r["pedal"] if now - r["phone"] < PEDAL_TIMEOUT else 0,
                cmd if connected else None,
            )

    def publish(self, key, display):
        with self.lock:
            if key in self.rooms:
                self.rooms[key]["display"] = display

    def phone(self, key, client, event=None):
        with self.lock:
            now = monotonic()
            r = self.rooms.get(key)
            if not r or now - r["host"] > 4:
                return dict(connection="Waiting for laptop")
            if client != r["client"] and now - r["phone"] < 3.5:
                return dict(connection="Another controller is active")
            if event is not None:
                pedal = event.get("pedal")
                cmd = event.get("command")
                if pedal not in (-1, 0, 1) or cmd not in (
                    None,
                    "start",
                    "pause",
                    "reset",
                ):
                    raise ValueError("Invalid remote control input.")
                r["events"].append((now, "phone", pedal))
                r.update(phone=now, pedal=pedal, client=client)
                if cmd and event.get("commandId", cmd) != r["ack"]:
                    r["command"] = cmd
                    r["ack"] = event.get("commandId", cmd)
            return dict(
                connection="Connected" if now - r["phone"] < 3.5 else "Pairing",
                ack=r["ack"],
                **r["display"]
            )


@st.cache_resource
def relay():
    return Relay()


def phone_event(key, client):
    relay().phone(key, client, st.session_state.control_event)


@st.fragment
def phone_screen(key):
    component = st.components.v1.declare_component(
        "phone_controls", path=str(Path(__file__).with_name("virtual_panel"))
    )
    client = st.session_state.setdefault("mobile_client", token_urlsafe(16))
    component(
        key="control_event",
        tick=monotonic(),
        phone=relay().phone(key, client),
        on_change=lambda: phone_event(key, client),
    )


def controller_page(key):
    st.markdown(
        "<style>header,footer{display:none!important}.stMainBlockContainer{max-width:520px;padding:12px 14px!important}</style>",
        unsafe_allow_html=True,
    )
    phone_screen(key)
