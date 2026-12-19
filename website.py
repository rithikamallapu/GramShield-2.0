"""Shared web navigation and presentation for the local Streamlit application."""

from base64 import b64encode
from pathlib import Path
import streamlit as st
from visuals import GLYPHS, html, uri

ROOT = Path(__file__).parent
PAGES = (
    "Corridor Overview",
    "Scenario Lab",
    "Comparative Simulation",
    "Treatments & Sensitivity",
    "Audit Report",
)
EXTRAS = ("Speed Behaviour Analysis", "Sensor Monitoring")
MODULES = [
    (
        "Road Intelligence",
        "Explore NH 65 near Hyderabad and review rural approaches on street and satellite maps.",
        (PAGES[0],),
        0,
    ),
    (
        "Speed Monitoring",
        "Follow speeds through three stations and check compliance and rebound.",
        EXTRAS,
        2,
    ),
    (
        "Safety Simulation",
        "Test a single approach or compare warning placements with Monte Carlo trials.",
        PAGES[1:3],
        1,
    ),
    (
        "Safety Analysis",
        "Compare treatments, explore sensitivity and export an audit or site card.",
        PAGES[3:],
        4,
    ),
]


def module_name(page):
    return next(title for title, _, views, _ in MODULES if page in views)


LOGO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 48" fill="none"><path d="M22 1 42 8v13c0 12-8 20-20 26C10 41 2 33 2 21V8Z" fill="#103e2c"/><path d="m22 5 16 6v10c0 7-3 12-8 16L24 13h-4l-6 24c-5-4-8-9-8-16V11Z" fill="#35a76c"/><path d="m17 13-6 21 3 3 5-24zm10 0 6 21-3 3-5-24zM21.4 15h1.2v4h-1.2zm-.3 7h1.8v6h-1.8zm-.5 10h2.8v9h-2.8z" fill="white"/></svg>"""
ARROW = '<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="M3 12h17m-7-7 7 7-7 7"/></svg>'


@st.cache_data(show_spinner=False)
def asset(name):
    return b64encode((ROOT / "assets" / name).read_bytes()).decode("ascii")


def go(page):
    st.session_state.screen = page
    st.session_state.drawer = False


def select_from_drawer():
    st.session_state.drawer = False


def change_weather():
    if st.session_state.screen in ["Home", "Workspace"]:
        go(PAGES[0])


def toggle_drawer():
    st.session_state.drawer = not st.session_state.get("drawer", False)


def button(label, key, dest):
    st.button(label, key=key, on_click=go, args=(dest,), width="content")


def reset():
    state = st.session_state
    if state.get("pairing"):
        from controller import relay

        relay().close(state.pop("pairing"))
    view = state.screen
    revision = state.get("revision", 0) + 1
    for k in list(state):
        if k not in ("screen", "upload", "burst", "burst_port", "mode"):
            del state[k]
    state.revision = revision
    state.zone_index = 0
    state.screen = view


def navigation(page):
    home = page == "Home"
    workspace = page == "Workspace"
    css = (ROOT / "website.css").read_text() + (ROOT / "virtual_panel" / "notice.css").read_text()
    css = (
        css.replace("FONT_DATA", asset("Manrope.ttf"))
        .replace("SHIELD_DATA", uri(LOGO))
        .replace("ARROW_DATA", uri(ARROW))
    )
    if not st.session_state.get("drawer", False):
        css += "[data-testid=stSidebar]{display:none!important}"
    if home or workspace:
        css += ".stMainBlockContainer{padding:0!important;max-width:none!important}.stMainBlockContainer>div{gap:0!important}"
    st.markdown("<style>" + css + "</style>", unsafe_allow_html=True)
    with st.container(key="topnav", horizontal=True, vertical_alignment="center"):
        if home:
            html('<div class="homebrand">GramShield</div>')
        else:
            button("GramShield", "wordmark", "Workspace")
            button("Home", "home", "Home")
            if not workspace:
                button("Workspace", "openwork", "Workspace")
                st.button(
                    "Scenario inputs",
                    key="settings",
                    on_click=toggle_drawer,
                    width="content",
                )
    if not home and not workspace:
        with st.container(key="bar", horizontal=True, vertical_alignment="center"):
            for title, _, views, _ in MODULES:
                dest = views[0]
                key = f"tab{PAGES.index(dest)}" if dest in PAGES else "monitor"
                st.button(
                    title,
                    key=key,
                    type="primary" if page in views else "secondary",
                    on_click=go,
                    args=(dest,),
                )
        if page in PAGES[1:]:
            start = 1 if page in PAGES[1:3] else 3
            with st.container(
                key="tools", horizontal=True, vertical_alignment="center"
            ):
                st.title(module_name(page), width="content")
                for i in (start, start + 1):
                    st.button(
                        PAGES[i],
                        key=f"tab{i}" if i != start else f"detail{i}",
                        type="primary" if page == PAGES[i] else "secondary",
                        on_click=go,
                        args=(PAGES[i],),
                    )
    if st.session_state.get("last_screen") != page:
        st.session_state.last_screen = page
        # Streamlit preserves scroll position on rerun. Reset it only on a change of view.
        st.components.v1.html(
            """<script>const main=window.parent.document.querySelector('[data-testid=stMain]');if(main)main.scrollTop=0</script>""",
            height=0,
        )
    else:
        # Reserve the scroll helper slot so inputs and iframes do not move on reruns.
        st.empty()


