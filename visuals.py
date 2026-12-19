"""Presentation only. All plotted engineering quantities come from core or observations."""

from base64 import b64encode
from html import escape
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.physics import entry_speed

NAVY = "#153754"
TEAL = "#00776e"
RUST = "#b52f2f"
SLATE = "#52697d"
COLORS = [TEAL, "#355f97", "#886538", "#795c92", RUST, "#507c48", NAVY]
GLYPHS = [
    "M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16M15 5v16",
    "M3 6h4m4 0h10M3 12h10m4 0h4M3 18h3m4 0h11M7 4h4v4H7zM13 10h4v4h-4zM6 16h4v4H6z",
    "M2 18a10 10 0 1 1 20 0H2z M12 15l5-6M5 13h2M12 6v2",
    "M3 3v18h18M7 15V9m5 6V5m5 10v-4",
    "M12 2l9 4v6q0 6-9 10-9-4-9-10V6z M8 12l3 3 5-6",
    "M9 9a4 4 0 0 0 0 6M15 9a4 4 0 0 1 0 6M6 5a9 9 0 0 0 0 14M18 5a9 9 0 0 1 0 14M12 11v2",
    "M5 3h10l4 4v14H5zM14 3v5h5M9 12h6M9 16h6",
]


def uri(svg):
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()


def style():
    css = Path(__file__).with_name("console.css").read_text()
    for i, path in enumerate([GLYPHS[j] for j in (0, 1, 3, 4, 6, 2, 5)], 1):
        icon = uri(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{path}" stroke="black" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
        )
        css += f'[data-testid=stSidebar] [role=radiogroup] label:nth-of-type({i}){{--glyph:url("{icon}")}}'
    st.markdown("<style>" + css + "</style>", unsafe_allow_html=True)


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def brand():
    html(
        """<div class="brand"><svg width="33" height="36" viewBox="0 0 34 38" aria-hidden="true"><path d="M17 1L32 6V18Q32 29 17 37Q2 29 2 18V6Z" fill="#48cfbb"/><path d="M14 8H20L26 27L17 33L8 27Z" fill="#102940"/><path d="M17 10V14M17 17V22M17 25V30" stroke="white" stroke-width="2"/></svg>GramShield <small>2.0</small></div><div class="group">Workspace</div>"""
    )


def panel(title, detail=""):
    html(
        f'<div class="panelHead"><strong>{escape(title)}</strong><span>{escape(detail)}</span></div>'
    )


def metrics(*items):
    cells = []
    for label, val in items:
        number, _, unit = str(val).partition(" ")
        issue = (
            "issue"
            if "deficit" in label.lower() and number not in ("0.00", "—")
            else ""
        )
        cells.append(
            f'<div class="stat {issue}"><span>{escape(label)}</span><b>{escape(number)} <small>{escape(unit)}</small></b></div>'
        )
    html(
        f'<div class="stats" style="--count:{len(items)}">' + "".join(cells) + "</div>"
    )


def chart(fig, h=305, *, legend_above=False):
    fig.update_layout(
        height=h,
        margin=dict(l=46, r=22, t=20, b=48),
        paper_bgcolor="white",
        plot_bgcolor="white",
        colorway=COLORS,
        font=dict(family="Arial, sans-serif", size=12, color=NAVY),
        legend=(
            dict(orientation="h", y=1.03, yanchor="bottom", x=0, font_size=11)
            if legend_above
            else dict(orientation="h", y=-0.25)
        ),
        hoverlabel=dict(bgcolor=NAVY, font_color="white"),
    )
    fig.update_xaxes(automargin=True, gridcolor="#e4ebf0", zerolinecolor="#bcccd8")
    fig.update_yaxes(automargin=True, gridcolor="#e4ebf0", zerolinecolor="#bcccd8")
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displaylogo": False, "displayModeBar": False},
        theme=None,
    )


