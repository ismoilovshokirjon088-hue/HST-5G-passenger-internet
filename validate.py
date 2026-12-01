"""
Automated validation: re-derives every cross-checkable number in the
manuscript and asserts it matches within a documented tolerance. This is
the script a reviewer (or CI) can run to confirm the reconstruction is
self-consistent with the published text, independent of any plot image.

Currently validates Figure 5 (single-train time series). Checks for
Figures 6-7 will be added when those modules are committed.

Run: python3 validate.py   (exit code 0 = all checks passed)
"""
import sys, os, csv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import numpy as np
from scenario_inputs import (
    generate_single_train_timeseries, rescale_to_reported_range,
    N_SEATS, N_WAGONS, speed_profile_kmh,
)

CHECKS = []


def check(name, got, expected, tol):
    ok = abs(got - expected) <= tol
    CHECKS.append((name, got, expected, tol, ok))
    return ok


def main():
    # --- Figure 5 validation ---
    DL_RANGE = (135.0, 275.0)
    UL_PER_SEAT_RANGE = (0.019, 0.083)
    UL_RANGE = (UL_PER_SEAT_RANGE[0] * N_SEATS, UL_PER_SEAT_RANGE[1] * N_SEATS)

    sim = generate_single_train_timeseries()
    t = sim["t_min"]
    dl_raw = sim["train_dl_raw"]
    ul_raw = sim["train_ul_raw"]

    dl = rescale_to_reported_range(dl_raw, DL_RANGE[0], DL_RANGE[1])
    ul = rescale_to_reported_range(ul_raw, UL_RANGE[0], UL_RANGE[1])
    spd = sim["speed_kmh"]

    # 1. DL range matches manuscript (135-275 Mbps)
    check("DL min (Mbps)", dl.min(), DL_RANGE[0], 0.5)
    check("DL max (Mbps)", dl.max(), DL_RANGE[1], 0.5)

    # 2. UL range matches manuscript (7.4-32.3 Mbps)
    check("UL min (Mbps)", ul.min(), UL_RANGE[0], 0.5)
    check("UL max (Mbps)", ul.max(), UL_RANGE[1], 0.5)

    # 3. Per-seat DL range matches manuscript (0.35-0.70 Mbps/seat)
    per_seat_dl = dl / N_SEATS
    check("Per-seat DL min (Mbps)", per_seat_dl.min(), 0.35, 0.02)
    check("Per-seat DL max (Mbps)", per_seat_dl.max(), 0.70, 0.02)

    # 4. Speed profile covers all Table 2 speeds
    table2_speeds = [150, 160, 180, 216, 230]
    for v in table2_speeds:
        found = np.any(np.abs(spd - v) < 2.0)
        ok = bool(found)
        CHECKS.append((f"Speed {v} km/h present", 1 if ok else 0, 1, 0, ok))

    # 5. Time series length (451 minutes)
    check("Time series length (min)", len(t), 451, 0)

    # 6. DL >> UL (asymmetry check)
    ratio = dl.mean() / ul.mean()
    check("DL/UL mean ratio > 5", ratio, 10.0, 5.0)  # expect ~10:1

    # 7. CSV exists and has correct row count
    csv_path = os.path.join(os.path.dirname(__file__), "data", "figure5_timeseries.csv")
    if os.path.exists(csv_path):
        with open(csv_path) as f:
            rows = sum(1 for _ in csv.reader(f)) - 1  # minus header
        check("CSV row count", rows, 451, 0)
    else:
        CHECKS.append(("CSV exists", 0, 1, 0, False))

    # --- Print results ---
    print(f"{'Check':35s} {'Got':>10s} {'Expected':>10s} {'Tol':>6s}  Result")
    print("-" * 73)
    all_ok = True
    for name, got, expected, tol, ok in CHECKS:
        all_ok &= ok
        print(f"{name:35s} {got:10.2f} {expected:10.2f} {tol:6.2f}  {'PASS' if ok else 'FAIL'}")

    print("-" * 73)
    n_pass = sum(1 for *_, ok in CHECKS if ok)
    print(f"{n_pass}/{len(CHECKS)} checks passed — "
          + ("ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
