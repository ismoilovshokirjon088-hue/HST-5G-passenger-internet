"""
Automated validation: re-derives every cross-checkable number in the
manuscript and asserts it matches within a documented tolerance. This is
the script a reviewer (or CI) can run to confirm the reconstruction is
self-consistent with the published text, independent of any plot image.
Run: python3 validate.py   (exit code 0 = all checks passed)
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from scenario_cell import build_scenarios
from radio_resource_model import dl_ratio_nominal, dl_ratio_tdd
from doppler import max_doppler_shift_hz

CHECKS = []


def check(name, got, expected, tol):
    ok = abs(got - expected) <= tol
    CHECKS.append((name, got, expected, tol, ok))
    return ok


def main():
    scenarios = {s.name: s for s in build_scenarios()}

    check("Single HST DL (Mbps)", scenarios["Single HST"].r_cell_dl, 262.0, 0.05)
    check("Two HST DL (Mbps)", scenarios["Two HST (same dir.)"].r_cell_dl, 467.0, 0.05)
    check("HST+conventional DL (Mbps)", scenarios["HST + conventional train"].r_cell_dl, 352.0, 0.05)
    check("HST+station peak DL (Mbps)", scenarios["HST + station peak"].r_cell_dl, 362.0, 0.05)
    check("Worst case DL (Mbps)", scenarios["High-load worst case"].r_cell_dl, 663.5, 0.05)

    B_NOM, ETA_DL, ALPHA_DL = 200.0, 3.15, 52 / 70

    check("Single HST nominal ratio (%)",
          dl_ratio_nominal(262.0, ETA_DL, B_NOM) * 100, 41.6, 0.1)
    check("Two HST nominal ratio (%)",
          dl_ratio_nominal(467.0, ETA_DL, B_NOM) * 100, 74.1, 0.1)
    check("Worst case nominal ratio (%)",
          dl_ratio_nominal(663.5, ETA_DL, B_NOM) * 100, 105.3, 0.1)

    check("Single HST TDD ratio (%)",
          dl_ratio_tdd(262.0, ETA_DL, B_NOM, ALPHA_DL) * 100, 56.0, 0.1)
    check("Two HST TDD ratio (%)",
          dl_ratio_tdd(467.0, ETA_DL, B_NOM, ALPHA_DL) * 100, 99.8, 0.1)
    check("Worst case TDD ratio (%)",
          dl_ratio_tdd(663.5, ETA_DL, B_NOM, ALPHA_DL) * 100, 141.8, 0.1)

    check("Doppler @150km/h (Hz)", max_doppler_shift_hz(150, 3.5e9), 486.0, 1.0)
    check("Doppler @230km/h (Hz)", max_doppler_shift_hz(230, 3.5e9), 746.0, 1.0)

    print(f"{'Check':32s} {'Got':>10s} {'Expected':>10s} {'Tol':>6s}  Result")
    print("-" * 70)
    all_ok = True
    for name, got, expected, tol, ok in CHECKS:
        all_ok &= ok
        print(f"{name:32s} {got:10.2f} {expected:10.2f} {tol:6.2f}  {'PASS' if ok else 'FAIL'}")

    print("-" * 70)
    print("ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
