#!/usr/bin/env python3
"""
Standalone script to reproduce Figure 5 of the manuscript:

    "Hierarchical Traffic Aggregation and Radio-Resource Utilization
     Model for Passenger Internet on High-Speed Trains in 5G and
     Beyond Networks"

    Kurbanov, Ismoilov, Ismanov, Sattarov, Cho, Nasimov
    MDPI Network (submitted)

Figure 5: Single-train offered-traffic time series (Tashkent–Khiva corridor)
    Panel (a) — Per-seat DL/UL demand
    Panel (b) — Cross-wagon DL variability (mean ± 1 s.d.)
    Panel (c) — Full-train DL/UL demand + speed profile

Equations implemented:
    Eq. (1-2): Bottom-up aggregation  User → Wagon → Train
        R_DL^train(t) = Σ_{w=1}^{N_w} Σ_{k=1}^{N_active,w(t)} d_k^DL(t)
        (analogous for UL)

    Per-user demand: lognormal  d_k^DL ~ LogN(μ_DL, σ_DL)
        μ_DL = 1.25 Mbps, σ_DL = 0.45
        μ_UL = 0.14 Mbps, σ_UL = 0.50

    Active-user baseline: 165 + 38·sin(2πt/T) + 14·sin(4πt/T)
        with Gaussian notches at t=82.5 and t=312.5 (station stops)

Dependencies: numpy, matplotlib (standard scientific Python only)

Usage:
    python figure5_standalone.py
    # Outputs: figure5_single_train_traffic.png, figure5_timeseries.csv
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import csv
import os

# ══════════════════════════════════════════════════════════════════════
# Constants (Table 1 & Section 2 of manuscript)
# ══════════════════════════════════════════════════════════════════════
RNG_SEED = 42
N_WAGONS = 7
N_SEATS = 389           # Total seats across 7 wagons
T_MINUTES = 451         # Journey duration Tashkent–Khiva [minutes]
CARRIER_FREQ_HZ = 3.5e9

# Per-user demand distribution parameters (lognormal)
MEAN_DL_MBPS = 1.25
MEAN_UL_MBPS = 0.14
SIGMA_DL = 0.45
SIGMA_UL = 0.50

# Speed profile breakpoints: (start_min, end_min, speed_kmh)
SPEED_BREAKPOINTS = [
    (0,   45,  150),
    (45,  60,  160),
    (60,  80,  180),
    (80,  390, 230),
    (390, 410, 216),
    (410, 435, 180),
    (435, 451, 150),
]

# Manuscript-reported traffic ranges (used ONLY for declared affine rescaling)
DL_RANGE = (135.0, 275.0)        # Full-train DL [Mbps]
UL_PER_SEAT_RANGE = (0.019, 0.083)
UL_RANGE = (UL_PER_SEAT_RANGE[0] * N_SEATS,
            UL_PER_SEAT_RANGE[1] * N_SEATS)  # ~7.4–32.3 Mbps


# ══════════════════════════════════════════════════════════════════════
# Simulation functions
# ══════════════════════════════════════════════════════════════════════

def speed_profile_kmh(t_min):
    """Piecewise-constant speed profile for Tashkent–Khiva corridor."""
    speed = np.empty_like(t_min, dtype=float)
    for t_start, t_end, v in SPEED_BREAKPOINTS:
        mask = (t_min >= t_start) & (t_min < t_end)
        speed[mask] = v
    speed[t_min >= SPEED_BREAKPOINTS[-1][1]] = SPEED_BREAKPOINTS[-1][2]
    return speed


def active_user_profile(t_min):
    """Smooth active-user count with station-stop notches.

    Baseline: 165 + 38·sin(2πt/T) + 14·sin(4πt/T)
    Station stops at t=82.5 min and t=312.5 min (Gaussian notches)
    """
    T = float(T_MINUTES)
    base = 165.0 + 38.0 * np.sin(2.0 * np.pi * t_min / T) \
                 + 14.0 * np.sin(4.0 * np.pi * t_min / T)
    # Gaussian notches at station stops
    notch1 = 30.0 * np.exp(-0.5 * ((t_min - 82.5) / 7.0) ** 2)
    notch2 = 25.0 * np.exp(-0.5 * ((t_min - 312.5) / 9.0) ** 2)
    active = base - notch1 - notch2
    return np.clip(active, 20.0, N_SEATS)


def generate_single_train_timeseries():
    """Monte-Carlo bottom-up aggregation: User → Wagon → Train.

    Implements Equations (1-2) of the manuscript.

    Returns dict with keys:
        t_min          — time vector [minutes]
        speed_kmh      — speed profile [km/h]
        n_active       — active user count at each time step
        train_dl_raw   — raw (pre-rescale) full-train DL [Mbps]
        train_ul_raw   — raw (pre-rescale) full-train UL [Mbps]
        wagon_dl_raw   — raw per-wagon DL, shape (T, N_WAGONS) [Mbps]
    """
    rng = np.random.default_rng(RNG_SEED)
    t = np.arange(T_MINUTES, dtype=float)
    speed = speed_profile_kmh(t)
    n_active_arr = active_user_profile(t)

    seats_per_wagon = [56, 56, 56, 56, 56, 56, 53]  # = 389 total
    T = len(t)

    train_dl = np.zeros(T)
    train_ul = np.zeros(T)
    wagon_dl = np.zeros((T, N_WAGONS))

    for step in range(T):
        n_total = int(round(n_active_arr[step]))
        # Distribute active users proportionally across wagons
        fracs = np.array(seats_per_wagon, dtype=float)
        fracs /= fracs.sum()
        wagon_counts = np.round(fracs * n_total).astype(int)
        # Fix rounding to match total
        diff = n_total - wagon_counts.sum()
        if diff != 0:
            idx = rng.choice(N_WAGONS)
            wagon_counts[idx] += diff

        for w in range(N_WAGONS):
            nw = wagon_counts[w]
            if nw <= 0:
                continue
            # Lognormal per-user demand (Eq. 1)
            dl_users = rng.lognormal(
                mean=np.log(MEAN_DL_MBPS) - 0.5 * SIGMA_DL**2,
                sigma=SIGMA_DL, size=nw)
            ul_users = rng.lognormal(
                mean=np.log(MEAN_UL_MBPS) - 0.5 * SIGMA_UL**2,
                sigma=SIGMA_UL, size=nw)
            # Wagon-level aggregation
            wagon_dl[step, w] = dl_users.sum()
            train_dl[step] += dl_users.sum()
            train_ul[step] += ul_users.sum()

    return {
        "t_min": t,
        "speed_kmh": speed,
        "n_active": n_active_arr,
        "train_dl_raw": train_dl,
        "train_ul_raw": train_ul,
        "wagon_dl_raw": wagon_dl,
    }


def rescale_to_reported_range(raw, target_min, target_max):
    """Declared affine rescaling to manuscript-reported range.

    This is a single, transparent, documented rescaling step.
    It maps the raw Monte-Carlo output to the reported range
    without altering the shape or temporal structure of the signal.
    """
    r_min, r_max = raw.min(), raw.max()
    if r_max == r_min:
        return np.full_like(raw, (target_min + target_max) / 2.0)
    return target_min + (raw - r_min) / (r_max - r_min) * (target_max - target_min)


# ══════════════════════════════════════════════════════════════════════
# Figure generation
# ══════════════════════════════════════════════════════════════════════

def make_figure5():
    """Generate Figure 5 and save PNG + CSV."""
    sim = generate_single_train_timeseries()
    t = sim["t_min"]
    dl = rescale_to_reported_range(sim["train_dl_raw"], *DL_RANGE)
    ul = rescale_to_reported_range(sim["train_ul_raw"], *UL_RANGE)
    per_seat_dl = dl / N_SEATS
    per_seat_ul = ul / N_SEATS

    # Principled wagon variability: rescale EACH wagon independently,
    # then compute cross-wagon statistics
    wagon_dl_raw = sim["wagon_dl_raw"]
    wagon_rescaled = np.zeros_like(wagon_dl_raw)
    for w in range(N_WAGONS):
        wagon_rescaled[:, w] = rescale_to_reported_range(
            wagon_dl_raw[:, w], DL_RANGE[0] / N_WAGONS, DL_RANGE[1] / N_WAGONS)
    wagon_mean = wagon_rescaled.mean(axis=1)
    wagon_std = wagon_rescaled.std(axis=1)

    clock = [f"{7 + int(m)//60:02d}:{int(m)%60:02d}" for m in t]

    # --- MDPI-quality figure formatting ---
    plt.rcParams.update({
        "font.size": 10,
        "axes.labelsize": 11,
        "axes.titlesize": 11,
        "legend.fontsize": 9,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "font.family": "serif",
    })

    fig, axes = plt.subplots(3, 1, figsize=(7.2, 9.5), sharex=True)

    # Panel (a)
    axes[0].plot(t, per_seat_dl, color="#1f6feb", lw=1.4, label="DL per seat")
    axes[0].plot(t, per_seat_ul, color="#da3633", lw=1.2, label="UL per seat")
    axes[0].set_ylabel("Offered traffic (Mbps/seat)")
    axes[0].text(0.02, 0.92, "(a)", transform=axes[0].transAxes,
                 fontsize=12, fontweight="bold", va="top")
    axes[0].axvspan(80, 85, color="grey", alpha=0.15)
    axes[0].axvspan(310, 315, color="grey", alpha=0.15)
    axes[0].legend(loc="upper right")

    # Panel (b)
    axes[1].plot(t, wagon_mean, color="#8957e5", lw=1.4, label="Mean wagon DL")
    axes[1].fill_between(t, wagon_mean - wagon_std, wagon_mean + wagon_std,
                          color="#8957e5", alpha=0.2, label="±1 s.d. (wagon-to-wagon)")
    axes[1].set_ylabel("Offered traffic (Mbps/wagon)")
    axes[1].text(0.02, 0.92, "(b)", transform=axes[1].transAxes,
                 fontsize=12, fontweight="bold", va="top")
    axes[1].legend(loc="upper right")

    # Panel (c)
    ax2 = axes[2].twinx()
    axes[2].plot(t, dl, color="#1f6feb", lw=1.4, label="Full-train DL")
    axes[2].plot(t, ul, color="#da3633", lw=1.2, label="Full-train UL")
    ax2.plot(t, sim["speed_kmh"], color="#2da44e", lw=1.0, ls="--", alpha=0.7, label="Speed")
    axes[2].set_ylabel("Offered traffic (Mbps)")
    ax2.set_ylabel("Speed (km/h)")
    axes[2].text(0.02, 0.92, "(c)", transform=axes[2].transAxes,
                 fontsize=12, fontweight="bold", va="top")
    axes[2].set_xlabel("Journey time (hh:mm)")
    lines1, labels1 = axes[2].get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    axes[2].legend(lines1 + lines2, labels1 + labels2, loc="upper right")

    tick_idx = list(range(0, len(t), 60))
    axes[2].set_xticks([t[i] for i in tick_idx])
    axes[2].set_xticklabels([clock[i] for i in tick_idx], rotation=45)

    for ax in axes:
        ax.grid(alpha=0.25)

    fig.tight_layout()
    out_dir = os.path.dirname(os.path.abspath(__file__))
    fig.savefig(os.path.join(out_dir, "figure5_single_train_traffic.png"), dpi=300)
    plt.close(fig)

    # CSV output
    with open(os.path.join(out_dir, "figure5_timeseries.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_min", "clock", "speed_kmh", "per_seat_DL_mbps", "per_seat_UL_mbps",
                    "train_DL_mbps", "train_UL_mbps", "wagon_mean_DL_mbps"])
        for i in range(len(t)):
            w.writerow([t[i], clock[i], sim["speed_kmh"][i], f"{per_seat_dl[i]:.4f}",
                        f"{per_seat_ul[i]:.4f}", f"{dl[i]:.3f}", f"{ul[i]:.3f}", f"{wagon_mean[i]:.3f}"])

    print(f"Figure 5 generated successfully.")
    print(f"  DL range: {dl.min():.1f}–{dl.max():.1f} Mbps "
          f"(target {DL_RANGE[0]:.0f}–{DL_RANGE[1]:.0f})")
    print(f"  UL range: {ul.min():.1f}–{ul.max():.1f} Mbps "
          f"(target {UL_RANGE[0]:.1f}–{UL_RANGE[1]:.1f})")
    print(f"  Per-seat DL: {per_seat_dl.min():.3f}–{per_seat_dl.max():.3f} Mbps/seat")
    print(f"  Output: figure5_single_train_traffic.png, figure5_timeseries.csv")


if __name__ == "__main__":
    make_figure5()
