"""Common random numbers across policies. Placement never sees evaluation draws."""

import numpy as np
import pandas as pd
from .geo import CFG, VEHICLES, read, validate_sign
from .physics import required_distance, entry_speed, required_decel, valid
from .visibility import visibility_bound, sign_recognised
from .severity import severity_index


def settings(group):
    g = dict(
        CFG,
        vehicle="car",
        weather="dry",
        visibility_m=100,
        gradient_pct=0,
        target_kmh=30,
    )
    g.update(group)
    if g["vehicle"] not in VEHICLES or g["weather"] not in (
        "dry",
        "fog",
        "night",
        "wet",
    ):
        raise ValueError("Unknown group")
    if not 0 <= g["compliance"] <= 1 or not 0 < g["q_design"] <= 1:
        raise ValueError("Invalid probability")
    if "sign_status" in g:
        validate_sign(g)
    if abs(float(valid(g["gradient_pct"], signed=True))) > 12:
        raise ValueError("Gradient must be between −12% and +12%")
    valid(g["t_read_min_s"])
    valid(g["feasible_max_m"])
    valid(g["target_kmh"], True)
    valid(g["visibility_m"], True)
    valid(g["tolerance_kmh"])
    return g


def target(g, t, b):
    valid(g.get("target_kmh"), True)
    valid(g.get("visibility_m"), True)
    limit = g.get("posted_kmh") if g.get("posted_verified") else None
    if limit is not None:
        valid(limit, True)
    return np.minimum(
        min(g["target_kmh"], limit if limit is not None else np.inf),
        visibility_bound(g["visibility_m"], t, b),
    )


def sample_group(group_cfg, n, seed):
    g = settings(group_cfg)
    if not isinstance(n, int) or n < 1:
        raise ValueError("Positive sample size required")
    rng = np.random.default_rng(seed)
    c = VEHICLES[g["vehicle"]]
    v, t, a = [
        rng.triangular(*x, n)
        for x in (
            g["approach_speed_kmh"],
            c["t"],
            c["a_wet" if g["weather"] == "wet" else "a_dry"],
        )
    ]
    # A linked trial holds the approach reading fixed. Keep the other random
    # draws matched to the original seeds and leave unlinked sampling intact.
    if "fixed_approach_kmh" in g:
        v.fill(float(valid(g["fixed_approach_kmh"])))
    u = target(g, t, g.get("b_mps2", c["b_stop"]))
    return pd.DataFrame(
        dict(
            v=v,
            t=t,
            a=a,
            u=u,
            draw=rng.random(n),
            second=rng.random(n),
            need=required_distance(v, u, t, a, g["gradient_pct"]),
        )
    )


def design(g, n, seed):
    need = sample_group(g, n, seed).need.to_numpy()
    # Infeasible trials rank above any finite distance.
    if not np.isfinite(need).all():
        return float(
            np.quantile(np.nan_to_num(need, nan=np.inf), g["q_design"], method="higher")
        )
    return float(np.quantile(need, g["q_design"]))


def placements(g, n, seed):
    q = design(g, n, seed)
    p = dict(no_warning=None, entry_0m=0, fixed_100=100, fixed_300=300)
    irc = read("irc_baseline")
    if irc.get("loaded") is True and irc.get("edition") and irc.get("clause"):
        d = irc.get("distance_by_speed_kmh", {}).get(f"{g['approach_speed_kmh'][1]:g}")
        if d is not None:
            p["irc"] = float(valid(d))
    if g.get("sign_status") == "present":
        p["recorded_sign"] = float(valid(g.get("sign_distance_m")))
    p["gramshield"] = min(q, g["feasible_max_m"])
    return p


def recognition(g, x, recorded=False):
    prefix = "" if recorded else "proposed_"
    return sign_recognised(
        x.v,
        g.get(prefix + "sign_legibility_m", g.get("sign_legibility_m")),
        g["visibility_m"],
        g.get(prefix + "occlusion_m", g.get("occlusion_m")),
        g["t_read_min_s"],
    )


def wilson(p, n):
    z = 1.95996398454
    center = p + z * z / (2 * n)
    margin = z * np.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return (center - margin) / (1 + z * z / n), (center + margin) / (1 + z * z / n)


def metrics(g, x, d, respond, late, entry=None, t=None):
    t = x.t if t is None else t
    if entry is None:
        entry = entry_speed(x.v, x.u, d, t, x.a, respond, g["gradient_pct"])
    need = required_distance(x.v, x.u, t, x.a, g["gradient_pct"])
    brake = required_decel(x.v, x.u, d, t, g["gradient_pct"])
    deficit = np.maximum(0, need - d)
    lead = np.maximum(0, d - need)[respond]

    def stat(y, f=np.mean):
        y = np.asarray(y)
        return float(f(y[np.isfinite(y)])) if np.isfinite(y).any() else None

    m = dict(
        median_entry_kmh=np.median(entry),
        p90_entry_kmh=np.quantile(entry, 0.9),
        mean_deficit_m=stat(deficit),
        median_deficit_m=stat(deficit, np.median),
        mean_excess_lead_m=stat(lead),
        p90_decel_mps2=stat(brake, lambda b: np.quantile(b, 0.9)),
        infeasible_rate=np.isnan(need).mean(),
        no_remaining_rate=np.isnan(brake).mean(),
        mean_lead_s=None if (x.v == 0).any() else np.mean(d * 3.6 / x.v),
    )
    for k, y in dict(
        p_exceed=entry > x.u + g["tolerance_kmh"],
        p_deficit=deficit[np.isfinite(deficit)] > 0,
        late_recognition_rate=late,
    ).items():
        if y is not None and len(y):
            m[k] = float(np.mean(y))
            m[k + "_low"], m[k + "_high"] = wilson(m[k], len(y))
    for power in g["severity_exponent_sweep"]:
        m[f"SI_{power}"] = severity_index(entry, x.u, power).mean()
    return m, np.asarray(entry)


def run(group_cfg, policies=None, n=10000, design_seed=42, test_seed=43):
    if design_seed == test_seed:
        raise ValueError("Use separate seeds")
    g = settings(group_cfg)
    p = placements(g, n, design_seed)
    x = sample_group(g, n, test_seed)
    rows = []
    entries = {}
    for name, d in p.items():
        if policies is not None and name not in policies:
            continue
        row = dict(
            vehicle=g["vehicle"],
            weather=g["weather"],
            policy=name,
            distance_m=d,
            n=n,
            design_seed=design_seed,
            test_seed=test_seed,
        )
        rows.append(row)
        ok = (
            recognition(g, x, name == "recorded_sign")
            if d is not None
            else np.zeros(n, bool)
        )
        if ok is None:
            row.update(status="survey required")
            continue
        m, entries[name] = metrics(
            g,
            x,
            d if d is not None else 0,
            ok & (x.draw.to_numpy() < g["compliance"]),
            ~ok if d is not None else None,
        )
        if d is None:
            m = {
                k: v
                for k, v in m.items()
                if k.startswith(
                    ("SI", "p_exceed", "median_entry", "p90_entry", "infeasible")
                )
            }
        row.update(m, status="modelled")
    frame = pd.DataFrame(rows)
    if "no_warning" in entries:
        frame["dSI_4"] = (
            1 - frame.SI_4 / frame.loc[frame.policy == "no_warning", "SI_4"].iloc[0]
        )
    return frame, pd.DataFrame(entries), x


def simulate(group_cfg, policies=None, n=10000, design_seed=42, test_seed=43):
    return run(group_cfg, policies, n, design_seed, test_seed)[0]
