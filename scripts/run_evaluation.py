"""Reference matrix over fixture sites, classes and compliance levels."""

import sys, time, platform, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.geo import CFG, VEHICLES, zones, ROOT
from core.simulation import simulate
from core.report import export_csv, CAVEAT
import pandas as pd


def main():
    start = time.perf_counter()
    dest = ROOT / "results"
    dest.mkdir(exist_ok=True)
    frames = []
    for z in zones():
        for vehicle in VEHICLES:
            for c in CFG["compliance_sweep"]:
                g = dict(
                    z,
                    vehicle=vehicle,
                    compliance=c,
                    proposed_sign_legibility_m=100,
                    proposed_occlusion_m=100,
                )
                frames.append(
                    simulate(g, n=CFG["n_per_group"]).assign(
                        zone_id=z["zone_id"],
                        compliance=c,
                        grade=z["gradient_pct"],
                        quality=z["quality"],
                    )
                )
    df = pd.concat(frames, ignore_index=True)
    (dest / "evaluation.csv").write_bytes(
        export_csv(
            df,
            "Synthetic fixture, triangular config distributions, proposed read ranges 100 m, q=.95, cap 300 m, tolerance 1 km/h, site and vehicle config bundled",
            "synthetic / assumed",
        )
    )
    m = df.pivot(
        index=["zone_id", "vehicle", "compliance"], columns="policy", values="p_exceed"
    )
    hits = (m.fixed_300 <= m.gramshield).sum()
    summary = f"""# GramShield 2.0 · synthetic / assumed
Seeds 42 / 43. {len(m)} dry groups × {CFG['n_per_group']} evaluation draws each.
Fixed 300 m matched or beat the capped design on exceedance in {hits} groups.
Mean group exceedance was {m.fixed_300.mean():.3%} at 300 m and {m.gramshield.mean():.3%} for GramShield.
Groups are equally weighted. Proposed read ranges are 100 m. See config and evaluation.csv for assumptions.
{CAVEAT}
"""
    (dest / "SUMMARY.md").write_text(summary, encoding="utf8")
    print(
        summary,
        platform.system(),
        platform.machine(),
        platform.python_version(),
        os.cpu_count(),
        "logical CPUs",
        time.perf_counter() - start,
        "seconds",
    )


if __name__ == "__main__":
    main()
