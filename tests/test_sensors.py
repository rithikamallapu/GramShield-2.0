import pytest
from io import StringIO
from core.sensors import synthetic, behaviour, validate, capture, from_csv


def test_profiles():
    x = synthetic()
    y = behaviour(from_csv(StringIO(x.to_csv(index=False))), 30 / 3.6)
    for text in [
        "Failure",
        "Successful",
        "Sustained",
        "rebound",
        "Excessive",
        "Incomplete",
    ]:
        assert y.findings.str.contains(text).any()
    with pytest.raises(ConnectionError):
        capture("")
    toy = validate(x.assign(source="tabletop", scale="toy", unit="cm/s"))
    assert toy.mps.iloc[0] == 0.8


@pytest.mark.parametrize(
    "k,v",
    [
        ("speed", -1),
        ("speed", float("inf")),
        ("station_id", 4),
        ("timestamp", "bad"),
        ("unit", "mph"),
        ("quality", "observed"),
        ("source", "tabletop"),
    ],
)
def test_bad(k, v):
    with pytest.raises(ValueError):
        validate(synthetic().assign(**{k: v}))


def test_serial_adapter(monkeypatch):
    import sys, json, types, io

    record = dict(
        run_id="bench",
        station_id=1,
        timestamp="2026-01-01T00:00:00Z",
        speed=21,
        unit="cm/s",
        source="tabletop",
        scale="toy",
        quality="observed",
    )
    port = types.SimpleNamespace(device="test")
    serial = types.SimpleNamespace(
        Serial=lambda *args, **kw: io.BytesIO((json.dumps(record) + "\n").encode())
    )
    monkeypatch.setitem(sys.modules, "serial", serial)
    monkeypatch.setitem(
        sys.modules,
        "serial.tools.list_ports",
        types.SimpleNamespace(comports=lambda: [port]),
    )
    assert capture("test").mps.iloc[0] == pytest.approx(0.21)
    with pytest.raises(ConnectionError):
        capture("missing")
