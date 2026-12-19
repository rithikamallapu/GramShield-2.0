from types import SimpleNamespace
from streamlit.testing.v1 import AppTest

import virtual_view


def test_late_ticks_and_commands_are_ignored(monkeypatch):
    state = dict(
        sim_revision="auto",
        virtual_run={},
        virtual_events=dict(revision="old", command="start", pedal=1),
    )
    monkeypatch.setattr(virtual_view, "st", SimpleNamespace(session_state=state))
    assert virtual_view.advance_manual({}, "old") is None
    virtual_view.manual_event("old")
    assert "manual_command" not in state and "local_pedal" not in state
    state.update(pairing="new", virtual_run={"live": {}}, sim_revision="new")
    assert virtual_view.advance_manual({}, "old") is None
    virtual_view.manual_event("old")
    assert "manual_command" not in state
    state.pop("pairing")
    assert virtual_view.advance_manual({}, "new") is None


def test_mode_switch_and_missing_pairing_recovery():
    app = AppTest.from_file("app.py", default_timeout=45).run()
    app.sidebar.radio[0].set_value("Speed Behaviour Analysis").run()
    for _ in range(2):
        app.radio(key="operation").set_value("Mobile Remote Control").run()
        assert not app.exception
        room = app.session_state["pairing"]
        del app.session_state["pairing"]
        app.run()
        assert not app.exception and app.session_state["pairing"] != room
        app.radio(key="operation").set_value("Automatic Simulation").run()
        assert not app.exception and "pairing" not in app.session_state
        assert app.session_state["virtual_run"] == {}


def test_mixed_driver_survives_mode_switch_and_panel_reload():
    from core.virtual import MIXED
    from virtual_view import process

    app = AppTest.from_file("app.py", default_timeout=45).run()
    app.sidebar.radio[0].set_value("Speed Behaviour Analysis").run()
    app.selectbox(key="driving").set_value(MIXED)
    app.number_input(key="fleet").set_value(3).run()
    for mode in ("Mobile Remote Control", "Automatic Simulation"):
        app.radio(key="operation").set_value(mode).run()
        assert not app.exception
        assert app.session_state["last_driver"] == MIXED
        assert app.session_state["last_count"] == 3
    config, _ = app.session_state["active_sim"]
    run = process({}, dict(action="start", config=config))
    run = process(run, dict(action="cross", token=run["token"], index=0))
    app.session_state["virtual_run"] = run
    app.button(key="retry_simulator").click().run()
    assert not app.exception
    assert app.session_state["virtual_run"]["records"] == run["records"]
    assert app.selectbox(key="driving").value == MIXED
    assert app.number_input(key="fleet").value == 3
