import io
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from core import drive_review, drive, virtual
from core.simulation import run
from core.audit import audit_zone
from core.geo import zones
from core.countermeasures import evaluate_countermeasures
from core.report import export_csv, export_html_report
from virtual_view import process


def automatic(n=3, **options):
    state = process(
        {}, {"action": "start", "config": dict(virtual.DEFAULTS, **options)}
    )
    for i in range(n):
        state = process(state, dict(action="cross", token=state["token"], index=i))
        drive_review.update(state)
    return state


def test_reading_not_initial_setting_is_model_input():
    state = drive.ready(virtual.DEFAULTS)
    assert drive_review.update(state) is None
    drive.advance(state, 1, 1, "start")
    drive.advance(state, 1, 1)
    evidence = drive_review.update(state)
    cfg = evidence["inputs"]
    v = state["records"][0]["speed"]
    assert cfg["v_kmh"] == v > 80
    row = evidence["rows"][0]
    assert row["model_required_m"] == pytest.approx(
        virtual.required_distance(v, 30, 2.5, 2)
    )
    assert row["entrance_kmh"] is row["rebound"] is row["compliant"] is None
    m, entries, x = run(cfg, n=500)
    assert (x.v == v).all() and x.a.nunique() > 1
    assert (entries.no_warning == v).all()
    assert m.set_index("policy").loc["recorded_sign", "distance_m"] == 200
    assert evaluate_countermeasures(cfg, dict(n_per_group=500))
    assert drive_review.update(drive.advance(state, 0, command="reset")) is None


def test_same_approach_distinct_driving_and_recommendations():
    responsible, fast, rebound = [
        automatic(driver=name)["review"]["rows"][0] for name in virtual.DRIVERS
    ]
    assert (
        responsible["model_entry_kmh"]
        == fast["model_entry_kmh"]
        == rebound["model_entry_kmh"]
        == 30
    )
    assert responsible["sustained"] and "Both village readings" in responsible["review"]
    assert fast["persistent"] and fast["entry_minus_model_kmh"] == 50
    assert not fast["rebound"] and "entire approach" in fast["review"]
    assert rebound["rebound"] and "Speed rose 20.0" in rebound["review"]
    assert rebound["inside_change_kmh"] == 20 and rebound["complete"]
    partial = automatic(2)["review"]["rows"][0]
    assert partial["inside_kmh"] is None and "Awaiting" in partial["review"]
    assert partial["rebound"] is None and partial["station_3_utc"] is None


def test_batch_isolation_and_provenance():
    state = automatic(4, count=2, weather="Wet", warning=100, grade=-2)
    evidence = state["review"]
    first, second = evidence["rows"]
    assert first["complete"] and not second["complete"]
    assert second["entrance_kmh"] is second["inside_kmh"] is None
    assert second["model_deficit_m"] > 0 and "more warning" in second["review"]
    assert evidence["inputs"]["v_kmh"] == second["approach_kmh"]
    assert second["reaction_s"] == state["cars"][1]["reaction"]
    assert evidence["complete"] == 1 and evidence["readings"] == 4
    assert audit_zone(evidence["inputs"], {})["D_req"] == second["model_required_m"]
    state["records"][0]["source"] = "road"
    with pytest.raises(ValueError):
        drive_review.review(state)


def test_linked_export_keeps_inventory_separate():
    evidence = automatic()["review"]
    meta = dict(drive_review=evidence)
    data = export_csv(evidence["rows"], meta, "synthetic")
    frame = pd.read_csv(io.BytesIO(data))
    assert frame.iloc[0].inside_kmh == 50 and frame.iloc[0].source == "synthetic"
    report = export_html_report([], meta, "synthetic")
    assert "Speed rose 20.0" in report and "synthetic drive" in report
    assert zones()[0]["sign_distance_m"] == 100
    assert zones()[2]["sign_status"] == "unknown"


def test_automatic_link_tabs_and_zone_invalidation():
    app = AppTest.from_file("app.py", default_timeout=45).run()
    app.sidebar.radio[0].set_value("Speed Behaviour Analysis").run()
    app.session_state["virtual_run"] = automatic()
    for key in ["tab1", "tab2", "tab3", "tab4"]:
        app.button(key=key).click().run()
        assert not app.exception and not app.error
        assert any("Speed rose 20.0" in node.value for node in app.markdown)
    app.button(key="tab1").click().run()
    app.toggle(key="link_widget").set_value(False).run()
    assert not any("Speed rose" in node.value for node in app.markdown)
    assert app.session_state["site_edits"] == {"Z01": {}}
    app.sidebar.selectbox[0].set_value(2).run()
    assert "virtual_run" not in app.session_state
    assert not app.exception and any("survey required" in w.value for w in app.warning)


def test_stopped_approach_and_pending_readings():
    evidence = automatic(1)["review"]
    report = export_html_report([], dict(drive_review=evidence), "synthetic")
    assert report.count(">Pending<") == 2
    m, entries, x = run(dict(evidence["inputs"], fixed_approach_kmh=0), n=100)
    assert (x.v == 0).all() and (entries == 0).all().all()
    assert m.mean_lead_s.isna().all()


def test_station_three_notices():
    assert automatic(2)["review"]["notice"] is None
    safe, fast, rebound = [
        automatic(driver=d)["review"]["notice"] for d in virtual.DRIVERS
    ]
    assert not safe["warning"]
    assert fast["warning"] and "all three" in fast["title"]
    assert rebound["warning"] and "rebound" in rebound["title"]
    assert "20.0 km/h" in rebound["message"]
    assert automatic(4, count=2)["review"]["notice"]["label"].startswith("V001")
    row = automatic()["review"]["rows"][0]
    entry = dict(row, entrance_kmh=55, inside_kmh=30, rebound=False, compliant=False)
    assert "entry above" in drive_review.crossing_notice([entry], 1)["title"]
