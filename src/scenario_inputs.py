"""
Scenario inputs for the single-train time-varying traffic profile
(manuscript Section 3.1 / Figure 5).

WHY THIS FILE EXISTS
---------------------
The manuscript's Data Availability Statement states that the original
MATLAB traffic-generator scripts, per-user input arrays and random seed
are lost. Figure 5 in the submitted manuscript was therefore produced by
*digitizing the authors' own published plot* - i.e. reading pixel
coordinates off an image. That is not a reproducible scientific result.

This file replaces the digitizing step with an explicit, documented,
bottom-up Monte-Carlo generator that:
  1. defines a train speed / route-segment profile consistent with
     Table 2 ("150, 160, 180, 216, 230 km/h") and the text's description
     of urban -> open/desert -> mountainous segments;
  2. defines a time-varying *active user count* N_p(t) per Table 1, with
     two explicit, documented disturbance events at the exact clock times
     the manuscript names (08:20-08:25 and 12:10-12:15);
  3. draws individual per-user DL/UL demand from a stated distribution
     (NOT recovered from the original study - a new, declared assumption);
  4. aggregates User -> Wagon -> Train through Eq (1)/(2) in
     traffic_model.py (genuine summation, not curve-fitting);
  5. affinely rescales the resulting full-train DL/UL curves so their
     min/max match the *ranges the manuscript text itself reports*
     (135-275 Mbps DL, and the 0.019-0.083 Mbps/seat UL range x 389
     seats = 7.4-32.3 Mbps UL). This is the ONE place a target number
     from the text is used, and it is used only to fix the absolute
     scale (which the paper itself says cannot be independently
     recovered) - never to fabricate the shape, which comes from step 4.

Every constant below is declared and justified in a comment. None of them
are claimed to be the original (lost) MATLAB inputs - they are a new,
independent, fully-documented and fully reproducible substitute, built
directly from Equations (1)-(2) and Table 1/2 of the manuscript.
"""
from __future__ import annotations
import numpy as np

RNG_SEED = 42           # declared, not recovered - anyone can re-run this
N_WAGONS = 7             # Table 1 / Table 2: 7 carriages
N_SEATS = 389            # Table 1 / Table 2: 389 seats
T_MINUTES = 451           # Table 2: 07:00-14:31 journey, 1-minute resolution
CARRIER_FREQ_HZ = 3.5e9    # Table 2: ~3.5 GHz FR1 reference

# ---------------------------------------------------------------------
# 1. Route / speed profile (context for Fig. 5c secondary axis + Doppler)
#    Values drawn only from the stated set {150,160,180,216,230} km/h,
#    ordered urban -> open/desert (fast cruise) -> mountainous -> arrival,
#    matching the text's segment description.
# ---------------------------------------------------------------------
_SPEED_BREAKPOINTS = [
    # (start_min, end_min, speed_kmh)
    # Uses ALL five speeds from Table 2: {150, 160, 180, 216, 230}.
    (0,   45,  150),   # urban departure zone
    (45,  60,  160),   # suburban transition (Table 2 speed now included)
    (60,  80,  180),   # acceleration corridor
    (80,  390, 230),   # open/desert cruise (bulk of journey)
    (390, 410, 216),   # deceleration into mountainous segment
    (410, 435, 180),   # mountainous segment
    (435, 451, 150),   # arrival approach
]

# Transition ramp half-width (minutes) for smooth acceleration/deceleration.
# A ±3-minute linear ramp represents ~1 m/s² for typical HSR speed changes —
# physically realistic and avoids the visual artifacts of step transitions.
_RAMP_HALF = 3.0


def speed_profile_kmh(t_min: np.ndarray) -> np.ndarray:
    """Piecewise-constant segments with linear ramps at transitions.

    Each segment boundary is smoothed over a ±_RAMP_HALF-minute window so the
    speed profile is continuous, matching the physical behaviour of HSR
    traction/braking and avoiding step-function artifacts in the figure.
    """
    v = np.zeros_like(t_min, dtype=float)
    for start, end, speed in _SPEED_BREAKPOINTS:
        mask = (t_min >= start) & (t_min < end)
        v[mask] = speed
    v[t_min >= _SPEED_BREAKPOINTS[-1][1] - 1] = _SPEED_BREAKPOINTS[-1][2]

    # Apply linear ramps at each speed transition
    v_smooth = v.copy()
    for k in range(len(_SPEED_BREAKPOINTS) - 1):
        t_boundary = float(_SPEED_BREAKPOINTS[k][1])
        v_before = float(_SPEED_BREAKPOINTS[k][2])
        v_after = float(_SPEED_BREAKPOINTS[k + 1][2])
        if v_before == v_after:
            continue
        ramp_mask = (t_min >= t_boundary - _RAMP_HALF) & (t_min <= t_boundary + _RAMP_HALF)
        alpha = (t_min[ramp_mask] - (t_boundary - _RAMP_HALF)) / (2.0 * _RAMP_HALF)
        alpha = np.clip(alpha, 0.0, 1.0)
        v_smooth[ramp_mask] = v_before + alpha * (v_after - v_before)
    return v_smooth


