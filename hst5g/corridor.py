"""Train kinematics along the modelled journey.

Builds a 1-s speed profile from cruise segments with a finite traction /
braking rate, the resulting position along the line, the six operating
states (stationary, departing, accelerating, cruising, decelerating,
arriving) and the radio environment of each second.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

STATES = ("stationary", "departing", "accelerating", "cruising", "decelerating", "arriving")
ENVIRONMENTS = ("urban", "open", "desert", "mountain", "station")
KMH = 1 / 3.6


@dataclass
class Kinematics:
    t_s: np.ndarray          # time since departure [s]
    v_ms: np.ndarray         # speed [m/s]
    x_m: np.ndarray          # distance travelled [m]
    state: np.ndarray        # index into STATES
    env: np.ndarray          # index into ENVIRONMENTS
    stop_minutes: list       # minute indices at which an intermediate stop begins

    @property
    def v_kmh(self) -> np.ndarray:
        return self.v_ms * 3.6

    def per_minute(self, arr: np.ndarray, how: str = "mean") -> np.ndarray:
        n = len(arr) // 60
        a = arr[: n * 60].reshape(n, 60)
        return a.mean(axis=1) if how == "mean" else a[:, 0]


def _target_speed(cfg) -> tuple[np.ndarray, np.ndarray, list]:
    dur = int(cfg.journey.duration_min * 60)
    target = np.zeros(dur)
    env = np.zeros(dur, dtype=int)
    stops = []
    for start, end, kmh, name in cfg.journey.segments:
        s, e = int(start * 60), int(end * 60)
        target[s:e] = kmh * KMH
        env[s:e] = ENVIRONMENTS.index(name)
        if kmh == 0 and start > 0:
            stops.append(int(start))
    target[0] = 0.0
    target[-1] = 0.0
    return target, env, stops


def build(cfg) -> Kinematics:
    target, env, stops = _target_speed(cfg)
    a = cfg.journey.accel_ms2 * cfg.simulation.dt_radio_s
    n = len(target)
    fwd = np.empty(n)
    fwd[0] = 0.0
    for i in range(1, n):                      # traction limit
        fwd[i] = min(target[i], fwd[i - 1] + a)
    bwd = np.empty(n)
    bwd[-1] = 0.0
    for i in range(n - 2, -1, -1):             # braking limit (look-ahead)
        bwd[i] = min(target[i], bwd[i + 1] + a)
    v = np.minimum(fwd, bwd)
    x = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1]) * cfg.simulation.dt_radio_s)])

    dv = np.gradient(v)
    state = np.full(n, STATES.index("cruising"))
    state[dv > 1e-6] = STATES.index("accelerating")
    state[dv < -1e-6] = STATES.index("decelerating")
    still = v < 0.1
    state[still] = STATES.index("stationary")
    # departing / arriving: the first / last 60 s of motion around a standstill
    edges = np.flatnonzero(np.diff(still.astype(int)))
    for e in edges:
        if still[e] and not still[e + 1]:          # leaves a stop
            state[e + 1: e + 61] = STATES.index("departing")
        elif not still[e] and still[e + 1]:        # reaches a stop
            state[max(0, e - 59): e + 1] = STATES.index("arriving")
    env = np.where(still, ENVIRONMENTS.index("station"), env)
    return Kinematics(np.arange(n) * cfg.simulation.dt_radio_s, v, x, state, env, stops)


def state_shares(kin: Kinematics) -> dict:
    return {s: float(np.mean(kin.state == i)) for i, s in enumerate(STATES)}