def table(df):
    labels = {
        "zone_id": "Zone",
        "name": "Site",
        "sign_status": "Sign status",
        "entry_chainage_m": "Chainage (m)",
        "sign_distance_m": "Warning (m)",
        "gradient_pct": "Grade (%)",
        "deficit": "Deficit (m)",
        "p_exceed": "Exceedance",
        "entry_kmh": "Entry (km/h)",
        "run_id": "Run",
        "station_id": "Station",
        "timestamp": "Time (UTC)",
        "mps": "Speed (m/s)",
        "SI_4": "SI · n = 4",
    }
    df = df.copy()
    if "flags" in df:
        df["flags"] = df["flags"].map(
            lambda flags: (
                ", ".join(f.replace("_", " ") for f in flags)
                if isinstance(flags, list)
                else flags
            )
        )
    if "sign_status" in df:
        df["sign_status"] = df["sign_status"].replace(
            {
                "confirmed_absent": "confirmed absent",
                "unknown": "unknown · survey required",
            }
        )
    config = {}
    for k in df:
        name = labels.get(k, k.replace("_", " ").capitalize())
        if pd.api.types.is_float_dtype(df[k]):
            config[k] = st.column_config.NumberColumn(
                name,
                format=(
                    "percent"
                    if k.startswith("p_")
                    else "%.0f" if k in ("exposure_tier", "priority") else "%.2f"
                ),
            )
        else:
            config[k] = name
    st.dataframe(
        df, hide_index=True, width="stretch", column_config=config, row_height=33
    )


def context_layer(rows, bounds):
    """Schematic land parcels and settlement symbols. Never analytical inputs."""
    west, east, south, north = bounds
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="390" viewBox="0 0 1200 390" preserveAspectRatio="none"><rect width="100%" height="100%" fill="#eaf0e7"/>'
    ]
    rng = np.random.default_rng(42)
    svg.append('<g transform="rotate(-14 600 195)" stroke="#f8faf4" stroke-width="2">')
    for y in range(-200, 610, 55):
        x = -150
        while x < 1350:
            width = int(rng.integers(40, 160))
            color = rng.choice(
                ["#dfe9de", "#e5ecdb", "#e5ece2", "#edeeda", "#d5e4d7", "#e9eee7"]
            )
            svg.append(
                f'<rect x="{x}" y="{y}" width="{width}" height="55" fill="{color}"/>'
            )
            x += width
    svg.append(
        '</g><g fill="#bddac6" opacity=".78"><path d="M0 0H350L319 60L276 57L211 125L146 117L110 169L0 150Z"/><path d="M937 390L983 329L1012 333L1080 235L1200 220V390Z"/></g>'
    )
    svg.append(
        '<path d="M740 -10 Q730 60 658 88 T608 193 T553 290 T500 410" fill="none" stroke="#a5ceda" stroke-width="12"/>'
    )
    for r in rows:
        x = 1200 * (r["lon"] - west) / (east - west)
        y = 390 * (north - r["lat"]) / (north - south)
        svg.append(
            f'<g transform="translate({x} {y}) rotate({rng.integers(-38,38)})"><path d="M-112 -280L0 -75V44L95 250M-98 27L86 -30" stroke="#fff" stroke-width="5" fill="none"/>'
        )
        for _ in range(45):
            u, w = rng.normal(0, [32, 23])
            svg.append(
                f'<rect x="{u:.2f}" y="{w:.2f}" width="{rng.integers(5,14)}" height="6" rx=".5" fill="#bdc8c6" stroke="#f2f4f0"/>'
            )
        svg.append("</g>")
    return uri("".join(svg) + "</svg>")


