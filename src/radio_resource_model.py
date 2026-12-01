"""
Radio-resource model: Equations (4)-(7) and the N_max^DL / sensitivity
formulas of Section 2.3.

All functions here are pure, closed-form implementations of the paper's
equations. Given the Table-2 reference parameters, they reproduce Figure 7
exactly (this part needs no reconstruction/calibration at all - it is
arithmetic directly on the Figure-6 scenario totals).
"""
from __future__ import annotations


def required_bandwidth(r_traffic_mbps: float, eta_spectral: float) -> float:
    """Eq (4): B_req(t) = R_traffic(t) / eta_spectral(t).

    r_traffic_mbps in Mbit/s, eta_spectral in bit/s/Hz -> returns MHz.
    """
    return r_traffic_mbps / eta_spectral


def available_bandwidth(b_nom_mhz: float, alpha_dl: float = 1.0) -> float:
    """B_available^DL = alpha_DL * B_nom (nominal case: alpha_DL = 1)."""
    return alpha_dl * b_nom_mhz


def utilization_ratio(b_req_mhz: float, b_available_mhz: float) -> float:
    """Eq (5): rho(t) = B_req(t) / B_available(t)."""
    return b_req_mhz / b_available_mhz


def dl_ratio_nominal(r_cell_dl_mbps: float, eta_dl: float, b_nom_mhz: float) -> float:
    """Nominal (no-TDD) downlink demand-to-capacity ratio.

    rho = R_cell^DL / (eta_DL * B_nom)
    """
    b_req = required_bandwidth(r_cell_dl_mbps, eta_dl)
    b_avail = available_bandwidth(b_nom_mhz, alpha_dl=1.0)
    return utilization_ratio(b_req, b_avail)


def dl_ratio_tdd(r_cell_dl_mbps: float, eta_dl: float, b_nom_mhz: float,
                  alpha_dl: float) -> float:
    """Eq (7): rho_DL,TDD = R_cell^DL / (eta_DL * alpha_DL * B_nom)."""
    b_req = required_bandwidth(r_cell_dl_mbps, eta_dl)
    b_avail = available_bandwidth(b_nom_mhz, alpha_dl=alpha_dl)
    return utilization_ratio(b_req, b_avail)


def n_max_dl(eta_dl: float, alpha_dl: float, b_nom_mhz: float,
             r_other_dl: float, r_hst_dl: float) -> int:
    """Max feasible simultaneous HSTs (Section 2.3, N_max^DL formula)."""
    import math
    capacity = eta_dl * alpha_dl * b_nom_mhz
    n = math.floor((capacity - r_other_dl) / r_hst_dl)
    return max(0, n)


def dl_ratio_sensitivity(n_hst: int, r_hst_dl: float, r_other_dl: float,
                          eta_dl: float, alpha_dl: float, b_nom_mhz: float,
                          kappa_eta: float = 1.0, kappa_alpha: float = 1.0,
                          kappa_o: float = 1.0) -> float:
    """One-at-a-time +-20% sensitivity formula of Section 2.3:

    rho_DL(k_eta, k_alpha, k_o) =
        (k_alpha * N_HST * R_HST^DL + k_o * R_other^DL)
        / (k_eta * eta_DL * alpha_DL * B_nom)
    """
    numerator = kappa_alpha * n_hst * r_hst_dl + kappa_o * r_other_dl
    denominator = kappa_eta * eta_dl * alpha_dl * b_nom_mhz
    return numerator / denominator
