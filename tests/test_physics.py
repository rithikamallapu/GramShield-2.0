import pytest
import numpy as np
from core.physics import required_distance as d, entry_speed as e, required_decel as a


@pytest.mark.parametrize(
    "v,b,g,want",
    [
        (80, 2, 0, 161.65),
        (80, 1.2, 0, 232.38),
        (100, 2, 0, 244.98),
        (100, 1.2, 0, 362.01),
        (80, 2, -4, 187.55),
        (80, 2, 4, 144.25),
    ],
)
def test_distance(v, b, g, want):
    assert d(v, 30, 2.5, b, g) == pytest.approx(want, abs=0.02)


def test_entry():
    assert e(80, 30, 100, 2.5, 2, True) == pytest.approx(64, abs=0.1)
    assert e(80, 30, 300, 2.5, 2, True) == 30
    assert e(80, 30, 100, 2.5, 2, False) == 80
    assert a(80, 30, 100, 2.5) == pytest.approx(4.77, abs=0.02)
    assert a(80, 30, 100, 2.5, -4) == pytest.approx(a(80, 30, 100, 2.5) + 0.3924)
    assert a(80, 30, 0, 2.5) is None
    assert d(80, 30, 2.5, 0.3, -4) is None
    for v in [0, 20, 30]:
        assert d(v, 30, 2, 1) == 0 and e(v, 30, 10, 2, 1, True) == v


def test_monotonic():
    x = np.arange(1, 20)
    for y in [
        d(40 + x, 30, 2, 2),
        d(80, 30, x, 2),
        -d(80, 30, 2, x),
        -d(80, 30, 2, 2, x),
    ]:
        assert (np.diff(y) > 0).all()


@pytest.mark.parametrize(
    "args",
    [(-1, 30, 10, 1, 2), (80, 30, None, 1, 2), (80, 30, 10, -1, 2), (80, 30, 10, 1, 0)],
)
def test_invalid(args):
    with pytest.raises(ValueError):
        e(*args, True)
