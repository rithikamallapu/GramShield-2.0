import pytest
from core.visibility import sign_recognised as r, visibility_bound as v


@pytest.mark.parametrize(
    "s,b,y", [(100, 3.4, 68.14), (50, 3.4, 42.49), (20, 3.4, 21.35), (20, 2, 18.89)]
)
def test_bound(s, b, y):
    assert v(s, 2.5, b) == pytest.approx(y, abs=0.05)
    assert v(s, 3, b) < v(s, 2.5, b) < v(s + 1, 2.5, b)


def test_read():
    assert r(80, 20, 20, 20) is False and r(80, 50, 50, 50) is True
    assert r(80, None, 100, 100) is None and r(0, 10, 10, 10)
