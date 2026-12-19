"""OSM reference view, independent of the synthetic screening inventory."""

from base64 import b64encode
import json
from pathlib import Path
import folium
from branca.element import MacroElement, Template
import streamlit as st
from streamlit_folium import st_folium
from core.physics import required_distance

ROOT = Path(__file__).parent


@st.cache_data(show_spinner=False)
def assets():
    folder = ROOT / "static/map"

    def url(file, mime):
        return f"data:{mime};base64," + b64encode((folder / file).read_bytes()).decode()

    return (
        url("leaflet.js", "text/javascript"),
        url("leaflet.css", "text/css"),
        url("../../map.css", "text/css"),
        json.loads((ROOT / "data/nh65.json").read_text()),
    )


def stations():
    entries = json.loads((ROOT / "config/station_locations.json").read_text())
    if not isinstance(entries, list):
        raise ValueError("Expected a list of station locations.")
    seen = set()
    for item in entries:
        if (
            not isinstance(item, dict)
            or type(item.get("station")) is not int
            or item.get("station") not in (1, 2, 3)
            or item["station"] in seen
        ):
            raise ValueError("Use unique station numbers 1–3.")
        seen.add(item["station"])
        if (
            item.get("quality") not in ("mapped", "observed")
            or not isinstance(item.get("source"), str)
            or not item["source"].strip()
        ):
            raise ValueError("Provide mapped or observed coordinates with a source.")
        for field, bound in (("lat", 90), ("lon", 180)):
            value = item.get(field)
            if type(value) not in (float, int) or not -bound <= value <= bound:
                raise ValueError(f"Invalid station {field}.")
    return entries


class Corridor(MacroElement):
    """Local Leaflet overlays with client-side selection, independent of reruns."""

    def __init__(self, payload):
        super().__init__()
        self._name = "Corridor"
        self.payload = payload
        self._template = Template((ROOT / "corridor.js").read_text())


def render_map(v, target, reaction, braking):
    st.markdown(
        '<div class="corridor-heading"><strong>NH 65 · Telangana, India</strong><span>27.63 km eastbound study section · mapped</span></div>',
        unsafe_allow_html=True,
    )
    js, css, theme, osm = assets()
    try:
        locations = stations()
    except (OSError, ValueError, TypeError) as error:
        st.warning(f"Station layer unavailable. {error}")
        locations = []
    m = folium.Map(
        location=[17.27, 78.87],
        tiles=None,
        zoom_start=12,
        zoom_control=False,
        min_zoom=9,
        max_zoom=19,
        zoom_snap=0.25,
        control_scale=True,
        prefer_canvas=True,
    )
    m.default_js = [("leaflet", js)]
    m.default_css = [("leaflet", css), ("gramshield", theme)]
    distance = required_distance(v, target, reaction, braking, 0)
    example = (
        f"Assumed · {v:g} → {target:g} km/h · level road · "
        f"{reaction:g} s · {braking:g} m/s². Required distance {distance:.1f} m."
    )
    Corridor(dict(osm=osm, stations=locations, example=example)).add_to(m)
    with st.container(key="geography"):
        st_folium(
            m, height=600, use_container_width=True, returned_objects=[], key="nh65"
        )
    st.caption(
        "OpenStreetMap · Survey markers identify places to inspect. Sign visibility, actual entry speeds and warning deficits are unverified. Satellite imagery is dated 6 February 2025."
    )
