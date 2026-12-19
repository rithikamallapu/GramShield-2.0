import pytest
from core.severity import severity_index as si


def test_si():
    for v, n, y in [(64, 4, 20.71), (64, 2, 4.55), (80, 4, 50.57)]:
        assert si(v, 30, n) == pytest.approx(y, abs=0.01)
    with pytest.raises(ValueError):
        si(30, 0)
