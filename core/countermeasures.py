"""Conditional treatment scenarios. No empirical effect sizes."""

import numpy as np
from .simulation import settings, sample_group, recognition, metrics, design
from .physics import entry_speed, valid, required_decel
from .geo import read


def evaluate_countermeasures(zone, group_cfg, seed=43, p_threshold=0.10):
    if zone.get("sign_status") != "present":
        return []
    g = settings({**zone, **group_cfg})
    if not 0 <= p_threshold <= 1 or seed == 42:
        raise ValueError("Check threshold and seed")

    n = g.get("n_per_group", 10000)
    q = design(g, n, 42)
    x = sample_group(g, n, seed)
    ok = recognition(g, x, True)
    proposed = recognition(g, x)
    if ok is None or proposed is None:
        return []
    respond = ok & (x.draw.to_numpy() < g["compliance"])
    d = float(valid(g["sign_distance_m"]))
    entry = entry_speed(x.v, x.u, d, x.t, x.a, respond, g["gradient_pct"])
    rows = []
    for name, c in read("countermeasures").items():
        if not c.get("simulated", True):
            continue
        dist = d
        resp = respond
        t = x.t
        speed = None
        late = ~ok
        warning = ""
        if name == "shift_sign":
            requested = float(valid(g.get("requested_m", g["feasible_max_m"])))
            dist = min(requested, g["feasible_max_m"])
            resp = proposed & (x.draw.to_numpy() < g["compliance"])
            late = ~proposed
            params = dict(distance_m=dist, capped=requested > dist)
        elif name == "repeat_sign":
            second = c["second_sign_fraction"] * q
            if second > min(d, g["feasible_max_m"]) or second == d:
                continue
            retry = ~respond & proposed & (x.second.to_numpy() < g["compliance"])
            dist = np.where(retry, second, d)
            resp = respond | retry
            late = ~(ok | proposed)
            params = dict(second_m=second, independent=True)
        elif name == "rumble_strips":
            p = float(valid(g.get("rumble_m", d)))
            dist = np.where(respond, d, p)
            t = np.where(respond, x.t, c["t_alert_s"])
            resp = np.ones(n, bool)
            params = dict(distance_m=p, alert_s=c["t_alert_s"])
        else:
            cap = float(valid(g.get("table_kmh", c["cap_kmh"]), True))
            speed = np.minimum(entry, cap)
            dec = required_decel(x.v, np.minimum(x.u, cap), d, t, g["gradient_pct"])
            params = dict(
                entry_cap_kmh=cap,
                p90_braking=(
                    float(np.nanquantile(dec, 0.9)) if np.isfinite(dec).any() else None
                ),
                no_remaining_rate=float(np.isnan(dec).mean()),
            )
            warning = "Heavy vehicle / two-wheeler hazard — engineering approval required. Check required braking."
        m, _ = metrics(g, x, dist, resp, late, speed, t)
        deficit = m["median_deficit_m"]
        rows.append(
            dict(
                name=name,
                params=params,
                source_label=c.get("source", "assumed"),
                cost_tier=c["cost_tier"],
                deficit=deficit,
                p_exceed=m["p_exceed"],
                severity_index=m["SI_4"],
                sufficient=bool(
                    m["p_exceed"] <= p_threshold
                    and deficit == 0
                    and m["infeasible_rate"] == 0
                ),
                warning=warning,
            )
        )
    return sorted(rows, key=lambda r: (r["cost_tier"], r["p_exceed"]))
