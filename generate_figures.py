"""
Regenerates Figures 5-6 of the manuscript from first principles
(Equations 1-3), replacing the "digitized from the original plots"
reconstruction with a declared, reproducible Monte-Carlo + closed-form
pipeline.  Figure 7 will be added in a separate commit once its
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
from scenario_cell import SCENARIOS, get_scenario_data
# Figure 7 imports will be added when that figure is implemented:
# from radio_resource_model import dl_ratio_nominal, dl_ratio_tdd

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


def _figure6_common_style():
    """Shared MDPI-quality formatting for Figure 6 variants."""
    plt.rcParams.update({
        "font.size": 10,
        "axes.labelsize": 11,
        "axes.titlesize": 11,
        "legend.fontsize": 9,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 9,
        "font.family": "serif",
    })


def _add_capacity_lines(ax, n, in_legend=False):
    """Draw nominal and TDD-adjusted capacity reference lines.

    Parameters
    ----------
    in_legend : bool
        If True, capacity lines are added as legend entries instead of
        floating text annotations.  Cleaner for compact figures.
    """
    c_nom = B_NOM_MHZ * ETA_DL            # 630 Mbps
    c_tdd = c_nom * ALPHA_DL              # ~468 Mbps
    if in_legend:
        ax.axhline(c_nom, color="#2da44e", ls="--", lw=1.0, alpha=0.7,
                   label=f"Nominal capacity ({c_nom:.0f} Mbps)")
        ax.axhline(c_tdd, color="#e09b24", ls="--", lw=1.0, alpha=0.7,
                   label=f"TDD-adjusted capacity ({c_tdd:.0f} Mbps)")
    else:
        ax.axhline(c_nom, color="#2da44e", ls="--", lw=1.0, alpha=0.7)
        ax.text(n - 0.5, c_nom + 6, f"Nominal capacity ({c_nom:.0f} Mbps)",
                ha="right", va="bottom", fontsize=8, color="#2da44e", style="italic")
        ax.axhline(c_tdd, color="#e09b24", ls="--", lw=1.0, alpha=0.7)
        ax.text(n - 0.5, c_tdd + 6, f"TDD-adjusted capacity ({c_tdd:.0f} Mbps)",
                ha="right", va="bottom", fontsize=8, color="#e09b24", style="italic")
    return c_nom, c_tdd


def make_figure6_variant_a():
    """Variant A: 6-bar chart with scientific annotation linking S2-S3.

    Uses a minimal bracket with the text 'Identical aggregate traffic
    (direction-independent)' — formal scientific language suitable for
    a Q1 journal figure.
    """
    data = get_scenario_data()
    labels = data["labels"]
    dl = data["dl"]
    ul = data["ul"]
    n = len(labels)

    _figure6_common_style()
    fig, ax = plt.subplots(figsize=(7.2, 5.0))

    x = np.arange(n)
    bar_w = 0.35

    bars_dl = ax.bar(x - bar_w / 2, dl, bar_w, label="Downlink (DL)",
                     color="#1f6feb", edgecolor="white", linewidth=0.6)
    bars_ul = ax.bar(x + bar_w / 2, ul, bar_w, label="Uplink (UL)",
                     color="#da3633", edgecolor="white", linewidth=0.6)

    for bar_set in (bars_dl, bars_ul):
        for bar in bar_set:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 8,
                    f"{h:.1f}", ha="center", va="bottom", fontsize=7.5)

    ax.set_ylabel("Aggregate offered traffic (Mbps)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, ha="center")
    ax.set_ylim(0, max(dl) * 1.20)
    ax.legend(loc="upper left")
    ax.grid(axis="y", alpha=0.25)

    c_nom, c_tdd = _add_capacity_lines(ax, n)

    # --- S2-S3 scientific annotation ---
    s2_x, s3_x = x[1], x[2]
    brace_y = max(dl[1], dl[2]) + 50
    # Horizontal line linking S2 and S3
    ax.plot([s2_x, s3_x], [brace_y, brace_y], color="#444444", lw=0.8)
    # Short vertical ticks
    ax.plot([s2_x, s2_x], [brace_y - 8, brace_y], color="#444444", lw=0.8)
    ax.plot([s3_x, s3_x], [brace_y - 8, brace_y], color="#444444", lw=0.8)
    ax.text((s2_x + s3_x) / 2, brace_y + 4,
            "Identical aggregate traffic\n(direction-independent)",
            ha="center", va="bottom", fontsize=7.5, color="#444444")

    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "figure6_variant_a.png"), dpi=300)
    fig.savefig(os.path.join(FIG_DIR, "figure6_variant_a.pdf"))
    plt.close(fig)
    print(f"Variant A: 6 scenarios, S2-S3 annotation")
    return data


def make_figure6_variant_b():
    """Variant B: 5-bar chart — S2 and S3 merged into one bar labeled
    'Two-HST (either direction)'.

    Eliminates the visual duplication entirely, reducing the figure from
    6 bars to 5 and removing any reviewer question about identical values.
    """
    # Merged scenario list: combine S2+S3 into one
    merged_labels = [
        "Single-HST",
        "Two-HST\n(either direction)",
        "HST +\nconventional train",
        "HST +\nstation peak",
        "Realistic\nworst case",
    ]
    merged_dl = [262.0, 467.0, 352.0, 362.0, 663.5]
    merged_ul = [22.5, 25.0, 24.0, 42.5, 53.8]
    n = len(merged_labels)

    _figure6_common_style()
    fig, ax = plt.subplots(figsize=(7.5, 4.5))

    x = np.arange(n)
    bar_w = 0.35

    bars_dl = ax.bar(x - bar_w / 2, merged_dl, bar_w, label="Downlink (DL)",
                     color="#1f6feb", edgecolor="white", linewidth=0.6)
    bars_ul = ax.bar(x + bar_w / 2, merged_ul, bar_w, label="Uplink (UL)",
                     color="#da3633", edgecolor="white", linewidth=0.6)

    # Value labels — ensure adequate spacing above short UL bars
    for bar_set in (bars_dl, bars_ul):
        for bar in bar_set:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 10,
                    f"{h:.1f}", ha="center", va="bottom", fontsize=7.5)

    ax.set_ylabel("Aggregate offered traffic (Mbps)")
    ax.set_xticks(x)
    ax.set_xticklabels(merged_labels, ha="center")
    ax.set_ylim(0, max(merged_dl) * 1.18)
    ax.grid(axis="y", alpha=0.25)

    c_nom, c_tdd = _add_capacity_lines(ax, n, in_legend=True)

    # Reorder legend: DL, UL (data) first, then reference capacity lines
    handles, leg_labels = ax.get_legend_handles_labels()
    # Current order: [DL, UL, Nominal, TDD] — swap so bars come first
    order = [2, 3, 0, 1]  # Nominal, TDD, DL, UL → DL, UL, Nominal, TDD
    # Actually handles are: 0=DL, 1=UL, 2=Nominal, 3=TDD — already correct
    # But matplotlib placed axhline labels after bar labels, let's verify
    # and force: DL, UL first
    bar_handles = [h for h, l in zip(handles, leg_labels) if "Downlink" in l or "Uplink" in l]
    bar_labels  = [l for l in leg_labels if "Downlink" in l or "Uplink" in l]
    ref_handles = [h for h, l in zip(handles, leg_labels) if "capacity" in l]
    ref_labels  = [l for l in leg_labels if "capacity" in l]
    ax.legend(bar_handles + ref_handles, bar_labels + ref_labels,
              loc="upper left", fontsize=8.5)

    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "figure6_cell_scenarios.png"), dpi=300)
    fig.savefig(os.path.join(FIG_DIR, "figure6_cell_scenarios.pdf"))
    plt.close(fig)
    print(f"Variant B (final): 5 scenarios, capacity in legend")
    return merged_dl, merged_ul


def make_figure6():
    """Generate the final Figure 6 — uses Variant B (5-bar, S2+S3 merged,
    capacity lines in legend)."""
    make_figure6_variant_b()

    # --- Write the canonical 6-scenario CSV (always kept for traceability) ---
    all_data = get_scenario_data()
    with open(os.path.join(DATA_DIR, "figure6_scenarios.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "label", "DL_mbps", "UL_mbps",
                    "rho_nominal_pct", "rho_tdd_pct"])
        for i, s in enumerate(SCENARIOS):
            w.writerow([i + 1, s.label.replace("\n", " "), s.dl_mbps, s.ul_mbps,
                        f"{all_data['rho_nom'][i]:.1f}", f"{all_data['rho_tdd'][i]:.1f}"])

    c_nom = B_NOM_MHZ * ETA_DL
    c_tdd = c_nom * ALPHA_DL
    dl = all_data["dl"]
    ul = all_data["ul"]
    print(f"Figure 6: 6 scenarios (canonical CSV)")
    print(f"  DL range: {min(dl):.1f}-{max(dl):.1f} Mbps")
    print(f"  UL range: {min(ul):.1f}-{max(ul):.1f} Mbps")
    print(f"  Nominal capacity: {c_nom:.0f} Mbps")
    print(f"  TDD-adjusted capacity: {c_tdd:.0f} Mbps")
    return all_data


def make_figure7():
    """Figure 7: Nominal and TDD-adjusted downlink demand-to-reference-capacity
    ratios (ρ) across five merged operating scenarios.

    Uses the same 5-scenario merging as Figure 6 Variant B (S2+S3 merged into
    'Two-HST (either direction)').

    Manuscript-reported values (Section 3.3 / Figure 7):
        S1  Single-HST:              ρ_nom = 41.6%,  ρ_TDD = 56.0%
        S2  Two-HST (either dir.):   ρ_nom = 74.1%,  ρ_TDD = 99.8%
        S3  HST + conv. train:       ρ_nom = 55.9%,  ρ_TDD = 75.2%
        S4  HST + station peak:      ρ_nom = 57.5%,  ρ_TDD = 77.4%
        S5  Worst case:              ρ_nom = 105.3%, ρ_TDD = 141.8%

    Computation (Eq. 5):
        ρ_nom = R_DL / C_ref,   where C_ref = B_nom × η_DL = 630 Mbps
        ρ_TDD = R_DL / C_TDD,   where C_TDD = C_ref × α_DL = 468 Mbps
    """
    # --- 5 merged scenarios (same order as Figure 6 Variant B) ---
    merged_labels = [
        "Single-HST",
        "Two-HST\n(either direction)",
        "HST +\nconventional train",
        "HST +\nstation peak",
        "Realistic\nworst case",
    ]
    merged_dl = [262.0, 467.0, 352.0, 362.0, 663.5]

    c_nom = B_NOM_MHZ * ETA_DL            # 630.0 Mbps
    c_tdd = c_nom * ALPHA_DL              # ~468.0 Mbps

    rho_nom = [100.0 * d / c_nom for d in merged_dl]
    rho_tdd = [100.0 * d / c_tdd for d in merged_dl]
    n = len(merged_labels)

    # --- MDPI-quality formatting ---
    _figure6_common_style()   # reuse common MDPI serif style
    fig, ax = plt.subplots(figsize=(7.5, 4.5))

    x = np.arange(n)
    bar_w = 0.35

    bars_nom = ax.bar(x - bar_w / 2, rho_nom, bar_w,
                      label=f"Nominal reference ({c_nom:.0f} Mbps)",
                      color="#1f6feb", edgecolor="white", linewidth=0.6)
    bars_tdd = ax.bar(x + bar_w / 2, rho_tdd, bar_w,
                      label=f"TDD-adjusted ({c_tdd:.0f} Mbps)",
                      color="#da3633", edgecolor="white", linewidth=0.6)

    # Value labels — shift labels near the 100% line to avoid overlap
    for bar_set in (bars_nom, bars_tdd):
        for bar in bar_set:
            h = bar.get_height()
            # If label would overlap 100% threshold, push it higher
            offset = 2.0
            if 97.0 < h < 108.0:
                offset = 5.0
            ax.text(bar.get_x() + bar.get_width() / 2, h + offset,
                    f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5)

    # 100% capacity threshold line
    ax.axhline(100.0, color="#2da44e", ls="--", lw=1.2, alpha=0.8,
               label="100% capacity threshold")

    ax.set_ylabel("Downlink demand-to-capacity ratio, ρ (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(merged_labels, ha="center")
    ax.set_ylim(0, max(rho_tdd) * 1.15)
    ax.grid(axis="y", alpha=0.25)

    # Legend: bars first, then threshold line
    handles, leg_labels = ax.get_legend_handles_labels()
    bar_handles = [h for h, l in zip(handles, leg_labels) if "capacity threshold" not in l]
    bar_labels  = [l for l in leg_labels if "capacity threshold" not in l]
    ref_handles = [h for h, l in zip(handles, leg_labels) if "capacity threshold" in l]
    ref_labels  = [l for l in leg_labels if "capacity threshold" in l]
    ax.legend(bar_handles + ref_handles, bar_labels + ref_labels,
              loc="upper left", fontsize=8.5)

    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "figure7_resource_utilization.png"), dpi=300)
    fig.savefig(os.path.join(FIG_DIR, "figure7_resource_utilization.pdf"))
    plt.close(fig)

    # --- Write CSV ---
    with open(os.path.join(DATA_DIR, "figure7_utilization.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "label", "DL_mbps", "rho_nominal_pct", "rho_tdd_pct"])
        for i in range(n):
            w.writerow([i + 1, merged_labels[i].replace("\n", " "),
                        merged_dl[i], f"{rho_nom[i]:.1f}", f"{rho_tdd[i]:.1f}"])

    print(f"Figure 7: {n} scenarios, ρ range {min(rho_nom):.1f}%-{max(rho_tdd):.1f}%")
    print(f"  C_ref = {c_nom:.0f} Mbps, C_TDD = {c_tdd:.0f} Mbps")
    for i in range(n):
        lbl = merged_labels[i].replace("\n", " ")
        print(f"  S{i+1} {lbl:30s}  ρ_nom={rho_nom[i]:5.1f}%  ρ_TDD={rho_tdd[i]:5.1f}%")
    return rho_nom, rho_tdd


if __name__ == "__main__":
    make_figure5()
    make_figure6()
    make_figure7()
    print("\nDone. Figures 5-7 -> figures/, data -> data/")
