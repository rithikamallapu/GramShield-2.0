"""Coverage for shared inputs, manual crossing dynamics and the phone relay."""

import pytest
from core import virtual, drive
import controller


def config(**changes):
    return dict(virtual.DEFAULTS, **changes)


@pytest.mark.parametrize("vehicle", list(virtual.VEHICLE_LABELS))
def test_class_and_weather(vehicle):
    dry, wet, fog, night = [
        virtual.plan(config(vehicle=vehicle, weather=w))[0] for w in virtual.SIGHT
    ]
    assert dry["vehicle"] == vehicle
    assert wet["braking"] < dry["braking"] == fog["braking"] == night["braking"]
    assert dry["sight_bound"] > night["sight_bound"] > fog["sight_bound"]
    assert not fog["recognised"]
    assert wet["needed"] > dry["needed"]


def test_all_controls_update_motion():
    partial = virtual.plan(config(driver=virtual.PARTIAL))[0]
    assert partial["speeds"] == pytest.approx([80, 55, 55])
    c = virtual.plan(
        config(warning=50, grade=-2, decel=1, speed=65, reaction=0.2, target=20)
    )[0]
    assert c["speeds"][1] == pytest.approx(
        virtual.entry_speed(65, 20, 50, 0.2, 1, True, -2)
    )
    assert virtual.plan(config(accel=0.1))[0]["speeds"][2] < 50
    with pytest.raises(ValueError, match="gradient"):
        virtual.plan(config(grade=-12, decel=0.4))
    with pytest.raises(ValueError):
        virtual.plan(config(warning=0))


def test_manual_pause_brake_resume_and_reset():
    r = drive.ready(config(speed=72, warning=100))
    drive.advance(r, 1, 0, "start")
    drive.advance(r, 1)
    assert r["records"][0]["speed"] == 72
    drive.advance(r, 1, 1, "pause")
    assert r["live"]["t"] == 2
    drive.advance(r, 1, -1, "start")
    assert r["live"]["v"] == 18
    for _ in range(15):
        drive.advance(r, 1, -1)
    assert r["live"]["v"] == 0 and r["live"]["x"] == 100
    assert [m["station_id"] for m in r["records"]] == [1, 2]
    for _ in range(22):
        drive.advance(r, 1, 1)
    assert r["live"]["stage"] == "Complete"
    assert r["result"]["rebounds"] == 1
    assert drive.advance(r, 0, 0, "reset")["records"] == []


def test_manual_crossings_independent_of_frame_rate():
    def play(dt):
        r = drive.ready(config(speed=60, count=2))
        drive.advance(r, 0, 0, "start")
        for _ in range(int(60 / dt)):
            drive.advance(r, dt, 1)
        return r

    r = play(0.5)
    assert play(0.02)["records"] == r["records"]
    assert [m["run_id"] for m in r["records"]] == ["V001"] * 3 + ["V002"] * 3
    assert r["result"]["summary"]["persistent"] == 2
    assert r["result"]["rebounds"] == 0
    assert r["result"]["complete"] == 2


def test_completed_denominators():
    cars = virtual.plan(config(count=2, driver=virtual.DRIVERS[1]))
    result = virtual.analyse([virtual.message(cars, i) for i in range(5)], 30)
    s = result["summary"]
    assert s["total"] == s["incomplete"] == s["persistent"] == s["excessive"] == 1
    assert s["means"] == pytest.approx(cars[0]["speeds"])
    assert s["measures"] and s["concerns"]
    assert not result["rebounds"]


def test_phone_heartbeat_release_and_isolation(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(controller, "monotonic", lambda: now[0])
    relay = controller.Relay()
    a, b = relay.create(), relay.create()
    assert relay.host(a, {}) == (False, 0, None)
    assert (
        relay.phone(a, "client", dict(pedal=-1, command="start"))["connection"]
        == "Connected"
    )
    assert relay.host(a, {"speed": 50}) == (True, -1, "start")
    assert relay.phone(a, "client")["speed"] == 50
    assert relay.phone(a, "other", dict(pedal=1))["connection"] != "Connected"
    assert relay.host(b, {}) == (False, 0, None)
    now[0] += 1
    assert relay.host(a, {}) == (True, 0, None)
    now[0] += 3
    assert relay.host(a, {}) == (False, 0, None)
    relay.close(a)
    assert relay.phone(a, "client")["connection"] != "Connected"


def test_screen_settings_reach_shared_run_and_invalidate_old_clock():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file("app.py", default_timeout=45).run()
    app.sidebar.radio[0].set_value("Speed Behaviour Analysis").run()
    assert not app.exception and not app.error
    first = app.session_state["sim_revision"]
    app.sidebar.selectbox(key="0_vehicle").set_value("tractor")
    app.sidebar.selectbox(key="0_weather").set_value("wet").run()
    cfg, mode = app.session_state["active_sim"]
    assert cfg["vehicle"] == "tractor" and cfg["decel"] == 0.6 and cfg["sight"] == 50
    assert cfg["accel"] == 0.4 and cfg["reaction"] == 3
    app.number_input(key="fleet").set_value(4)
    app.selectbox(key="driving").set_value(virtual.PARTIAL)
    for k, v in (
        ("target", 28.0),
        ("v", 46.0),
        ("Z01grade", -1.0),
        ("timetractor", 2.1),
        ("acceltractor", 0.5),
        ("atractorTrue", 0.9),
        ("Z01demo_warning200", 104.0),
    ):
        app.sidebar.number_input(key="0_" + k).set_value(v)
    app.run()
    cfg, mode = app.session_state["active_sim"]
    assert not app.exception and not app.error
    assert app.session_state["sim_revision"] != first
    assert (
        cfg["speed"],
        cfg["warning"],
        cfg["reaction"],
        cfg["decel"],
        cfg["accel"],
        cfg["grade"],
        cfg["target"],
    ) == (46, 104, 2.1, 0.9, 0.5, -1, 28)
    assert len(virtual.plan(cfg)) == 4 and cfg["driver"] == virtual.PARTIAL
    app.button(key="tab1").click().run()
    assert app.sidebar.number_input(key="0_v").value == 46
    app.button(key="monitor").click().run()
    assert app.session_state["active_sim"] == (cfg, mode)
