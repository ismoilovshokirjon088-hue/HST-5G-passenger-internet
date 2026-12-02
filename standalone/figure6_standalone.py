#!/usr/bin/env python3
"""
Standalone script to reproduce Figure 6 of the manuscript:

    "Hierarchical Traffic Aggregation and Radio-Resource Utilization
     Model for Passenger Internet on High-Speed Trains in 5G and
     Beyond Networks"

    Kurbanov, Ismoilov, Ismanov, Sattarov, Cho, Nasimov
    MDPI Network (submitted)

Figure 6: Cell-level aggregate offered traffic across five operating scenarios
    (S2 same-direction and S3 opposite-direction merged into one bar,
     since aggregate traffic is direction-independent)

Equation implemented:
    Eq. (3): Cell-level aggregation
        R_DL^cell = Σ R_DL^train_i + R_DL^station + R_DL^IoT

    Radio-resource reference parameters (Table 2):
        B_NR   = 200 MHz      (aggregate NR bandwidth)
        η_DL   = 3.15 bit/s/Hz (reference DL spectral efficiency)
        α_DL   = 52/70         (DDDSU TDD DL symbol fraction)
        C_ref  = B_NR × η_DL = 630 Mbps  (nominal capacity)
        C_TDD  = C_ref × α_DL ≈ 468 Mbps (TDD-adjusted capacity)

Scenarios (Section 3.2):
    S1 Single-HST:               DL 262.0  UL 22.5 Mbps
    S2 Two-HST (either dir.):    DL 467.0  UL 25.0 Mbps
    S3 HST + conventional train: DL 352.0  UL 24.0 Mbps
    S4 HST + station peak:       DL 362.0  UL 42.5 Mbps
    S5 Analytical high-load:     DL 663.5  UL 53.8 Mbps

Dependencies: numpy, matplotlib (standard scientific Python only)

Usage:
    python figure6_standalone.py
    # Outputs: figure6_cell_scenarios.png, figure6_scenarios.csv
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import csv
import os

# ══════════════════════════════════════════════════════════════════════
# Radio-resource reference parameters (Table 2)
# ══════════════════════════════════════════════════════════════════════
B_NOM_MHZ = 200.0            # Aggregate nominal bandwidth [MHz]
ETA_DL = 3.15                # Reference DL spectral efficiency [bit/s/Hz]
ALPHA_DL = 52.0 / 70.0       # DDDSU TDD DL symbol fraction

C_NOM = B_NOM_MHZ * ETA_DL            # 630 Mbps (nominal capacity)
C_TDD = C_NOM * ALPHA_DL              # ~468 Mbps (TDD-adjusted)

# ══════════════════════════════════════════════════════════════════════
# Scenario data (Section 3.2, manuscript-reported values)
# S2 (same-direction) and S3 (opposite-direction) are merged because
# aggregate traffic is direction-independent (DL=467.0, UL=25.0 for both)
# ══════════════════════════════════════════════════════════════════════
MERGED_LABELS = [
    "Single-HST",
    "Two-HST\n(either direction)",
    "HST +\nconventional train",
    "HST +\nstation peak",
    "Analytical\nhigh-load",
]
MERGED_DL = [262.0, 467.0, 352.0, 362.0, 663.5]
MERGED_UL = [22.5,  25.0,  24.0,  42.5,  53.8]

# Full 6-scenario data (kept for CSV traceability)
FULL_SCENARIOS = [
    {"label": "Single-HST",            "dl": 262.0, "ul": 22.5, "desc": "One HST in the serving cell"},
    {"label": "Two-HST (same dir.)",   "dl": 467.0, "ul": 25.0, "desc": "Two HSTs, same direction"},
    {"label": "Two-HST (opp. dir.)",   "dl": 467.0, "ul": 25.0, "desc": "Two HSTs, opposite directions"},
    {"label": "HST + conv. train",     "dl": 352.0, "ul": 24.0, "desc": "One HST + one conventional train"},
    {"label": "HST + station peak",    "dl": 362.0, "ul": 42.5, "desc": "One HST + station-associated traffic"},
    {"label": "Analytical high-load",  "dl": 663.5, "ul": 53.8, "desc": "Two HSTs + station/IoT/background"},
]


# ══════════════════════════════════════════════════════════════════════
# Figure generation
# ══════════════════════════════════════════════════════════════════════

def make_figure6():
    """Generate Figure 6 (5-bar variant with S2+S3 merged) and save PNG + CSV."""
    n = len(MERGED_LABELS)

    # --- MDPI-quality formatting ---
    plt.rcParams.update({
        "font.size": 10,
        "axes.labelsize": 11,
        "axes.titlesize": 11,
        "legend.fontsize": 9,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 9,
        "font.family": "serif",
    })

    fig, ax = plt.subplots(figsize=(7.5, 4.5))

    x = np.arange(n)
    bar_w = 0.35

    bars_dl = ax.bar(x - bar_w / 2, MERGED_DL, bar_w, label="Downlink (DL)",
                     color="#1f6feb", edgecolor="white", linewidth=0.6)
    bars_ul = ax.bar(x + bar_w / 2, MERGED_UL, bar_w, label="Uplink (UL)",
                     color="#da3633", edgecolor="white", linewidth=0.6)

    # Value labels
    for bar_set in (bars_dl, bars_ul):
        for bar in bar_set:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 10,
                    f"{h:.1f}", ha="center", va="bottom", fontsize=7.5)

    ax.set_ylabel("Aggregate offered traffic (Mbps)")
    ax.set_xticks(x)
    ax.set_xticklabels(MERGED_LABELS, ha="center")
    ax.set_ylim(0, max(MERGED_DL) * 1.18)
    ax.grid(axis="y", alpha=0.25)

    # Capacity reference lines (in legend)
    ax.axhline(C_NOM, color="#2da44e", ls="--", lw=1.0, alpha=0.7,
               label=f"Nominal capacity ({C_NOM:.0f} Mbps)")
    ax.axhline(C_TDD, color="#e09b24", ls="--", lw=1.0, alpha=0.7,
               label=f"TDD-adjusted capacity ({C_TDD:.0f} Mbps)")

    # Reorder legend: DL, UL first, then capacity lines
    handles, leg_labels = ax.get_legend_handles_labels()
    bar_handles = [h for h, l in zip(handles, leg_labels) if "Downlink" in l or "Uplink" in l]
    bar_labels  = [l for l in leg_labels if "Downlink" in l or "Uplink" in l]
    ref_handles = [h for h, l in zip(handles, leg_labels) if "capacity" in l]
    ref_labels  = [l for l in leg_labels if "capacity" in l]
    ax.legend(bar_handles + ref_handles, bar_labels + ref_labels,
              loc="upper left", fontsize=8.5)

    fig.tight_layout()
    out_dir = os.path.dirname(os.path.abspath(__file__))
    fig.savefig(os.path.join(out_dir, "figure6_cell_scenarios.png"), dpi=300)
    plt.close(fig)

    # --- Write canonical 6-scenario CSV ---
    with open(os.path.join(out_dir, "figure6_scenarios.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "label", "DL_mbps", "UL_mbps",
                    "rho_nominal_pct", "rho_tdd_pct"])
        for i, s in enumerate(FULL_SCENARIOS):
            rho_nom = 100.0 * s["dl"] / C_NOM
            rho_tdd = 100.0 * s["dl"] / C_TDD
            w.writerow([i + 1, s["label"], s["dl"], s["ul"],
                        f"{rho_nom:.1f}", f"{rho_tdd:.1f}"])

    print(f"Figure 6 generated successfully.")
    print(f"  5 scenarios (S2+S3 merged), capacity lines in legend")
    print(f"  C_ref = {C_NOM:.0f} Mbps, C_TDD = {C_TDD:.0f} Mbps")
    print(f"  DL range: {min(MERGED_DL):.1f}–{max(MERGED_DL):.1f} Mbps")
    print(f"  UL range: {min(MERGED_UL):.1f}–{max(MERGED_UL):.1f} Mbps")
    print(f"  Output: figure6_cell_scenarios.png, figure6_scenarios.csv")


if __name__ == "__main__":
    make_figure6()
