from core.simulation import run, simulate
from core.geo import zones
from core.audit import audit_zone
import pytest


def test_matched():
    g = zones()[0]
    m, e, x = run(dict(g, compliance=1), n=500)
    assert (e.fixed_300 <= e.fixed_100).all()
    assert "irc" not in set(m.policy)
    assert (
        m.set_index("policy").loc["gramshield", "distance_m"]
        == simulate(g, n=500, test_seed=51).distance_m.iloc[-1]
    )


def test_survey():
    z = zones()[2]
    s = dict(v_kmh=80, t_s=2.5, a_mps2=2, b_mps2=3.4)
    assert audit_zone(z, s)["deficit"] is None
    assert audit_zone(z, s)["survey_required"]
    assert simulate(z, n=20).iloc[-1].status == "survey required"
    assert audit_zone(zones()[3], s)["entry_kmh"] == 80
    assert audit_zone(zones()[0], dict(s, sign_distance_m=0))["no_remaining_distance"]
    with pytest.raises(ValueError):
        audit_zone(zones()[0], dict(s, sign_distance_m=None))


def test_fog():
    m, e, x = run(dict(zones()[0], visibility_m=20), n=200)
    assert (e.gramshield == x.v).all()
    assert m.iloc[-1].late_recognition_rate == 1