def route_map(rows, z, points):
    x, y = zip(*points)
    west, east = min(x) - 0.004, max(x) + 0.004
    south, north = min(y) - 0.015, max(y) + 0.015
    fig = go.Figure()
    fig.add_layout_image(
        dict(
            source=context_layer(rows, (west, east, south, north)),
            xref="x",
            yref="y",
            x=west,
            y=north,
            sizex=east - west,
            sizey=north - south,
            sizing="stretch",
            layer="below",
        )
    )
    # The crosshair and sight ring denote focus only, never a measured buffer.
    fig.add_shape(
        type="line",
        x0=z["lon"],
        x1=z["lon"],
        y0=0,
        y1=1,
        yref="paper",
        layer="between",
        line=dict(color="rgba(25,82,56,.48)", dash="dot", width=1),
    )
    fig.add_shape(
        type="circle",
        xref="x",
        yref="y",
        layer="between",
        xsizemode="pixel",
        ysizemode="pixel",
        xanchor=z["lon"],
        yanchor=z["lat"],
        x0=-22,
        x1=22,
        y0=-22,
        y1=22,
        fillcolor="rgba(23,115,70,.17)",
        line=dict(color="#19734b", width=1.5),
    )
    for stroke, width in [("white", 11), ("#204438", 7), ("#f6cd73", 2)]:
        fig.add_scatter(
            x=x,
            y=y,
            mode="lines",
            line=dict(color=stroke, width=width),
            hoverinfo="skip",
        )
    for i, r in enumerate(rows):
        active = r["zone_id"] == z["zone_id"]
        xpos, ypos = r["lon"], r["lat"]
        label = r["zone_id"]
        fig.add_scatter(
            x=[xpos],
            y=[ypos],
            mode="markers",
            customdata=[label],
            marker=dict(
                size=24 if active else 17,
                color="#0d5838" if active else "white",
                line=dict(color="white" if active else "#1a6344", width=3),
            ),
            hovertemplate=f"<b>{r['name']}</b><br>{r['entry_chainage_m']/1000:.2f} km · {r['direction']}<br>{r['sign_status'].replace('_',' ')} · {r['quality']}<br>%{{lat}}".replace(
                "%{lat}", "%{y:.4f}° N · %{x:.4f}° E<extra></extra>"
            ),
        )
        fig.add_annotation(
            x=xpos,
            y=ypos,
            text=f"<b>{label}</b><br>{r['entry_chainage_m']/1000:.2f} km",
            bgcolor="#10472f" if active else "white",
            borderpad=5,
            bordercolor="#afc3ca",
            font=dict(color="white" if active else "#183d30", size=12),
            showarrow=False,
            yshift=51 if i in [0, 2, 3] else -51,
        )
    fig.add_annotation(
        x=0.022,
        y=0.97,
        xref="paper",
        yref="paper",
        text="<b>N</b><br>▲",
        showarrow=False,
        font=dict(color=NAVY, size=15),
    )
    fig.update_layout(
        height=380,
        font=dict(family="Arial, sans-serif"),
        margin=dict(l=0, r=0, t=0, b=0),
        showlegend=False,
        plot_bgcolor="#e5ede8",
        dragmode="pan",
        hovermode="closest",
        clickmode="event+select",
        xaxis=dict(visible=False, range=[west, east]),
        yaxis=dict(visible=False, range=[south, north]),
        hoverlabel=dict(bgcolor=NAVY, font_color="white"),
    )

    def select_zone():
        points = st.session_state["corridor_map"].selection.points
        if points:
            code = points[-1].get("customdata")
            for i, row in enumerate(rows):
                if row["zone_id"] == code:
                    st.session_state.zone_index = i

    st.plotly_chart(
        fig,
        key="corridor_map",
        on_select=select_zone,
        selection_mode="points",
        theme=None,
        width="stretch",
        config={
            "displaylogo": False,
            "modeBarButtons": [["zoomIn2d", "zoomOut2d", "resetScale2d"]],
            "displayModeBar": True,
            "scrollZoom": False,
        },
    )


