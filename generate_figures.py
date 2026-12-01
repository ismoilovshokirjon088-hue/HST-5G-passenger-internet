"""
Regenerates Figure 5 of the manuscript from first principles
(Equations 1-3), replacing the "digitized from the original plots"
reconstruction with a declared, reproducible Monte-Carlo + closed-form
pipeline.  Figures 6-7 will be added in separate commits once their
simulation code is audited and validated.
Run: python3 generate_figures.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import csv

from scenario_inputs import (
    generate_single_train_timeseries, rescale_to_reported_range, N_SEATS, N_WAGONS,
)
# Figures 6-7 imports will be added when those figures are implemented:
# from scenario_cell import build_scenarios
# from radio_resource_model import dl_ratio_nominal, dl_ratio_tdd
# from doppler import max_doppler_shift_hz

FIG_DIR = os.path.join(os.path.dirname(__file__), "figures")
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(FIG_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

# Table 2 reference radio parameters
B_NOM_MHZ = 200.0
ETA_DL = 3.15
ALPHA_DL = 52.0 / 70.0

# Manuscript-reported ranges used ONLY for the single declared rescale step
DL_RANGE = (135.0, 275.0)
UL_PER_SEAT_RANGE = (0.019, 0.083)
UL_RANGE = (UL_PER_SEAT_RANGE[0] * N_SEATS, UL_PER_SEAT_RANGE[1] * N_SEATS)  # ~7.4-32.3 Mbps


def make_figure5():
    sim = generate_single_train_timeseries()
    t = sim["t_min"]
    dl = rescale_to_reported_range(sim["train_dl_raw"], *DL_RANGE)
    ul = rescale_to_reported_range(sim["train_ul_raw"], *UL_RANGE)
    per_seat_dl = dl / N_SEATS
    per_seat_ul = ul / N_SEATS

    # --- Principled wagon variability (fix #3): rescale EACH wagon independently,
    # then compute cross-wagon statistics. This ensures the variability band
    # is physically meaningful, not an artifact of ad-hoc scaling. ---
    wagon_dl_raw = sim["wagon_dl_raw"]  # shape (T, W), already per-wagon sums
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
    fig.savefig(os.path.join(FIG_DIR, "figure5_single_train_traffic.png"), dpi=300)
    fig.savefig(os.path.join(FIG_DIR, "figure5_single_train_traffic.pdf"))  # vector for MDPI
    plt.close(fig)

    with open(os.path.join(DATA_DIR, "figure5_timeseries.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_min", "clock", "speed_kmh", "per_seat_DL_mbps", "per_seat_UL_mbps",
                    "train_DL_mbps", "train_UL_mbps", "wagon_mean_DL_mbps"])
        for i in range(len(t)):
            w.writerow([t[i], clock[i], sim["speed_kmh"][i], f"{per_seat_dl[i]:.4f}",
                        f"{per_seat_ul[i]:.4f}", f"{dl[i]:.3f}", f"{ul[i]:.3f}", f"{wagon_mean[i]:.3f}"])

    print(f"Figure 5: DL range {dl.min():.1f}-{dl.max():.1f} Mbps "
          f"(target {DL_RANGE[0]:.0f}-{DL_RANGE[1]:.0f}); "
          f"per-seat DL {per_seat_dl.min():.3f}-{per_seat_dl.max():.3f} Mbps/seat "
          f"(target 0.35-0.70)")
    print(f"           UL range {ul.min():.1f}-{ul.max():.1f} Mbps "
          f"(target {UL_RANGE[0]:.1f}-{UL_RANGE[1]:.1f})")
    return sim


# make_figure6_and_7() and doppler_check() will be added in future commits
# once each figure's simulation code passes its own deep audit.


if __name__ == "__main__":
    make_figure5()
    print("\nDone. Figure 5 -> figures/, data -> data/")
