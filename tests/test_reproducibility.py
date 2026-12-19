from hashlib import sha256
from core.simulation import simulate
from core.geo import zones


def test_same():
    def digest():
        return sha256(simulate(zones()[0]).to_csv(index=False).encode()).digest()

    assert digest() == digest()
