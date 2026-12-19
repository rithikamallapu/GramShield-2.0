import pytest
from core.simulation import run
from core.geo import zones
from core.sensors import synthetic, validate
from core.audit import audit_zone


def test_no_response():
    m, e, _ = run(dict(zones()[0], compliance=0), n=100)
    assert e.eq(e.no_warning, axis=0).all().all()


def test_infeasible():
    m, e, x = run(
        dict(zones()[0], vehicle="tractor", gradient_pct=-12, weather="wet"), n=100
    )
    assert m.infeasible_rate.min() == 1
    assert (e.gramshield == x.v).all()


def test_unknown_reading():
    g = dict(
        zones()[0], sign_legibility_m=None, v_kmh=80, t_s=2.5, a_mps2=2, b_mps2=3.4
    )
    assert audit_zone(g, {})["entry_kmh"] is None


def test_order():
    x = synthetic()
    x.loc[0, "timestamp"] = x.loc[1, "timestamp"]
    with pytest.raises(ValueError):
        validate(x)


def test_irc_lookup(monkeypatch):
    from core import simulation

    monkeypatch.setattr(
        simulation,
        "read",
        lambda name: dict(
            loaded=True,
            edition="test",
            clause="fixture only",
            distance_by_speed_kmh={"80": 123},
        ),
    )
    m, _, _ = run(zones()[0], n=10)
    assert m.set_index("policy").loc["irc", "distance_m"] == 123