def alignment(r, lab, profile=True, readings=None):
    """The sign is the distance origin. Do not draw a fictitious sign or braking path."""
    d, need = r["D_available"], r["D_req"]
    v, t, a, grade = [lab[k] for k in ("v_kmh", "t_s", "a_mps2", "gradient_pct")]
    u = r["scenario_target"]
    panel(
        "Approach alignment",
        f"{v:.1f} km/h on approach",
    )
    if d is None:
        html(
            """<svg viewBox="0 0 640 122" role="img" aria-label="Village boundary, no known warning location"><path d="M0 48H640V106H0Z" fill="#40576b"/><path d="M0 77H640" stroke="white" stroke-width="2" stroke-dasharray="20 12"/><path d="M490 30V118" stroke="#09897b" stroke-width="6"/><g fill="#17354a" font-size="16"><text x="10" y="30">Highway approach</text><text x="502" y="30">Village entry</text></g></svg>"""
        )
        st.caption(
            "Survey required to locate the sign on the alignment."
            if r["survey_required"]
            else "No advance sign is present. There is no warning origin to plot."
        )
        return
    reaction = v * t / 3.6 if v > u else 0
    span = max(need or 0, d, 1)

    def pos(m):
        return 104 + 646 * m / span

    gate = pos(d)
    svg = [
        '<div class="diagram"><svg viewBox="0 0 860 222" role="img" aria-label="Approach distance from warning to village, with required reaction and braking lengths" xmlns="http://www.w3.org/2000/svg" font-family="Arial,sans-serif" font-size="14">',
        '<rect x="0" y="66" width="860" height="60" fill="#43576a"/><path d="M0 71H860M0 121H860" stroke="white" stroke-width="2"/><path d="M0 96H860" stroke="#f4f7f9" stroke-width="2" stroke-dasharray="22 14"/>',
        '<path d="M104 35V131" stroke="#627585" stroke-width="2"/><path d="M104 15L87 46H121Z" fill="#fff" stroke="#bc4d24" stroke-width="4"/><text x="104" y="41" text-anchor="middle" font-weight="bold">!</text><text x="78" y="34" text-anchor="end">Sign</text>',
    ]
    vehicle = lab["vehicle"]
    if vehicle in ("truck_loaded", "bus"):
        car = '<rect x="7" y="1" width="52" height="18" fill="#c0dadc"/><rect x="61" y="3" width="20" height="16" fill="#45cebe"/><path d="M66 6H77V13H66Z" fill="#12304a"/>'
    elif vehicle == "two_wheeler":
        car = '<path d="M36 17L49 6L60 17L56 4" fill="none" stroke="#60ddce" stroke-width="3"/><circle cx="46" cy="3" r="4" fill="white"/>'
    else:
        car = '<path d="M17 19V9L29 7L38 0H59L68 8L80 11V19Z" fill="#54d7c1"/><path d="M35 8L41 3H57L64 8Z" fill="#18344d"/>'
    wx, wy = (
        (36, 60)
        if vehicle == "two_wheeler"
        else (23, 69) if vehicle in ("truck_loaded", "bus") else (30, 66)
    )
    svg.append(
        f'<g transform="translate(10 75)">{car}<circle cx="{wx}" cy="19" r="5" fill="#102940" stroke="white"/><circle cx="{wy}" cy="19" r="5" fill="#102940" stroke="white"/></g>'
    )
    svg.append(
        f'<g transform="translate({gate} 0)"><path d="M0 43V204" stroke="#102940" stroke-dasharray="4 3" stroke-width="2"/><rect x="0" y="67" width="8" height="58" fill="white" opacity=".9"/><path d="M14 60V39L30 28L46 39V60ZM53 60V43L65 34L77 43V60Z" fill="#c1d7d7" stroke="#28546a" stroke-width="2"/><text x="11" y="19" fill="{NAVY}" font-weight="bold">Village entry</text></g>'
    )

    compact = (
        "".join(svg)
        .replace("0 0 860 222", "0 0 860 129")
        .replace('class="diagram"', 'class="roadMini"')
        .replace('font-size="14"', 'font-size="31"')
        .replace(">Village entry<", ">Entry<")
    )
    compact += "</svg>"

    def bar(start, end, y, color):
        svg.append(
            f'<rect x="{pos(start)}" y="{y}" width="{pos(end)-pos(start)}" height="12" fill="{color}"/>'
        )

    bar(0, d, 139, TEAL)
    if need is not None:
        bar(0, min(reaction, need), 165, "#8da3b8")
        bar(min(reaction, need), need, 165, NAVY)
        if need > d:
            bar(d, need, 191, RUST)
    for i, name in enumerate(["Available", "Required", "Deficit"]):
        svg.append(
            f'<text x="92" y="{150+i*26}" text-anchor="end" fill="{NAVY}">{name}</text>'
        )
    svg.append("</svg></div>")
    for label, start, end, color in (
        ("Available", 0, d, TEAL),
        ("Required", 0, need, NAVY),
        ("Deficit", d, need, RUST),
    ):
        if end is None or (label == "Deficit" and end <= start):
            continue
        compact += f'<div><span>{label}</span><i style="margin-left:{start/span:.3%};width:{(end-start)/span:.3%};background:{color}"></i></div>'
    html("".join(svg) + compact + "</div>")
    if need is not None:
        st.caption(
            f"Reaction {min(need,reaction):.1f} m + braking {max(0,need-reaction):.1f} m."
            + (" Red indicates a shortfall." if need > d else "")
        )
    if profile:
        approach_profile(r, lab, readings)


