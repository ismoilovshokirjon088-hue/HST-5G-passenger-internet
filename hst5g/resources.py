"""Radio-resource demand (Eqs. 4-7), TDD partitioning and feasibility.

Eq. (4) is applied per traffic source with its own spectral efficiency,
B_req = sum_k R_k / eta_k, so sources with poor links (handsets inside a
carriage, cell-edge users) cost more bandwidth per bit than the train
relay. Utilisation (Eq. 5) is evaluated separately for DL and UL against
the TDD share of the aggregate nominal bandwidth.
"""
from __future__ import annotations

import math

import numpy as np

SYMBOLS_PER_SLOT = 14
SPECIAL = {"D": 10, "G": 2, "U": 2}      # special slot S = 10 DL : 2 GP : 2 UL symbols


def tdd_fractions(pattern: str) -> tuple[float, float]:
    """(alpha_DL, alpha_UL) = share of OFDM symbols carrying DL / UL."""
    dl = ul = 0
    for s in pattern:
        if s == "D":
            dl += SYMBOLS_PER_SLOT
        elif s == "U":
            ul += SYMBOLS_PER_SLOT
        elif s == "S":
            dl += SPECIAL["D"]
            ul += SPECIAL["U"]
        else:
            raise ValueError(pattern)
    total = SYMBOLS_PER_SLOT * len(pattern)
    return dl / total, ul / total


def nominal_bw_mhz(cfg) -> float:
    return cfg.radio.n_carriers * cfg.radio.bw_carrier_mhz


def capacity_mbps(cfg, se: float, direction: str, pattern: str | None = None) -> float:
    a_dl, a_ul = tdd_fractions(pattern or cfg.radio.tdd_pattern)
    return se * (a_dl if direction == "dl" else a_ul) * nominal_bw_mhz(cfg)


def required_bw_mhz(rates_mbps, se, availability=1.0):
    """Eq. (4) summed over sources: B_req = sum R_k / (eta_k * h_k)."""
    rates, se = np.asarray(rates_mbps, float), np.asarray(se, float)
    return np.sum(rates / np.maximum(se * availability, 1e-9), axis=0)


def utilisation(b_req_mhz, cfg, direction: str, pattern: str | None = None):
    """Eq. (5) with the TDD-adjusted resource budget (Eq. 9 of the paper)."""
    a_dl, a_ul = tdd_fractions(pattern or cfg.radio.tdd_pattern)
    return np.asarray(b_req_mhz) / ((a_dl if direction == "dl" else a_ul) * nominal_bw_mhz(cfg))


def n_max(cfg, r_other_bw_mhz: float, r_hst_bw_mhz: float, direction: str = "dl",
          rho_target: float = 1.0, pattern: str | None = None) -> int:
    """Eq. (6) in bandwidth form: largest integer number of HSTs with rho <= target."""
    a_dl, a_ul = tdd_fractions(pattern or cfg.radio.tdd_pattern)
    budget = rho_target * (a_dl if direction == "dl" else a_ul) * nominal_bw_mhz(cfg)
    return max(0, math.floor((budget - r_other_bw_mhz) / r_hst_bw_mhz + 1e-9))


def rho_scaled(b_hst, b_other, cfg, direction, k_eta=1.0, k_act=1.0, k_oth=1.0):
    """Eq. (7): one-at-a-time scaling of SE, HST activity and non-HST traffic."""
    return utilisation((k_act * b_hst + k_oth * b_other) / k_eta, cfg, direction)
