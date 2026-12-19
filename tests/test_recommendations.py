from core.audit import audit_zone
from core.drive_review import model_inputs
from core.virtual import DEFAULTS, settings
from core.recommendations import treatments


def screen(rows=(), **changes):
    site = dict(
        model_inputs(settings(dict(DEFAULTS, vehicle="bus")), 80, 2.5), name="Demo"
    )
    site.update(changes)
    return treatments(site, audit_zone(site, {}), rows)


def test_night_and_signs():
    assert not screen()
    assert screen(weather="night", visibility_m=50)[0][0] == "Improve night visibility"
    assert screen(weather="night", visibility_m=50)[0][1].find("197.0 m") >= 0
    for status in ["unknown", "confirmed_absent"]:
        assert (
            screen(
                sign_status=status,
                sign_distance_m=None,
                sign_legibility_m=None,
                occlusion_m=None,
            )[0][0]
            == "Survey the sign"
        )
    options = screen(sign_distance_m=100, target_kmh=35)
    assert len(options) == 2 and "35 km/h" in options[1][1]


def test_pending_compliant_and_batch():
    row = dict(
        run_id="V001",
        approach_kmh=80,
        entrance_kmh=None,
        target_kmh=30,
        model_required_m=197,
        model_deficit_m=0,
        complete=False,
    )
    assert not screen([row])
    row.update(
        complete=True, entrance_kmh=30, compliant=True, rebound=False, sustained=True
    )
    assert not screen([row])
    rebound = dict(row, rebound=True, sustained=False, inside_change_kmh=20)
    assert len(screen([rebound])) == 2
    batch = screen([rebound, dict(row, run_id="V002")])
    assert len(batch) == 2 and "V001" in batch[0][1] and "20.0 km/h" in batch[0][1]