def footer():
    html(
        '<footer class="sitefoot"><strong>GramShield <small>2.0</small></strong><span>Engineering screening only. Field verification required.</span></footer>'
    )


def icon(i):
    return f'<svg width="29" height="29" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" fill="none" aria-hidden="true"><path d="{GLYPHS[i]}"/></svg>'


def road():
    """Schematic strip map shared by the introduction and vehicle profiles."""
    places = [
        ("Highway approach", "Measure incoming speed"),
        ("Village entrance", "Check the speed reduction"),
        ("Inside the village", "Detect speed rebound"),
    ]
    labels = "".join(
        f"<div><small>STATION 0{i}</small><b>{label}</b><span>{detail}</span></div>"
        for i, (label, detail) in enumerate(places, 1)
    )
    markers = ""
    for x in [150, 450, 750]:
        markers += f'<g transform="translate({x} 0)"><path d="M0 60V139" stroke="#007b73" stroke-width="2" stroke-dasharray="4 4"/><rect x="-6" y="55" width="12" height="10" rx="2" fill="#0eb49a"/><rect x="-6" y="133" width="12" height="10" rx="2" fill="#0eb49a"/><circle cy="99" r="12" fill="#0aa991" stroke="white" stroke-width="3"/></g>'
    return f"""<div class="roadstrip"><svg viewBox="0 0 900 154" role="img" aria-label="Three sensor pairs across the highway, entrance and village" xmlns="http://www.w3.org/2000/svg"><defs>
    <g id="tree"><path d="M0 0v-28" stroke="#41665d" stroke-width="4"/><ellipse cy="-26" rx="11" ry="17" fill="#6da695"/><path d="M0-35v26" stroke="#407365" stroke-width="2"/></g>
    <g id="house"><path d="M0 0v-30l24-16 24 16V0" fill="#fff" stroke="#25445b" stroke-width="2"/><path d="M-5-27 24-48l29 21" stroke="#087c73" stroke-width="6" fill="none"/><path d="M9-21h10v10H9zm20 2h10V0H29Z" fill="#214861"/></g></defs>
    <path d="M0 58Q40 20 130 40T300 42T510 45T740 32T900 32V68H0" fill="#d2e6df"/>
    <path d="M0 67H900V131H0Z" fill="#203e54"/><path d="M0 73H900M0 125H900" stroke="white" stroke-width="2"/><path d="M0 99H900" stroke="white" stroke-dasharray="23 18" stroke-width="2"/>
    <use href="#tree" x="40" y="66"/><use href="#tree" x="68" y="66"/><use href="#tree" x="248" y="66"/><use href="#tree" x="558" y="66"/><use href="#tree" x="710" y="66"/><use href="#tree" x="871" y="66"/>
    <use href="#house" x="586" y="65"/><use href="#house" x="647" y="65"/><use href="#house" x="790" y="65"/>
    <path d="M414 64V32" stroke="#28435a" stroke-width="3"/><path d="M414 11 396 42H432Z" stroke="#ab4825" stroke-width="4" fill="#fff"/><path d="M414 23v9m0 3v3" stroke="#183544" stroke-width="3"/>
    <g transform="translate(290 77)"><rect width="66" height="19" rx="7" fill="#f6fafc"/><path d="M14 2h33v15H14z" fill="#143247"/><path d="M21 1h18v17H21Z" fill="#c8e1e6"/><path d="M79 9H108m-8-8 8 8-8 8" fill="none" stroke="#73dfc9" stroke-width="3"/></g>{markers}</svg><div class="roadlabels">{labels}</div></div>"""


def landing():
    with st.container(key="hero"):
        html(
            """<section id="overview" class="intro"><div class="eyebrow">Rural road safety</div><h1>Safer Roads.<br><span>Smarter Decisions.</span></h1><p>Screen highway approaches to villages for safe slowing distances.</p></section>"""
        )
        button("Explore GramShield", "explore", "Workspace")
        html('<div class="artnote">Illustrative highway · synthetic</div>')


def workspace():
    with st.container(key="workgrid"):
        html(
            '<div class="workintro"><div class="eyebrow">GramShield 2.0</div><h1>Engineering workspace</h1><p>Explore mapped roads or run a safety study with synthetic sample data.</p></div>'
        )
        for i, (title, desc, views, glyph) in enumerate(MODULES):
            with st.container(key=f"tile{i}"):
                html(
                    f'<div class="modulebody">{icon(glyph)}<h2>{title}</h2><p>{desc}</p></div>'
                )
                st.button(
                    title,
                    key=f"card{i}",
                    on_click=go,
                    args=(views[0],),
                    width="stretch",
                )
    footer()