def approach_profile(r, lab, readings=None):
    d = r["D_available"]
    v, t, a, grade = [lab[k] for k in ("v_kmh", "t_s", "a_mps2", "gradient_pct")]
    u = r["scenario_target"]
    if d is not None and d > 0 and r["recognised"] is not None:
        panel("Speed profile", f"Model target {u:.1f} km/h")
        distance = np.linspace(0, d, 180)
        speed = entry_speed(v, u, distance, t, a, r["recognised"], grade)
        fig = go.Figure()
        fig.add_scatter(
            x=distance,
            y=speed,
            name="Model",
            line=dict(color=TEAL, width=3),
            hovertemplate="%{x:.1f} m · %{y:.1f} km/h<extra></extra>",
        )
        fig.add_hline(
            y=u,
            line_dash="dot",
            line_color=SLATE,
            annotation_text="Target",
            annotation_position="bottom left",
        )
        fig.add_scatter(
            x=[d],
            y=[r["entry_kmh"]],
            mode="markers",
            name="Model entry",
            showlegend=False,
            marker=dict(size=10, color=RUST if r["entry_kmh"] > u else NAVY),
        )
        if readings:
            speeds = [
                readings[k] for k in ("approach_kmh", "entrance_kmh", "inside_kmh")
            ]
            fig.add_scatter(
                x=[0, d, d + 120],
                y=speeds,
                name="Virtual drive",
                mode="markers+lines",
                line=dict(dash="dot", color="#b45420"),
                marker=dict(size=10, symbol="diamond"),
                hovertemplate="%{x:.1f} m · %{y:.1f} km/h<extra>Virtual sensor</extra>",
            )
        fig.update_layout(
            showlegend=bool(readings),
            xaxis_title="Distance from warning (m)",
            yaxis_title="Speed (km/h)",
            yaxis_rangemode="tozero",
        )
        chart(fig, 248 if readings else 213, legend_above=True)


STATIONS = ["Highway approach", "Village entrance", "Inside village"]


