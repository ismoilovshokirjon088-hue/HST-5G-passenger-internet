"""Propagation, interference and Doppler for a linear railway deployment.

Sites lie along the track every ISD metres, offset laterally from it
(3GPP TR 38.913 high-speed-train scenario). Path loss follows 3GPP
TR 38.901 (RMa for open/desert/mountain, UMa for urban/station), with
log-normal shadowing. Interference comes from the co-channel sites on
both sides, weighted by their load (activity) factor. Doppler is
included as inter-carrier interference (ICI) proportional to the
residual normalised frequency offset after receiver tracking.
"""
from __future__ import annotations

import numpy as np

C = 299_792_458.0

# ---------------------------------------------------------------- path loss
def _rma_los(d2d, d3d, fc, hbs, hut, h=5.0):
    dbp = 2 * np.pi * hbs * hut * fc * 1e9 / C
    a = min(0.03 * h ** 1.72, 10.0)
    b = min(0.044 * h ** 1.72, 14.77)

    def pl1(d):
        return 20 * np.log10(40 * np.pi * d * fc / 3) + a * np.log10(d) - b + 0.002 * np.log10(h) * d

    d_bp3 = np.sqrt(dbp ** 2 + (hbs - hut) ** 2)
    return np.where(d2d <= dbp, pl1(d3d), pl1(d_bp3) + 40 * np.log10(d3d / dbp))


def _rma_nlos(d2d, d3d, fc, hbs, hut, h=5.0, w=20.0):
    pln = (161.04 - 7.1 * np.log10(w) + 7.5 * np.log10(h)
           - (24.37 - 3.7 * (h / hbs) ** 2) * np.log10(hbs)
           + (43.42 - 3.1 * np.log10(hbs)) * (np.log10(d3d) - 3)
           + 20 * np.log10(fc) - (3.2 * (np.log10(11.75 * hut)) ** 2 - 4.97))
    return np.maximum(_rma_los(d2d, d3d, fc, hbs, hut, h), pln)


def _uma_los(d2d, d3d, fc, hbs, hut):
    he = 1.0
    dbp = 4 * (hbs - he) * (hut - he) * fc * 1e9 / C
    pl1 = 28.0 + 22 * np.log10(d3d) + 20 * np.log10(fc)
    pl2 = (28.0 + 40 * np.log10(d3d) + 20 * np.log10(fc)
           - 9 * np.log10(dbp ** 2 + (hbs - hut) ** 2))
    return np.where(d2d <= dbp, pl1, pl2)


def _uma_nlos(d2d, d3d, fc, hbs, hut):
    pln = 13.54 + 39.08 * np.log10(d3d) + 20 * np.log10(fc) - 0.6 * (hut - 1.5)
    return np.maximum(_uma_los(d2d, d3d, fc, hbs, hut), pln)


def p_los(d2d, model: str, hut: float = 1.5):
    d2d = np.asarray(d2d, dtype=float)
    if model == "rma":
        return np.where(d2d <= 10, 1.0, np.exp(-(d2d - 10) / 1000))
    # UMa, h_UT <= 13 m
    p = 18 / np.maximum(d2d, 18) + np.exp(-d2d / 63) * (1 - 18 / np.maximum(d2d, 18))
    return np.where(d2d <= 18, 1.0, p)


def pathloss(d2d, fc, hbs, hut, model: str, los):
    d2d = np.maximum(np.asarray(d2d, dtype=float), 10.0)
    d3d = np.sqrt(d2d ** 2 + (hbs - hut) ** 2)
    if model == "rma":
        return np.where(los, _rma_los(d2d, d3d, fc, hbs, hut), _rma_nlos(d2d, d3d, fc, hbs, hut))
    return np.where(los, _uma_los(d2d, d3d, fc, hbs, hut), _uma_nlos(d2d, d3d, fc, hbs, hut))


ENV_MODEL = {"urban": "uma", "station": "uma", "open": "rma", "desert": "rma", "mountain": "rma"}


def isd_m(cfg, env: str) -> float:
    """Inter-site distance: TR 38.913 HST layout on the line, TR 38.901 UMa in towns."""
    return cfg.radio.isd_urban_m if ENV_MODEL[env] == "uma" else cfg.radio.isd_m


# ------------------------------------------------------------------ Doppler
def doppler_hz(v_kmh, fc_ghz):
    """Maximum Doppler shift f_D = v f_c / c."""
    return np.asarray(v_kmh) / 3.6 * fc_ghz * 1e9 / C


