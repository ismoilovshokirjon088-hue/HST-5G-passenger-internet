"""Serving-cell scenarios (Eq. 3) evaluated bottom-up with Monte Carlo.

Every source of a scenario is generated, not entered as a total:
  - HST: drawn from the simulated journey (user -> wagon -> train), so two
    trains in a cell are two independent draws (statistical multiplexing);
  - conventional train: handsets inside the carriages, no onboard relay;
  - station and background users: individual handsets dropped in the cell;
  - wayside railway IoT: constant rate.
Each source gets the spectral efficiency of its own link, and the cell
utilisation is the sum of the bandwidth each source needs (Eq. 4).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import channel, delay, linkmodel, resources, traffic

SCENARIOS = {
    "S1": {"label": "Single HST", "env": "desert", "hst_kmh": ["line"], "conv": 0,
           "station": None, "background": "rural"},
    "S2": {"label": "Two HSTs", "env": "desert", "hst_kmh": ["line", "line"], "conv": 0,
           "station": None, "background": "rural"},
    "S3": {"label": "HST + conventional", "env": "desert", "hst_kmh": ["line"], "conv": 1,
           "station": None, "background": "rural"},
    "S4": {"label": "HST at station peak", "env": "station", "hst_kmh": ["dwell"], "conv": 0,
           "station": "peak", "background": "urban"},
    "S5": {"label": "High load (2 HSTs at station peak)", "env": "station", "hst_kmh": ["dwell", "pass"],
           "conv": 0, "station": "peak", "background": "urban"},
}


@dataclass
class ScenarioResult:
    key: str
    label: str
    offered_dl: dict = field(default_factory=dict)   # source -> samples [Mbit/s]
    offered_ul: dict = field(default_factory=dict)
    bw_dl: dict = field(default_factory=dict)        # source -> required bandwidth samples [MHz]
    bw_ul: dict = field(default_factory=dict)
    rho_dl: np.ndarray | None = None
    rho_ul: np.ndarray | None = None
    rho_dl_ref_nominal: np.ndarray | None = None
    rho_dl_ref_tdd: np.ndarray | None = None

    def total(self, direction="dl"):
        d = self.offered_dl if direction == "dl" else self.offered_ul
        return np.sum(list(d.values()), axis=0)


def _speed(cfg, tag):
    c = cfg.cell
    return {"line": c.hst_line_kmh, "dwell": c.hst_station_kmh[0], "pass": c.hst_station_kmh[1]}[tag]


def _users_se(cfg, rng, n_users, m, env, terminal, direction, v_kmh=0.0, on_track=False):
    """Spectral efficiency of n_users handsets in each of m snapshots, shape (m, n_users)."""
    r = cfg.radio
    tot = m * n_users
    half = channel.isd_m(cfg, env) / 2
    y = rng.uniform(-half, half, tot)
    if on_track:
        lat = np.full(tot, r.track_offset_m)
    else:
        u = rng.uniform(-r.user_spread_m, r.user_spread_m, tot)
        lat = np.abs(u - r.track_offset_m)
    snr, _ = channel.sinr_db(cfg, rng, y, lat, env, terminal, direction, v_kmh)
    se = linkmodel.effective_se(cfg, snr, direction, terminal)
    return se.reshape(m, n_users)


def _handset_group(cfg, rng, n_users, m, env, terminal, v_kmh=0.0, on_track=False):
    """Offered rate and required bandwidth of a group of handsets."""
    out = {}
    avail = linkmodel.handover_availability(cfg, v_kmh, channel.isd_m(cfg, env))
    for d in ("dl", "ul"):
        if n_users == 0:
            out[d] = (np.zeros(m), np.zeros(m))
            continue
        rates = traffic.per_user_samples(cfg, m * n_users, rng, d).reshape(m, n_users)
        se = _users_se(cfg, rng, n_users, m, env, terminal, d, v_kmh, on_track)
        served = se > 0
        rate = np.where(served, rates, 0.0)          # users in outage offer no served load
        bw = np.where(served, rates / np.maximum(se * avail, 1e-9), 0.0)
        out[d] = (rate.sum(axis=1), bw.sum(axis=1))
    return out


def _train_draws(train: traffic.TrainTraffic, m, rng):
    R, T = train.train_dl.shape
    i, t = rng.integers(0, R, m), rng.integers(0, T, m)
    return train.train_dl[i, t], train.train_ul[i, t]


def _tau_se(cfg, rng, m, env, v_kmh, direction):
    """Spectral efficiency seen by the train relay (TAU).

    A moving train crosses the cell in ISD/v seconds (about 27 s at 230 km/h),
    shorter than the 60 s traffic step, so its traffic is served at every
    position of the crossing. The bandwidth it needs is then
    R / SE_h, where SE_h is the harmonic mean of SE over the crossing, with
    along-track shadowing correlated as in Gudmundson (1991). A train dwelling
    at a platform is served at one position (snapshot).
    """
    r = cfg.radio
    half = channel.isd_m(cfg, env) / 2
    if v_kmh <= 0:
        p = cfg.cell.platform_offset_m
        y = rng.uniform(-p, p, m)
        snr, _ = channel.sinr_db(cfg, rng, y, r.track_offset_m, env, "tau", direction, v_kmh)
        return linkmodel.effective_se(cfg, snr, direction, "tau")
    k = int(cfg.cell.crossing_points)
    y = np.tile(np.linspace(-half, half, k), m)
    step = 2 * half / (k - 1)
    n_sites = 2 * r.n_interferers + 1
    sig = r.shadow_sigma_nlos_db
    sh = channel.along_track_shadowing(k, step, sig, r.shadow_dcorr_m, n_sites, rng,
                                       n_paths=m).reshape(m * k, n_sites)
    snr, _ = channel.sinr_db(cfg, rng, y, r.track_offset_m, env, "tau", direction, v_kmh, shadow=sh)
    se = linkmodel.effective_se(cfg, snr, direction, "tau").reshape(m, k)
    inv = np.where(se > 0, 1 / np.maximum(se, 1e-9), np.inf)
    return 1 / inv.mean(axis=1)


def run_scenario(cfg, key: str, train: traffic.TrainTraffic, seed: int = 0,
                 m: int | None = None) -> ScenarioResult:
    spec = SCENARIOS[key]
    m = int(m or cfg.cell.n_samples)
    rng = np.random.default_rng([cfg.simulation.seed, seed, list(SCENARIOS).index(key)])
    res = ScenarioResult(key, spec["label"])
    env = spec["env"]

    for n, tag in enumerate(spec["hst_kmh"], start=1):
        v = _speed(cfg, tag)
        dl, ul = _train_draws(train, m, rng)
        avail = linkmodel.handover_availability(cfg, v, channel.isd_m(cfg, env))
        se_dl = _tau_se(cfg, rng, m, env, v, "dl")
        se_ul = _tau_se(cfg, rng, m, env, v, "ul")
        name = f"HST{n}" if len(spec["hst_kmh"]) > 1 else "HST"
        res.offered_dl[name], res.offered_ul[name] = dl, ul
        res.bw_dl[name] = dl / np.maximum(se_dl * avail, 1e-9)
        res.bw_ul[name] = ul / np.maximum(se_ul * avail, 1e-9)

    if spec["conv"]:
        c = cfg.cell
        occ = rng.binomial(c.conv_train_seats, cfg.train.load_factor, m)
        act = rng.binomial(occ, float(np.mean(train.activity)))
        n_users = int(np.round(np.mean(act)))
        g = _handset_group(cfg, rng, n_users, m, env, "handset_train", c.conv_train_kmh, on_track=True)
        res.offered_dl["Conventional train"], res.bw_dl["Conventional train"] = g["dl"]
        res.offered_ul["Conventional train"], res.bw_ul["Conventional train"] = g["ul"]

    if spec["station"]:
        n_st = getattr(cfg.cell, f"station_users_{spec['station']}")
        g = _handset_group(cfg, rng, n_st, m, env, "handset")
        res.offered_dl["Station users"], res.bw_dl["Station users"] = g["dl"]
        res.offered_ul["Station users"], res.bw_ul["Station users"] = g["ul"]

    n_bg = getattr(cfg.cell, f"background_users_{spec['background']}")
    g = _handset_group(cfg, rng, n_bg, m, env, "handset")
    res.offered_dl["Background users"], res.bw_dl["Background users"] = g["dl"]
    res.offered_ul["Background users"], res.bw_ul["Background users"] = g["ul"]

    iot_dl, iot_ul = cfg.cell.wayside_iot_mbps
    se_w_dl = _users_se(cfg, rng, 1, 2000, env, "wayside", "dl", on_track=True)
    se_w_ul = _users_se(cfg, rng, 1, 2000, env, "wayside", "ul", on_track=True)
    se_iot_dl = float(np.mean(se_w_dl[se_w_dl > 0]))   # mean over served positions
    se_iot = float(np.mean(se_w_ul[se_w_ul > 0]))
    res.offered_dl["Railway IoT"] = np.full(m, iot_dl)
    res.offered_ul["Railway IoT"] = np.full(m, iot_ul)
    res.bw_dl["Railway IoT"] = np.full(m, iot_dl / max(se_iot_dl, 1e-9))
    res.bw_ul["Railway IoT"] = np.full(m, iot_ul / max(se_iot, 1e-9))

    res.rho_dl = resources.utilisation(np.sum(list(res.bw_dl.values()), axis=0), cfg, "dl")
    res.rho_ul = resources.utilisation(np.sum(list(res.bw_ul.values()), axis=0), cfg, "ul")
    tot_dl = res.total("dl")
    se_ref = cfg.cell.se_reference
    res.rho_dl_ref_nominal = tot_dl / (se_ref * resources.nominal_bw_mhz(cfg))
    res.rho_dl_ref_tdd = tot_dl / resources.capacity_mbps(cfg, se_ref, "dl")
    return res


def run_all(cfg, train, keys=None, m=None) -> dict:
    return {k: run_scenario(cfg, k, train, m=m) for k in (keys or SCENARIOS)}


def summary_row(cfg, res: ScenarioResult) -> dict:
    def q(x, p):
        return float(np.percentile(x, p))
    tot_dl, tot_ul = res.total("dl"), res.total("ul")
    rho_dl_mean, rho_ul_mean = float(np.mean(res.rho_dl)), float(np.mean(res.rho_ul))
    a_dl, a_ul = resources.tdd_fractions(cfg.radio.tdd_pattern)
    bw = resources.nominal_bw_mhz(cfg)
    # mean delivered spectral efficiency of the cell = offered / required bandwidth
    se_cell_dl = float(np.mean(tot_dl) / np.mean(np.sum(list(res.bw_dl.values()), axis=0)))
    se_cell_ul = float(np.mean(tot_ul) / np.mean(np.sum(list(res.bw_ul.values()), axis=0)))
    cap_dl = se_cell_dl * a_dl * bw
    cap_ul = se_cell_ul * a_ul * bw
    pattern = cfg.radio.tdd_pattern
    align_dl = delay.tdd_alignment_ms(pattern, cfg.radio.scs_khz, "dl")
    align_ul = delay.tdd_alignment_ms(pattern, cfg.radio.scs_khz, "ul")
    return {
        "scenario": res.key, "label": res.label,
        "dl_mean": float(np.mean(tot_dl)), "dl_p95": q(tot_dl, 95),
        "ul_mean": float(np.mean(tot_ul)), "ul_p95": q(tot_ul, 95),
        "se_cell_dl": se_cell_dl, "se_cell_ul": se_cell_ul,
        "rho_dl_mean": rho_dl_mean, "rho_dl_p95": q(res.rho_dl, 95),
        "rho_ul_mean": rho_ul_mean, "rho_ul_p95": q(res.rho_ul, 95),
        "p_overload_dl": float(np.mean(res.rho_dl > 1)), "p_overload_ul": float(np.mean(res.rho_ul > 1)),
        "rho_dl_ref_nominal": float(np.mean(res.rho_dl_ref_nominal)),
        "rho_dl_ref_tdd": float(np.mean(res.rho_dl_ref_tdd)),
        "delay_dl_ms": float(delay.wait_kingman(rho_dl_mean, cap_dl, cfg) + align_dl),
        "delay_ul_ms": float(delay.wait_kingman(rho_ul_mean, cap_ul, cfg) + align_ul),
    }