def station_panel(data=None, factor=1, unit="km/h"):
    cards = []
    for station, name in enumerate(STATIONS, 1):
        batch = (
            data[data.station_id == station].sort_values("timestamp")
            if data is not None
            else pd.DataFrame()
        )
        latest = batch.iloc[-1] if len(batch) else None
        state = "No readings" if latest is None else f"{len(batch)} readings"
        value = (
            "—" if latest is None else f"{latest.mps*factor:.1f} <small>{unit}</small>"
        )
        stamp = (
            "Awaiting data"
            if latest is None
            else f"{escape(latest.run_id)} · {latest.timestamp:%H:%M:%S} UTC · {escape(latest.quality)}"
        )
        cards.append(
            f'<div class="station {"idle" if latest is None else ""}"><div class="panelHead"><span class="overline">ST {station:02}</span>{state}</div><h4>{name}</h4><b>{value}</b><time>{stamp}</time></div>'
        )
    html('<div class="stations" style="--count:3">' + "".join(cards) + "</div>")
    if data is None:
        return
    with st.expander("Reading timeline and raw log · up to 100 points per series"):
        fig = go.Figure()
        for station, name in enumerate(STATIONS, 1):
            seq = data[data.station_id == station].sort_values("timestamp").tail(100)
            fig.add_scatter(
                x=seq.timestamp,
                y=seq.mps * factor,
                customdata=seq.run_id,
                name=name,
                mode="markers",
                marker=dict(
                    size=8,
                    symbol=["circle", "square", "diamond"][station - 1],
                    color=COLORS[station - 1],
                ),
                hovertemplate="%{customdata} · %{x|%H:%M:%S}<br>%{y:.2f} "
                + unit
                + "<extra>"
                + name
                + "</extra>",
            )
        fig.update_layout(
            xaxis_title="Reading time (UTC)", yaxis_title=unit, yaxis_rangemode="tozero"
        )
        chart(fig, 300)
        panel("Reading log", "Newest first · raw units retained")
        table(
            data.sort_values("timestamp", ascending=False)[
                [
                    "timestamp",
                    "station_id",
                    "run_id",
                    "speed",
                    "unit",
                    "quality",
                    "source",
                    "scale",
                    "mps",
                ]
            ]
        )


def profiles(out, ids, unit, threshold):
    shown = out[out.run_id.isin(ids)]
    rebound = shown.findings.str.contains("Speed rebound")
    panel(
        "Vehicle speed profiles",
        f"{int(rebound.sum())} rebound flags in {len(shown)} selected runs",
    )
    if shown.empty:
        st.caption("Select a run to display its profile.")
        return
    fig = go.Figure()
    for i, (_, row) in enumerate(shown.iterrows()):
        fig.add_scatter(
            x=[1, 2, 3],
            y=[row.approach, row.entrance, row.inside],
            mode="lines+markers",
            name=row.run_id,
            line=dict(color=COLORS[i % len(COLORS)], width=2),
            marker_size=8,
            hovertemplate="%{y:.2f} " + unit + "<extra>" + row.run_id + "</extra>",
        )
    for i, (_, row) in enumerate(shown[rebound].iterrows()):
        fig.add_scatter(
            x=[2, 3],
            y=[row.entrance, row.inside],
            name="Rebound",
            legendgroup="rebound",
            showlegend=i == 0,
            line=dict(color=RUST, width=4, dash="dash"),
            mode="lines+markers",
            marker_symbol="diamond",
            hovertemplate=f"{row.run_id} · +{row.inside-row.entrance:.1f} {unit}<extra>Rebound</extra>",
        )
    fig.add_hline(
        y=threshold,
        line_color=SLATE,
        line_dash="dot",
        annotation_text="Limit + tolerance",
        annotation_position="bottom left",
    )
    fig.update_layout(
        xaxis=dict(
            tickvals=[1, 2, 3],
            ticktext=["Approach", "Entrance", "Inside"],
            range=[0.84, 3.15],
        ),
        yaxis_title=unit,
        yaxis_rangemode="tozero",
        hovermode="x unified",
    )
    chart(fig, 340)
    table(
        out.rename(
            columns={
                k: f"{k.title()} ({unit})" for k in ["approach", "entrance", "inside"]
            }
        )
    )
