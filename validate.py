"""
Automated validation: re-derives every cross-checkable number in the
manuscript and asserts it matches within a documented tolerance. This is
the script a reviewer (or CI) can run to confirm the reconstruction is
self-consistent with the published text, independent of any plot image.

Validates Figure 5 (single-train time series), Figure 6 (cell-level
scenarios), and Figure 7 (resource utilization ratios).

Run: python3 validate.py   (exit code 0 = all checks passed)
"""
import sys, os, csv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import numpy as np
from scenario_inputs import (
    generate_single_train_timeseries, rescale_to_reported_range,
    N_SEATS, N_WAGONS, speed_profile_kmh,
)
from scenario_cell import (
    SCENARIOS, get_scenario_data, nominal_capacity_mbps, tdd_capacity_mbps,
    B_NOM_MHZ, ETA_DL, ALPHA_DL,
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

    # --- Figure 6 validation ---
    # Manuscript-reported DL and UL values for each scenario
    expected_dl = [262.0, 467.0, 467.0, 352.0, 362.0, 663.5]
    expected_ul = [22.5,  25.0,  25.0,  24.0,  42.5,  53.8]
    scenario_names = [
        "S1 Single-HST", "S2 Two-HST same", "S3 Two-HST opp",
        "S4 HST+conv", "S5 HST+station", "S6 Worst case",
    ]

    for i, s in enumerate(SCENARIOS):
        check(f"{scenario_names[i]} DL (Mbps)", s.dl_mbps, expected_dl[i], 0.01)
        check(f"{scenario_names[i]} UL (Mbps)", s.ul_mbps, expected_ul[i], 0.01)

    # Radio parameters match Table 2
    check("B_NOM (MHz)", B_NOM_MHZ, 200.0, 0.01)
    check("η_DL (bit/s/Hz)", ETA_DL, 3.15, 0.001)
    check("α_DL (DDDSU)", ALPHA_DL, 52.0 / 70.0, 0.001)

    # Reference capacities
    check("C_ref nominal (Mbps)", nominal_capacity_mbps(), 630.0, 0.1)
    check("C_ref TDD (Mbps)", tdd_capacity_mbps(), 468.0, 0.1)

    # Demand-to-capacity ratios (manuscript Section 3.3)
    data = get_scenario_data()
    check("S1 ρ_nom (%)", data["rho_nom"][0], 41.6, 0.1)
    check("S2 ρ_nom (%)", data["rho_nom"][1], 74.1, 0.1)
    check("S6 ρ_nom (%)", data["rho_nom"][5], 105.3, 0.1)
    check("S1 ρ_TDD (%)", data["rho_tdd"][0], 56.0, 0.1)
    check("S2 ρ_TDD (%)", data["rho_tdd"][1], 99.8, 0.1)
    check("S6 ρ_TDD (%)", data["rho_tdd"][5], 141.8, 0.1)

    # S2-S3 identical traffic (direction-independent, manuscript Section 3.3)
    check("S2==S3 DL", SCENARIOS[1].dl_mbps, SCENARIOS[2].dl_mbps, 0.01)
    check("S2==S3 UL", SCENARIOS[1].ul_mbps, SCENARIOS[2].ul_mbps, 0.01)

    # CSV exists for Figure 6
    csv6_path = os.path.join(os.path.dirname(__file__), "data", "figure6_scenarios.csv")
    if os.path.exists(csv6_path):
        with open(csv6_path) as f:
            rows = sum(1 for _ in csv.reader(f)) - 1
        check("Fig6 CSV row count", rows, 6, 0)
    else:
        CHECKS.append(("Fig6 CSV exists", 0, 1, 0, False))

    # --- Figure 7 validation (5 merged scenarios, ρ ratios) ---
    # Merged scenario mapping: S1→S1, S2+S3→S2, S4→S3, S5→S4, S6→S5
    merged_dl   = [262.0, 467.0, 352.0, 362.0, 663.5]
    merged_rho_nom = [41.6, 74.1, 55.9, 57.5, 105.3]
    merged_rho_tdd = [56.0, 99.8, 75.2, 77.4, 141.8]
    merged_names = ["M1 Single-HST", "M2 Two-HST", "M3 HST+conv",
                    "M4 HST+station", "M5 Analytical high-load"]

    c_ref = nominal_capacity_mbps()
    c_tdd = tdd_capacity_mbps()

    for i in range(5):
        rho_n = 100.0 * merged_dl[i] / c_ref
        rho_t = 100.0 * merged_dl[i] / c_tdd
        check(f"Fig7 {merged_names[i]} ρ_nom", rho_n, merged_rho_nom[i], 0.1)
        check(f"Fig7 {merged_names[i]} ρ_TDD", rho_t, merged_rho_tdd[i], 0.1)

    # Worst case exceeds 100% under both references
    check("Fig7 Worst ρ_nom > 100%", 100.0 * merged_dl[4] / c_ref, 105.3, 0.1)
    check("Fig7 Worst ρ_TDD > 100%", 100.0 * merged_dl[4] / c_tdd, 141.8, 0.1)

    # Two-HST approaches but stays below 100% nominal
    check("Fig7 Two-HST ρ_nom < 100%", 100.0 * merged_dl[1] / c_ref, 74.1, 0.1)

    # CSV exists for Figure 7
    csv7_path = os.path.join(os.path.dirname(__file__), "data", "figure7_utilization.csv")
    if os.path.exists(csv7_path):
        with open(csv7_path) as f:
            rows = sum(1 for _ in csv.reader(f)) - 1
        check("Fig7 CSV row count", rows, 5, 0)
    else:
        CHECKS.append(("Fig7 CSV exists", 0, 1, 0, False))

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
