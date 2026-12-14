"""SINR -> spectral efficiency.

Per-layer efficiency is the highest entry of the 3GPP TS 38.214 CQI
table 2 (256QAM, Table 5.2.2.1-3) that does not exceed the Shannon
capacity reduced by an SNR gap Gamma (SNR-gap approximation of practical
coding and modulation). Rank adaptation picks the number of layers that
maximises throughput with transmit power split equally across layers.
The result is expressed per Hz of *nominal* channel bandwidth, after the
TS 38.306 overhead factor and the PRB occupancy of the channel.
"""
from __future__ import annotations

import numpy as np

# TS 38.214 Table 5.2.2.1-3, efficiency (bit/s/Hz) for CQI 1..15
CQI_TABLE2 = np.array([0.1523, 0.3770, 0.8770, 1.4766, 1.9141, 2.4063, 2.7305, 3.3223,
                       3.9023, 4.5234, 5.1152, 5.5547, 6.2266, 6.9141, 7.4063])


def se_per_layer(sinr_db, gap_db: float) -> np.ndarray:
    shannon = np.log2(1 + 10 ** ((np.asarray(sinr_db) - gap_db) / 10))
    idx = np.searchsorted(CQI_TABLE2, shannon, side="right") - 1
    return np.where(idx >= 0, CQI_TABLE2[np.clip(idx, 0, 14)], 0.0)


def se_rank_adapted(sinr_db, gap_db: float, max_layers: int) -> tuple[np.ndarray, np.ndarray]:
    sinr_db = np.asarray(sinr_db, dtype=float)
    best = np.zeros_like(sinr_db)
    rank = np.ones_like(sinr_db)
    for nu in range(1, int(max_layers) + 1):
        cand = nu * se_per_layer(sinr_db - 10 * np.log10(nu), gap_db)
        better = cand > best
        best = np.where(better, cand, best)
        rank = np.where(better, nu, rank)
    return best, rank


def occupancy(cfg) -> float:
    r = cfg.radio
    return r.n_prb * 12 * r.scs_khz * 1e3 / (r.bw_carrier_mhz * 1e6)


def effective_se(cfg, sinr_db, direction: str, terminal: str) -> np.ndarray:
    """Spectral efficiency per Hz of nominal bandwidth used in Eq. (4)."""
    r = cfg.radio
    if direction == "dl":
        layers = r.layers_dl_tau if terminal == "tau" else r.layers_dl_ue
        oh = r.overhead_dl
    else:
        layers, oh = r.layers_ul, r.overhead_ul
    se, _ = se_rank_adapted(sinr_db, r.snr_gap_db, layers)
    return se * occupancy(cfg) * (1 - oh)


def handover_availability(cfg, v_kmh, isd=None) -> np.ndarray:
    """Fraction of time not lost to handover interruptions (one HO per ISD)."""
    r = cfg.radio
    ho_rate = np.asarray(v_kmh) / 3.6 / (isd or r.isd_m)
    return np.clip(1 - ho_rate * r.ho_interrupt_ms * 1e-3, 0.0, 1.0)


def peak_rate_38306(cfg, layers: int, direction: str = "dl") -> float:
    """TS 38.306 Sec. 4.1.2 approximate max data rate of one carrier [Mbit/s]."""
    r = cfg.radio
    mu = int(np.log2(r.scs_khz / 15))
    ts = 1e-3 / (14 * 2 ** mu)
    oh = r.overhead_dl if direction == "dl" else r.overhead_ul
    return 1e-6 * layers * 8 * (948 / 1024) * r.n_prb * 12 / ts * (1 - oh)
