"""Cross-view state, missing data, independent exports and regression checks."""

import io
from pathlib import Path
import json
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from core.geo import zones, read, check_range
from core.audit import audit_zone, corridor
from core.report import export_csv, export_html_report, export_site_card, prepare_card
from core.visibility import sign_recognised
from core.simulation import simulate
from core.physics import required_distance

SCENARIO = dict(
    vehicle="car",
    weather="dry",
    visibility_m=100,
    target_kmh=30,
    v_kmh=80,
    t_s=2.5,
    a_mps2=2,
    b_mps2=3.4,
    compliance=0.75,
    feasible_max_m=300,
    t_read_min_s=1.5,
)
OPTIONS = dict(requested_m=300, rumble_m=150, table_kmh=25, threshold=0.1)


def test_screening_state_and_reset():
    app = AppTest.from_file("app.py", default_timeout=45).run()
    assert app.title[0].value == "Corridor Overview"
    app.sidebar.selectbox[0].set_value(1).run()
    app.sidebar.number_input(key="0_Z02grade").set_value(-2.0).run()
    app.sidebar.number_input(key="0_Z02sign_distance_m").set_value(0.0).run()
    app.sidebar.number_input(key="0_target").set_value(26.0).run()
    for i in [1, 2, 3, 4, 0]:
        app.button(key="tab" + str(i)).click().run()
        assert not app.exception and not app.error
        assert app.sidebar.selectbox[0].value == 1
        assert app.sidebar.number_input(key="0_target").value == 26.0
        assert app.sidebar.number_input(key="0_Z02grade").value == -2.0
        if i == 2:
            assert (
                app.dataframe[0]
                .value.set_index("policy")
                .loc["recorded_sign", "distance_m"]
                == 0
            )
        if i == 4:
            assert app.dataframe[0].value.set_index("name").loc[
                "Synthetic Village B", "deficit"
            ] == pytest.approx(required_distance(80, 26, 2.5, 2, -2))
    app.sidebar.number_input(key="0_target").set_value(-1.0).run()
    assert app.error and not app.dataframe
    app.sidebar.button[0].click().run()
    assert not app.exception and not app.error
    assert app.sidebar.selectbox[0].value == 0
    assert app.sidebar.number_input(key="1_target").value == 30.0
    assert app.session_state["site_edits"] == {"Z01": {}}


def test_export_parity(tmp_path):
    rows = zones()
    df = corridor(rows, SCENARIO, 500)
    frame = pd.read_csv(io.BytesIO(export_csv(df, SCENARIO, "synthetic")))
    pd.testing.assert_frame_equal(
        frame[["D_req", "D_available", "deficit", "p_exceed"]],
        df[["D_req", "D_available", "deficit", "p_exceed"]].reset_index(drop=True),
    )
    assert (
        frame.loc[frame.zone_id == "Z03", "survey_status"].item() == "survey required"
    )
    html = export_html_report(df, SCENARIO, "synthetic")
    for value in [
        "61.651",
        "survey required",
        "synthetic",
        "assumed",
        "IRC baseline not loaded",
        "42 / 43",
    ]:
        assert value in html
    for row in rows:
        result = df[df.zone_id == row["zone_id"]].iloc[0].to_dict()
        card = export_site_card(prepare_card(row, result, SCENARIO, 500, OPTIONS))
        assert row["name"] in card and "synthetic" in card and "assumed" in card
        assert "@page" in card and "http://" not in card
        if row["zone_id"] == "Z03":
            assert "survey required" in card.lower() and "distance unknown" in card
        if row["zone_id"] == "Z01":
            assert "61.65" in card


@pytest.mark.parametrize("field", ["sign_legibility_m", "occlusion_m"])
def test_incomplete_ranges(field):
    z = dict(zones()[0], **{field: None})
    a = audit_zone(z, SCENARIO)
    assert a["survey_required"] and a["recognised"] is None and a["entry_kmh"] is None
    assert simulate(z, ["recorded_sign"], n=200).status.item() == "survey required"
    with pytest.raises(ValueError):
        audit_zone(dict(z, **{field: 0}), SCENARIO)
    with pytest.raises(ValueError):
        sign_recognised(80, None, 100, -1)


@pytest.mark.parametrize("bad", [float("inf"), float("nan"), None, -1, "bad"])
def test_invalid_input(bad):
    with pytest.raises(ValueError, match="Target"):
        check_range("Target", bad, 1, 100)


def test_offline_boundaries():
    assert read("irc_baseline")["loaded"] is False
    for p in Path("core").glob("*.py"):
        assert "import streamlit" not in p.read_text()
    assert "pyserial" not in Path("requirements.txt").read_text().lower()
    assert simulate(zones()[0], n=500, design_seed=42, test_seed=43).to_csv(
        index=False
    ) == simulate(zones()[0], n=500).to_csv(index=False)
