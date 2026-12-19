import pandas as pd
from .physics import required_distance

REFERENCE = dict(v_kmh=80, target_kmh=30, t_s=2.5, a_mps2=2, gradient_pct=0)
RANGES = dict(
    t_s=(1, 4),
    a_mps2=(1.2, 3),
    v_kmh=(50, 100),
    gradient_pct=(-4, 4),
    target_kmh=(20, 40),
)


def tornado(reference, ranges):
    rows = []
    for key, (lo, hi) in ranges.items():
        x, y = [required_distance(**{**reference, key: value}) for value in [lo, hi]]
        rows.append(
            dict(
                input=key,
                low=lo,
                high=hi,
                d_req_low=x,
                d_req_high=y,
                swing=None if None in (x, y) else abs(x - y),
            )
        )
    return pd.DataFrame(rows).sort_values("swing", ascending=False)


def rank_correlation(draws, outcome):
    return draws.rank().corr()[outcome].drop(outcome)
