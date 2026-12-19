import numpy as np
from .physics import valid, scalar


def visibility_bound(sight_m, t_s, b_mps2):
    b, t, s = valid(b_mps2, True), valid(t_s), valid(sight_m)
    return scalar(3.6 * (np.sqrt((b * t) ** 2 + 2 * b * s) - b * t))


def sign_recognised(v_kmh, legibility_m, visibility_m, occlusion_m, t_read_min=1.5):
    threshold = valid(v_kmh) / 3.6 * valid(t_read_min)
    ranges = [legibility_m, visibility_m, occlusion_m]
    for measurement in ranges:
        if measurement is not None:
            valid(measurement, True)
    if any(x is None for x in ranges):
        return None
    ok = threshold <= np.minimum(
        np.minimum(valid(legibility_m), valid(visibility_m)), valid(occlusion_m)
    )
    return ok if ok.ndim else bool(ok)
