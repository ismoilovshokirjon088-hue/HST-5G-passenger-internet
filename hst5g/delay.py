"""Queueing delay of aggregated traffic.

Analytical part: M/G/1 waiting time (Pollaczek-Khinchine) for Poisson
packet arrivals and the Kingman G/G/1 approximation for burstier
arrivals (squared CV c_a^2 > 1). Service times follow the IMIX packet
size mix (RFC 6985) at the resource rate that remains for the traffic.
A TDD frame adds the mean wait for the next transmission opportunity in
the given direction. A discrete-event FIFO simulation (Lindley
recursion) checks the analytical formulas and Little's law.
"""
from __future__ import annotations

import numpy as np

from .resources import SPECIAL, SYMBOLS_PER_SLOT


def packet_moments(cfg) -> tuple[float, float]:
    """E[L], E[L^2] of the IMIX packet size in bits."""
    sizes = np.asarray(cfg.queue.imix_bytes, float) * 8
    w = np.asarray(cfg.queue.imix_weights, float)
    w = w / w.sum()
    return float(np.sum(w * sizes)), float(np.sum(w * sizes ** 2))


def wait_kingman(rho, capacity_mbps, cfg, ca2: float = 1.0):
    """Mean queueing delay [ms]. ca2 = 1 gives the exact M/G/1 (P-K) value."""
    el, el2 = packet_moments(cfg)
    c = np.asarray(capacity_mbps, float) * 1e6
    es = el / c
    cs2 = el2 / el ** 2 - 1
    rho = np.asarray(rho, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        w = np.where(rho < 1, rho / (1 - rho) * (ca2 + cs2) / 2 * es, np.inf)
    return w * 1e3


def tdd_alignment_ms(pattern: str, scs_khz: float, direction: str = "dl") -> float:
    """Mean wait from a uniform arrival instant to the next symbol of `direction`."""
    sym = []
    for s in pattern:
        if s == "D":
            sym += ["D"] * SYMBOLS_PER_SLOT
        elif s == "U":
            sym += ["U"] * SYMBOLS_PER_SLOT
        else:
            sym += ["D"] * SPECIAL["D"] + ["G"] * SPECIAL["G"] + ["U"] * SPECIAL["U"]
    want = "D" if direction == "dl" else "U"
    t_sym = 1e-3 / (SYMBOLS_PER_SLOT * scs_khz / 15)
    n = len(sym)
    waits = []
    for i in range(n):                     # arrival uniformly inside symbol i
        if sym[i] == want:
            waits.append(0.0)
            continue
        j = 1
        while sym[(i + j) % n] != want:
            j += 1
        waits.append((j - 0.5) * t_sym)
    return float(np.mean(waits) * 1e3)


def simulate_fifo(rho: float, capacity_mbps: float, cfg, n_pkts: int = 200_000,
                  seed: int = 1, ca2: float = 1.0) -> dict:
    """FIFO queue by Lindley recursion; gamma inter-arrivals with SCV ca2."""
    rng = np.random.default_rng(seed)
    sizes = np.asarray(cfg.queue.imix_bytes, float) * 8
    w = np.asarray(cfg.queue.imix_weights, float)
    w /= w.sum()
    s = rng.choice(sizes, size=n_pkts, p=w) / (capacity_mbps * 1e6)
    lam = rho / s.mean()
    shape = 1.0 / ca2
    a = rng.gamma(shape, 1.0 / (shape * lam), size=n_pkts)
    wq = np.zeros(n_pkts)
    for i in range(1, n_pkts):
        wq[i] = max(0.0, wq[i - 1] + s[i - 1] - a[i])
    burn = n_pkts // 10
    t_arr = np.cumsum(a)[burn:]
    wq, s_ = wq[burn:], s[burn:]
    sojourn = wq + s_
    t_dep = t_arr + sojourn
    t0, t1 = t_arr[0], t_arr[-1]
    # time-average number in system from the event sweep (independent of Little)
    ev_t = np.concatenate([t_arr, t_dep])
    ev_d = np.concatenate([np.ones_like(t_arr), -np.ones_like(t_dep)])
    order = np.argsort(ev_t, kind="stable")
    ev_t, n_sys = ev_t[order], np.cumsum(ev_d[order])
    keep = (ev_t >= t0) & (ev_t <= t1)
    ev_t, n_sys = ev_t[keep], n_sys[keep]
    l_direct = float(np.sum(n_sys[:-1] * np.diff(ev_t)) / (t1 - t0))
    lam_hat = (len(t_arr) - 1) / (t1 - t0)
    l_little = float(lam_hat * sojourn.mean())          # Little: L = lambda * W
    return {"wq_ms": float(wq.mean() * 1e3), "l_little": l_little,
            "l_direct": l_direct, "rho_hat": float(s_.sum() / (t1 - t0))}
