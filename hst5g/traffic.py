"""Hierarchical passenger traffic: user -> wagon -> train (Eqs. 1-2).

Each seat carries a passenger (occupancy changes only at stops). A seated
passenger is either active or idle (two-state Markov chain whose stationary
probability is the activity ratio a(t)). An active passenger offers a
lognormal rate whose log follows an AR(1) process, so sessions persist
from one minute to the next. Wagon-level traffic is limited by the
onboard Wi-Fi capacity of that car, which makes the wagon level a real
bottleneck rather than an accounting step. Operational railway traffic
(CCTV, telemetry) joins at the train gateway, not through passenger Wi-Fi.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import corridor


def lognormal_params(mean: float, cv: float) -> tuple[float, float]:
    s2 = np.log1p(cv ** 2)
    return np.log(mean) - s2 / 2, np.sqrt(s2)


def activity_profile(cfg, kin: corridor.Kinematics) -> np.ndarray:
    """a(t): share of seated passengers with an active session, per minute."""
    p = cfg.passenger
    t = np.arange(int(cfg.journey.duration_min))
    a = p.activity_floor + (p.activity_peak - p.activity_floor) * (1 - np.exp(-t / (p.activity_ramp_min / 3)))
    at_station = kin.per_minute((kin.state == corridor.STATES.index("stationary")).astype(float)) > 0.5
    a = np.where(at_station, a * p.stop_activity, a)
    return np.clip(a, 0.0, 1.0)


@dataclass
class TrainTraffic:
    minutes: np.ndarray        # (T,)
    seats_occupied: np.ndarray # (R, T, W)
    active: np.ndarray         # (R, T, W) active users per wagon
    wagon_dl_off: np.ndarray   # (R, T, W) offered DL per wagon [Mbit/s]
    wagon_ul_off: np.ndarray
    wagon_dl_del: np.ndarray   # delivered through the car Wi-Fi
    wagon_ul_del: np.ndarray
    train_dl: np.ndarray       # (R, T) train-to-ground DL (delivered + telemetry)
    train_ul: np.ndarray       # (R, T) train-to-ground UL (delivered + CCTV + telemetry)
    activity: np.ndarray       # (T,)

    @property
    def train_dl_offered(self) -> np.ndarray:
        return self.wagon_dl_off.sum(axis=2)

    @property
    def wifi_limited_share(self) -> float:
        """Share of (run, minute, wagon) samples in which the car Wi-Fi caps traffic."""
        return float(np.mean(self.wagon_dl_del < self.wagon_dl_off - 1e-9))


def simulate_train(cfg, kin: corridor.Kinematics, n_runs: int | None = None,
                   seed: int | None = None, seats_per_wagon=None) -> TrainTraffic:
    tr, p, j = cfg.train, cfg.passenger, cfg.journey
    R = int(n_runs or cfg.simulation.n_runs)
    T = int(j.duration_min)
    spw = np.asarray(seats_per_wagon if seats_per_wagon is not None else tr.seats_per_wagon)
    W, S = len(spw), int(spw.sum())
    wagon_of_seat = np.repeat(np.arange(W), spw)
    rng = np.random.default_rng(seed if seed is not None else cfg.simulation.seed)

    a = activity_profile(cfg, kin)
    stops = set(kin.stop_minutes)
    mu_d, sd_d = lognormal_params(p.dl_mean_mbps, p.dl_cv)
    mu_u, sd_u = lognormal_params(p.ul_mean_mbps, p.ul_cv)
    r = p.ar1_rho
    innov = np.sqrt(1 - r ** 2)

    occ = rng.random((R, S)) < tr.load_factor
    on = rng.random((R, S)) < a[0]
    zd = rng.standard_normal((R, S))
    zu = rng.standard_normal((R, S))

    occ_w = np.zeros((R, T, W))
    act_w = np.zeros((R, T, W))
    dl_w = np.zeros((R, T, W))
    ul_w = np.zeros((R, T, W))
    onehot = np.zeros((S, W))
    onehot[np.arange(S), wagon_of_seat] = 1.0

    for t in range(T):
        if t in stops:                                    # alight / board
            alight = occ & (rng.random((R, S)) < j.stop_alight)
            board = (~occ) & (rng.random((R, S)) < j.stop_board)
            occ = (occ & ~alight) | board
            on &= occ
        if t > 0:                                         # session persistence
            at = a[t]
            p01, p10 = at * (1 - r), (1 - at) * (1 - r)
            u = rng.random((R, S))
            on = np.where(on, u >= p10, u < p01)
            zd = r * zd + innov * rng.standard_normal((R, S))
            zu = r * zu + innov * rng.standard_normal((R, S))
        active = on & occ
        rd = np.where(active, np.exp(mu_d + sd_d * zd), 0.0)
        ru = np.where(active, np.exp(mu_u + sd_u * zu), 0.0)
        occ_w[:, t] = occ.astype(float) @ onehot
        act_w[:, t] = active.astype(float) @ onehot
        dl_w[:, t] = rd @ onehot
        ul_w[:, t] = ru @ onehot

    # Wi-Fi bottleneck per car: DL+UL share one AP capacity
    tot = dl_w + ul_w
    scale = np.minimum(1.0, tr.wifi_cap_mbps / np.maximum(tot, 1e-12))
    dl_del, ul_del = dl_w * scale, ul_w * scale
    tel_dl, tel_ul = tr.telemetry_mbps
    train_dl = dl_del.sum(axis=2) + tel_dl
    train_ul = ul_del.sum(axis=2) + tel_ul + tr.cctv_ul_mbps
    return TrainTraffic(np.arange(T), occ_w, act_w, dl_w, ul_w, dl_del, ul_del,
                        train_dl, train_ul, a)


def per_user_samples(cfg, n: int, rng: np.random.Generator, direction: str = "dl") -> np.ndarray:
    """Independent per-user rates for non-train sources (station, background)."""
    p = cfg.passenger
    m, cv = (p.dl_mean_mbps, p.dl_cv) if direction == "dl" else (p.ul_mean_mbps, p.ul_cv)
    mu, sd = lognormal_params(m, cv)
    return np.exp(mu + sd * rng.standard_normal(n))


def multiplexing_gain(samples_parts: list[np.ndarray], q: float = 95) -> float:
    """Sum of per-part q-quantiles divided by the q-quantile of the sum (>= 1).

    samples_parts: list of equally shaped sample arrays (e.g. wagons, trains).
    """
    parts = np.stack([np.ravel(s) for s in samples_parts])
    return float(np.percentile(parts, q, axis=1).sum() / np.percentile(parts.sum(axis=0), q))
