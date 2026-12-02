#!/usr/bin/env python3
"""
Standalone script to reproduce Figure 7 of the manuscript:

    "Hierarchical Traffic Aggregation and Radio-Resource Utilization
     Model for Passenger Internet on High-Speed Trains in 5G and
     Beyond Networks"

    Kurbanov, Ismoilov, Ismanov, Sattarov, Cho, Nasimov
    MDPI Network (submitted)

Figure 7: Nominal and TDD-adjusted downlink demand-to-capacity ratios (ρ)
    across five merged operating scenarios.

Equations implemented:
    Eq. (4): Required bandwidth
        B_req = R_DL / η_DL

    Eq. (5): Utilization ratio
        ρ_nom = R_DL / C_ref
        ρ_TDD = R_DL / C_TDD

    where (Table 2):
        B_NR   = 200 MHz
        η_DL   = 3.15 bit/s/Hz
        α_DL   = 52/70  (DDDSU TDD DL symbol fraction)
        C_ref  = B_NR × η_DL = 630 Mbps
        C_TDD  = C_ref × α_DL ≈ 468 Mbps

Manuscript-reported values (Section 3.3 / Figure 7):
    S1 Single-HST:               ρ_nom = 41.6%,  ρ_TDD = 56.0%
    S2 Two-HST (either dir.):    ρ_nom = 74.1%,  ρ_TDD = 99.8%
    S3 HST + conv. train:        ρ_nom = 55.9%,  ρ_TDD = 75.2%
    S4 HST + station peak:       ρ_nom = 57.5%,  ρ_TDD = 77.4%
    S5 Analytical high-load:     ρ_nom = 105.3%, ρ_TDD = 141.8%

Dependencies: numpy, matplotlib (standard scientific Python only)

Usage:
    python figure7_standalone.py
    # Outputs: figure7_resource_utilization.png, figure7_utilization.csv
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
# Scenario data (from Figure 6 — S2+S3 merged)
# ══════════════════════════════════════════════════════════════════════
MERGED_LABELS = [
    "Single-HST",
    "Two-HST\n(either direction)",
    "HST +\nconventional train",
    "HST +\nstation peak",
    "Analytical\nhigh-load",
]
MERGED_DL = [262.0, 467.0, 352.0, 362.0, 663.5]


# ══════════════════════════════════════════════════════════════════════
# Figure generation
# ══════════════════════════════════════════════════════════════════════

def make_figure7():
    """Generate Figure 7 and save PNG + CSV."""
    # Eq. (5): ρ = R_DL / C
    rho_nom = [100.0 * d / C_NOM for d in MERGED_DL]
    rho_tdd = [100.0 * d / C_TDD for d in MERGED_DL]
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

    bars_nom = ax.bar(x - bar_w / 2, rho_nom, bar_w,
                      label=f"Nominal reference ({C_NOM:.0f} Mbps)",
                      color="#1f6feb", edgecolor="white", linewidth=0.6)
    bars_tdd = ax.bar(x + bar_w / 2, rho_tdd, bar_w,
                      label=f"TDD-adjusted ({C_TDD:.0f} Mbps)",
                      color="#da3633", edgecolor="white", linewidth=0.6)

    # Value labels
    for bar_set in (bars_nom, bars_tdd):
        for bar in bar_set:
            h = bar.get_height()
            offset = 2.0
            if 97.0 < h < 108.0:
                offset = 5.0
            ax.text(bar.get_x() + bar.get_width() / 2, h + offset,
                    f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5)

    # 100% capacity threshold
    ax.axhline(100.0, color="#2da44e", ls="--", lw=1.2, alpha=0.8,
               label="100% capacity threshold")

    ax.set_ylabel("Downlink demand-to-capacity ratio, ρ (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(MERGED_LABELS, ha="center")
    ax.set_ylim(0, max(rho_tdd) * 1.15)
    ax.grid(axis="y", alpha=0.25)

    # Legend: bars first, then threshold
    handles, leg_labels = ax.get_legend_handles_labels()
    bar_handles = [h for h, l in zip(handles, leg_labels) if "capacity threshold" not in l]
    bar_labels  = [l for l in leg_labels if "capacity threshold" not in l]
    ref_handles = [h for h, l in zip(handles, leg_labels) if "capacity threshold" in l]
    ref_labels  = [l for l in leg_labels if "capacity threshold" in l]
    ax.legend(bar_handles + ref_handles, bar_labels + ref_labels,
              loc="upper left", fontsize=8.5)

    fig.tight_layout()
    out_dir = os.path.dirname(os.path.abspath(__file__))
    fig.savefig(os.path.join(out_dir, "figure7_resource_utilization.png"), dpi=300)
    plt.close(fig)

    # --- Write CSV ---
    with open(os.path.join(out_dir, "figure7_utilization.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "label", "DL_mbps", "rho_nominal_pct", "rho_tdd_pct"])
        for i in range(n):
            w.writerow([i + 1, MERGED_LABELS[i].replace("\n", " "),
                        MERGED_DL[i], f"{rho_nom[i]:.1f}", f"{rho_tdd[i]:.1f}"])

    print(f"Figure 7 generated successfully.")
    print(f"  C_ref = {C_NOM:.0f} Mbps, C_TDD = {C_TDD:.0f} Mbps")
    print(f"  ρ range: {min(rho_nom):.1f}%–{max(rho_tdd):.1f}%")
    for i in range(n):
        lbl = MERGED_LABELS[i].replace("\n", " ")
        print(f"  S{i+1} {lbl:30s}  ρ_nom={rho_nom[i]:5.1f}%  ρ_TDD={rho_tdd[i]:5.1f}%")
    print(f"  Output: figure7_resource_utilization.png, figure7_utilization.csv")


if __name__ == "__main__":
    make_figure7()