def ici_ratio(v_kmh, fc_ghz, scs_khz, residual):
    """ICI-to-signal power ratio, (pi*eps)^2/3 with eps = residual*f_D/SCS.

    Small-offset approximation for OFDM (Moose 1994; equals the Li-Cimini
    2001 bound for a Jakes spectrum when residual = 1).
    """
    eps = residual * doppler_hz(v_kmh, fc_ghz) / (scs_khz * 1e3)
    return (np.pi * eps) ** 2 / 3


def noise_dbm(bw_hz, nf_db):
    return -174 + 10 * np.log10(bw_hz) + nf_db


# ---------------------------------------------------------- link geometry
def sinr_db(cfg, rng, y_m, lateral_m, env: str, terminal: str, direction: str,
            v_kmh=0.0, neighbour_load=None, shadow=None):
    """SINR of terminals at along-track coordinate y (serving site at y=0).

    terminal: 'tau' (roof relay), 'handset_train' (handset inside a carriage
    without relay), 'handset' (station/background user), 'wayside'
    (outdoor fixed railway device next to the track).
    Returns (sinr_db, serving_index). Vectorised over samples.
    """
    r = cfg.radio
    y = np.atleast_1d(np.asarray(y_m, dtype=float))
    lat = np.broadcast_to(np.asarray(lateral_m, dtype=float), y.shape)
    n = y.shape[0]
    model = ENV_MODEL[env]
    hbs = r.h_bs_urban_m if model == "uma" else r.h_bs_m
    hut = r.h_tau_m if terminal == "tau" else 1.5
    ks = np.arange(-r.n_interferers, r.n_interferers + 1)
    d2d = np.sqrt((y[:, None] - ks[None, :] * isd_m(cfg, env)) ** 2 + lat[:, None] ** 2)
    pl_los = p_los(d2d, model, hut)
    if env == "mountain":
        pl_los = pl_los * r.mountain_los_factor
    los = rng.random(d2d.shape) < pl_los
    pl = pathloss(d2d, r.fc_ghz, hbs, hut, model, los)
    sig = np.where(los, r.shadow_sigma_los_db, r.shadow_sigma_nlos_db)
    sh = shadow if shadow is not None else sig * rng.standard_normal(d2d.shape)
    extra = np.zeros(n)
    if terminal == "handset_train":
        extra += r.car_penetration_db
    elif terminal == "handset":   # station/background user, indoor share gets O2I loss
        extra += np.where(rng.random(n) < r.handset_indoor_share, r.handset_o2i_db, 0.0)

    bw = r.n_prb * 12 * r.scs_khz * 1e3
    if direction == "ul":         # power-limited UL: SNR over the allocated PRBs
        bw = min(r.ul_alloc_prb, r.n_prb) * 12 * r.scs_khz * 1e3
    if direction == "dl":
        g_rx = r.tau_gain_dbi if terminal == "tau" else 0.0
        nf = r.tau_nf_db if terminal == "tau" else r.ue_nf_db
        prx = r.bs_tx_dbm + r.bs_gain_dbi + g_rx - pl - sh - extra[:, None]
        noise = noise_dbm(bw, nf)
    else:
        ptx = r.tau_tx_dbm if terminal == "tau" else r.ue_tx_dbm
        g_tx = r.tau_gain_dbi if terminal == "tau" else 0.0
        prx = ptx + g_tx + r.bs_gain_dbi - pl - sh - extra[:, None]
        noise = noise_dbm(bw, r.bs_nf_db) + r.ul_iot_db

    serve = np.argmax(prx, axis=1)
    p_lin = 10 ** (prx / 10)
    s = p_lin[np.arange(n), serve]
    nl = r.neighbour_load if neighbour_load is None else neighbour_load
    if direction == "dl":
        interf = nl * (p_lin.sum(axis=1) - s)
    else:   # UL inter-cell interference folded into the IoT margin
        interf = 0.0
    ici = ici_ratio(v_kmh, r.fc_ghz, r.scs_khz, r.doppler_residual)
    sinr = s / (10 ** (noise / 10) + interf + s * ici)
    return 10 * np.log10(sinr), ks[serve]


def along_track_shadowing(n_steps: int, step_m: float, sigma: float, dcorr: float,
                          n_sites: int, rng, n_paths: int | None = None) -> np.ndarray:
    """Gudmundson (1991) shadowing, exponentially correlated along the track.

    Returns (n_steps, n_sites), or (n_paths, n_steps, n_sites) when n_paths is given.
    """
    shape = (n_paths or 1, n_sites)
    a = np.exp(-step_m / dcorr)
    b = sigma * np.sqrt(1 - a ** 2)
    out = np.empty((shape[0], n_steps, n_sites))
    out[:, 0] = sigma * rng.standard_normal(shape)
    for i in range(1, n_steps):
        out[:, i] = a * out[:, i - 1] + b * rng.standard_normal(shape)
    return out if n_paths else out[0]
