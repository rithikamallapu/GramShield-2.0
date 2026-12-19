from core.geo import zones
from core.countermeasures import evaluate_countermeasures as evaluate
from core.sensitivity import tornado, RANGES, REFERENCE, rank_correlation
from core.audit import audit_zone
from core.report import export_site_card
import pandas as pd


def test_options():
    rows = evaluate(zones()[-1], dict(requested_m=400, n_per_group=500))
    assert len(rows) == 4
    assert next(r for r in rows if r["name"] == "shift_sign")["params"]["capped"]
    assert rows[-1]["warning"]
    assert evaluate(zones()[2], {}) == []
    assert tornado(REFERENCE, RANGES).swing.min() > 0
    assert rank_correlation(pd.DataFrame({"x": [1, 2], "y": [2, 1]}), "y").x == -1


def test_card():
    z = zones()[2]
    a = audit_zone(z, dict(v_kmh=80, t_s=2.5, a_mps2=2, b_mps2=3.4))
    assert "Survey required" in export_site_card(dict(z, **a), "te")
