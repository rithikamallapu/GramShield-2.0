from .physics import valid, scalar


def severity_index(entry_kmh, ref_kmh, n=4.0):
    return scalar((valid(entry_kmh) / valid(ref_kmh, True)) ** valid(n, True))
