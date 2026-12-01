"""
One-at-a-time +-20% sensitivity analysis (Section 2.3) and N_max^DL
(max simultaneous HSTs), using the reference / worst-case parameters
from scenario_cell.py and Table 2.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from radio_resource_model import dl_ratio_sensitivity, n_max_dl
from scenario_cell import R_HST_DL_REF, R_EXTRA_REF

B_NOM_MHZ = 200.0
ETA_DL = 3.15
ALPHA_DL = 52.0 / 70.0
N_HST_REF = 2  # two-HST reference scenario used as the sensitivity base case

if __name__ == "__main__":
    print("One-at-a-time +-20% sensitivity on rho_DL (TDD-adjusted), base = two-HST scenario")
    base = dl_ratio_sensitivity(N_HST_REF, R_HST_DL_REF, R_EXTRA_REF, ETA_DL, ALPHA_DL, B_NOM_MHZ)
    print(f"  baseline rho_DL = {base*100:.1f}%")
    for name, kwargs in [
        ("eta_DL -20%", dict(kappa_eta=0.8)),
        ("eta_DL +20%", dict(kappa_eta=1.2)),
        ("activity -20%", dict(kappa_alpha=0.8)),
        ("activity +20%", dict(kappa_alpha=1.2)),
        ("other-traffic -20%", dict(kappa_o=0.8)),
        ("other-traffic +20%", dict(kappa_o=1.2)),
    ]:
        rho = dl_ratio_sensitivity(N_HST_REF, R_HST_DL_REF, R_EXTRA_REF, ETA_DL, ALPHA_DL, B_NOM_MHZ, **kwargs)
        print(f"  {name:20s} -> rho_DL = {rho*100:5.1f}%  (delta {100*(rho-base):+.1f} pp)")

    nmax = n_max_dl(ETA_DL, ALPHA_DL, B_NOM_MHZ, r_other_dl=R_EXTRA_REF, r_hst_dl=R_HST_DL_REF)
    print(f"\nN_max^DL (max simultaneous HSTs, TDD-adjusted 468 Mbps budget, "
          f"{R_EXTRA_REF:.0f} Mbps non-HST load): {nmax}")