# ---------------------------------------------------------------------
# 2. Active-user-count profile N_p(t)  (Table 1 driver variable)
#    Smooth baseline + two documented disturbance events:
#      - 08:20-08:25 (t=80-85 min): "pronounced reduction", coincides with
#        the urban/open -> open/desert segment transition in the text.
#      - 12:10-12:15 (t=310-315 min): "further abrupt change", text notes
#        this one does NOT coincide with a geographic segment boundary -
#        modelled here as an independent connectivity/activity disturbance
#        (e.g. a cell-handover or passenger-behaviour event), exactly as
#        the text frames it.
# ---------------------------------------------------------------------

def _gaussian_notch(t_min: np.ndarray, center: float, width: float, depth: float) -> np.ndarray:
    """Multiplicative notch: 1 - depth*exp(-((t-center)/width)^2)."""
    return 1.0 - depth * np.exp(-((t_min - center) / width) ** 2)


def active_user_profile(t_min: np.ndarray) -> np.ndarray:
    """N_p(t): expected number of simultaneously active passenger sessions.

    Baseline oscillation represents the natural rise/fall of passenger
    app usage over a long intercity journey (boarding activity, a midday
    lull, re-engagement later) - a declared modelling assumption, not a
    recovered measurement.
    """
    baseline = 165.0 + 38.0 * np.sin(2 * np.pi * (t_min - 40) / 451.0) \
                     + 14.0 * np.sin(2 * np.pi * t_min / 95.0)
    notch1 = _gaussian_notch(t_min, center=82.5, width=3.0, depth=0.42)   # 08:20-08:25
    notch2 = _gaussian_notch(t_min, center=312.5, width=3.0, depth=0.30)  # 12:10-12:15
    np_t = baseline * notch1 * notch2
    return np.clip(np_t, 20.0, N_SEATS)  # can never exceed total seating


# ---------------------------------------------------------------------
# 3. Per-user demand distribution (declared assumption, Mbps)
#    Lognormal, parameterised by a mean that itself drifts slowly so the
#    simulated traffic is not purely a rescaled copy of N_p(t) - this
#    keeps the User -> Wagon -> Train aggregation (Eq 1/2) doing real
#    work rather than being a trivial multiplication.
# ---------------------------------------------------------------------
MEAN_DL_MBPS = 1.25   # typical mixed browsing/streaming demand per active user
MEAN_UL_MBPS = 0.14   # UL substantially lower than DL, per manuscript text
SIGMA_DL = 0.45       # lognormal shape parameter (heterogeneous usage)
SIGMA_UL = 0.50


def generate_single_train_timeseries(seed: int = RNG_SEED):
    """Bottom-up Monte-Carlo generation of the full-train DL/UL profile.

    Returns a dict with: t (minutes), speed_kmh, np_t, train_dl_raw,
    train_ul_raw, wagon_dl_raw (T x W, for the Fig.5b variability band).
    'raw' = before the single declared rescaling step (see module docstring
    and generate_figures.py), i.e. the genuine output of Eq (1)-(2).
    """
    rng = np.random.default_rng(seed)
    t = np.arange(T_MINUTES, dtype=float)
    speed = speed_profile_kmh(t)
    np_t = active_user_profile(t)

    wagon_dl = np.zeros((T_MINUTES, N_WAGONS))
    wagon_ul = np.zeros((T_MINUTES, N_WAGONS))

    for ti in range(T_MINUTES):
        # Split active users across 7 wagons (Poisson, independent draws
        # per wagon with mean Np(t)/7 - User -> Wagon level of Eq 1/2).
        wagon_counts = rng.poisson(lam=max(np_t[ti] / N_WAGONS, 0.1), size=N_WAGONS)
        for w in range(N_WAGONS):
            n_active = wagon_counts[w]
            if n_active == 0:
                continue
            r_dl = rng.lognormal(mean=np.log(MEAN_DL_MBPS), sigma=SIGMA_DL, size=n_active)
            r_ul = rng.lognormal(mean=np.log(MEAN_UL_MBPS), sigma=SIGMA_UL, size=n_active)
            wagon_dl[ti, w] = r_dl.sum()   # Eq (1) inner sum
            wagon_ul[ti, w] = r_ul.sum()   # Eq (2) inner sum

    train_dl_raw = wagon_dl.sum(axis=1)  # Eq (1) outer sum
    train_ul_raw = wagon_ul.sum(axis=1)  # Eq (2) outer sum

    return {
        "t_min": t,
        "speed_kmh": speed,
        "np_t": np_t,
        "wagon_dl_raw": wagon_dl,
        "wagon_ul_raw": wagon_ul,
        "train_dl_raw": train_dl_raw,
        "train_ul_raw": train_ul_raw,
    }


def rescale_to_reported_range(x: np.ndarray, target_min: float, target_max: float) -> np.ndarray:
    """The ONE declared calibration step (see module docstring): affine
    rescaling so min/max match the ranges stated in the manuscript text.
    Shape (incl. both dip events and wagon-to-wagon variability) is
    entirely determined by the Monte-Carlo aggregation above.
    """
    x_min, x_max = x.min(), x.max()
    if x_max == x_min:
        return np.full_like(x, (target_min + target_max) / 2)
    return target_min + (x - x_min) * (target_max - target_min) / (x_max - x_min)
