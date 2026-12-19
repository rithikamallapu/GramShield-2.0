"""Vector calculations use NaN for undefined elements and None for scalars."""

import numpy as np


def valid(x, positive=False, signed=False):
    try:
        a = np.asarray(x, dtype=float)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Expected a numeric value") from exc
    if (
        not np.isfinite(a).all()
        or (not signed and (a < 0).any())
        or (positive and (a == 0).any())
    ):
        raise ValueError("Expected a finite value in the physical range")
    return a


def scalar(a):
    return a if np.ndim(a) else (None if np.isnan(a) else float(a))


def terms(v, u, t, a, g):
    return (
        valid(v) / 3.6,
        valid(u) / 3.6,
        valid(t),
        valid(a, True) + 9.81 * valid(g, signed=True) / 100,
    )


def required_distance(v_kmh, target_kmh, t_s, a_mps2, gradient_pct=0.0):
    v, u, t, a = terms(v_kmh, target_kmh, t_s, a_mps2, gradient_pct)
    return scalar(
        np.where(v <= u, 0, v * t + (v * v - u * u) / (2 * np.where(a > 0, a, np.nan)))
    )


def entry_speed(v_kmh, target_kmh, distance_m, t_s, a_mps2, comply, gradient_pct=0.0):
    v, u, t, a = terms(v_kmh, target_kmh, t_s, a_mps2, gradient_pct)
    d = valid(distance_m)
    if np.asarray(comply).dtype.kind != "b":
        raise ValueError("Boolean response required")
    speed = np.sqrt(np.maximum(u * u, v * v - 2 * a * np.maximum(0, d - v * t)))
    return scalar(
        np.where(
            comply & (v > u) & (a > 0),
            np.where(speed <= u, target_kmh, 3.6 * speed),
            v_kmh,
        )
    )


def required_decel(v_kmh, target_kmh, distance_m, t_s, gradient_pct=0.0):
    v, u, t, g = terms(v_kmh, target_kmh, t_s, 1, gradient_pct)
    remaining = valid(distance_m) - v * t
    net = (v * v - u * u) / (2 * np.where(remaining > 0, remaining, np.nan))
    return scalar(np.where(v <= u, 0, np.maximum(0, net - (g - 1))))
