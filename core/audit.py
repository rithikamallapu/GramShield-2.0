import pandas as pd
from .physics import required_distance, required_decel, entry_speed
from .visibility import visibility_bound, sign_recognised
from .severity import severity_index
from .geo import validate_sign, CFG
from .simulation import target, simulate, settings


def audit_zone(zone, scenario):
    g = {**zone, **scenario}
    validate_sign(g)
    settings(g)
    v, t, a, b, grade = [
        g[k] for k in ("v_kmh", "t_s", "a_mps2", "b_mps2", "gradient_pct")
    ]
    s = g["visibility_m"]
    u = float(target(g, t, b))
    need = required_distance(v, u, t, a, grade)
    d = g.get("sign_distance_m")
    absent = g["sign_status"] == "confirmed_absent"
    ok = (
        None
        if d is None
        else sign_recognised(
            v,
            g.get("sign_legibility_m"),
            s,
            g.get("occlusion_m"),
            g.get("t_read_min_s", 1.5),
        )
    )
    entry = (
        v
        if absent or v <= u
        else None if ok is None else entry_speed(v, u, d, t, a, ok, grade)
    )
    dec = None if d is None else required_decel(v, u, d, t, grade)
    flags = dict(
        survey_required=not absent and ok is None,
        late_recognition=ok is False,
        infeasible=need is None,
        no_remaining_distance=d is not None and dec is None,
        harsh_braking=dec is not None and dec > CFG["harsh_decel_mps2"],
    )
    return dict(
        D_req=need,
        D_available=d,
        deficit=None if d is None or need is None else max(0, need - d),
        v_vis=visibility_bound(s, t, b),
        scenario_target=u,
        recognised=ok,
        entry_kmh=entry,
        noncompliant_kmh=v,
        required_decel=dec,
        SI=None if entry is None or not u else severity_index(entry, u),
        flags=[k for k, val in flags.items() if val],
        **flags
    )


def rank_zones(results, weights):
    def tier(r):
        if any(r.get(k) is None for k in weights):
            return None
        return max([1] + [w for k, w in weights.items() if r[k]])

    df = pd.DataFrame([dict(r, exposure_tier=tier(r)) for r in results])
    if df.empty:
        return df
    keys = ["vehicle", "weather", "visibility_m", "target_kmh"]
    df = df.sort_values(
        keys + ["p_exceed", "deficit", "exposure_tier"],
        ascending=[True] * len(keys) + [False] * 3,
        na_position="last",
    )
    good = df.p_exceed.notna() & df.exposure_tier.notna()
    df.loc[good, "priority"] = df[good].groupby(keys).cumcount() + 1
    return df


def corridor(rows, scenario, n):
    out = []
    for z in rows:
        g = {**z, **scenario}
        a = audit_zone(g, {})
        policy = (
            "no_warning" if z["sign_status"] == "confirmed_absent" else "recorded_sign"
        )
        f = (
            simulate(g, [policy], n)
            if z["sign_status"] != "unknown"
            else pd.DataFrame()
        )
        out.append(
            dict(**g, **a, p_exceed=None if f.empty else f.iloc[0].get("p_exceed"))
        )
    return rank_zones(out, CFG["exposure_weights"])
