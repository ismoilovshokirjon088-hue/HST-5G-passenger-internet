"""Schematic Figures 3 and 4 of the revised manuscript (model and workflow).

Run: python scripts/make_schematics.py  -> results/figures/Figure3_*.png/.pdf, Figure4_*.png/.pdf
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parents[1] / "results" / "figures"
plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans"})
W = 6.9
COL = ["#dbe8f6", "#e3f1df", "#fdebd3", "#ece3f4", "#d9f0f0", "#f6dede"]
EDGE = ["#2060a8", "#3a8a3a", "#c97a10", "#7a4fa8", "#20808a", "#b04040"]


def box(ax, x, y, w, h, title, lines, k):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
                                fc=COL[k], ec=EDGE[k], lw=0.9))
    ax.text(x + w / 2, y + h - 0.03, title, ha="center", va="top", weight="bold", fontsize=7.5, linespacing=1.2)
    ax.text(x + w / 2, y + h - 0.16, "\n".join(lines), ha="center", va="top", fontsize=6.5, linespacing=1.5)


def arrow(ax, x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=9, lw=0.9, color="k"))


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=600, bbox_inches="tight")
    plt.close(fig)


def fig3():
    fig = plt.figure(figsize=(W, 2.3))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off(); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    w, g, y, h = 0.183, 0.0175, 0.16, 0.80
    items = [
        ("1. Traffic sources\nin the cell", ["HST roof relay (TAU)", "Conventional train", "(handsets in cars)",
                                    "Station users", "Background users", "Wayside railway IoT", "", r"$q\in\{DL,UL\}$, Eqs. (1)-(4)"]),
        ("2. Radio link\nof each source", ["TR 38.913 linear layout", "TR 38.901 RMa / UMa", "path loss and LOS",
                                     "Correlated shadowing", "Co-channel", "interference",
                                     "Doppler ICI, Eqs. (5), (7)",
                                     "", r"SINR$_k$: Eq. (6)"]),
        ("3. Spectral\nefficiency", ["Shannon bound with", "SNR gap, mapped to",
                                     "TS 38.214 CQI table", "Rank adaptation",
                                     "TS 38.306 overhead", "Handover availability", "",
                                     r"$\eta_k,\ h_k$: Eqs. (8)-(9)"]),
        ("4. Required\nbandwidth", ["Each source at its", "own efficiency", "",
                                    r"$B_{req}^q=\sum_k \dfrac{R_k^q}{\eta_k h_k}$", "", "Eq. (10)"]),
        ("5. Utilisation\nand delay", ["", r"$\rho^q=\dfrac{B_{req}^q}{\alpha_q B_{nom}}$", "", "TDD shares $\\alpha_{DL}$, $\\alpha_{UL}$",
                                       "Eq. (11)", "", "$N_{max}$, Eq. (12)", "Queueing delay", "Eqs. (14)-(16)"]),
    ]
    for i, (t, ls) in enumerate(items):
        x = 0.005 + i * (w + g)
        box(ax, x, y, w, h, t, ls, i)
        if i:
            arrow(ax, x - g + 0.001, y + h / 2, x - 0.001, y + h / 2)
    ax.text(0.5, 0.07, "Each source is generated bottom-up and served at its own spectral efficiency:\n"
            "a handset inside a car or at the cell edge needs more bandwidth per bit than the roof relay.",
            ha="center", va="center", fontsize=6.5, style="italic")
    save(fig, "Figure3_resource_model")


def fig4():
    fig = plt.figure(figsize=(W, 2.3))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off(); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    w, g, y, h = 0.183, 0.0175, 0.16, 0.80
    items = [
        ("Inputs\n ", ["config/default.yaml", "each value typed", "standard, declared", "or case study",
                    "", "Route: 1022 km,", "07:00-14:31,", "3 intermediate stops"]),
        ("Journey and\ntrain traffic", ["1-s speed profile,", "six operating states", "",
                                 "200 Monte Carlo runs,", "60-s traffic step:", "user (Markov on/off,",
                                 "lognormal AR(1))", "-> car (Wi-Fi cap)", "-> train (+CCTV)"]),
        ("Serving-cell\nscenarios", ["Scenarios S1-S5", "20,000 snapshots each", "",
                          "Per-source SINR and", "spectral efficiency", "",
                          r"$\rho_{DL}$, $\rho_{UL}$ per TDD", "pattern; journey", r"trajectory $\rho(t)$"]),
        ("Delay and\nanalyses", ["P-K / Kingman delay,", "TDD alignment", "Two-train meeting",
                              "(backlog, drain time)", "", "Baselines, $N_{max}$,", "one-at-a-time",
                              "sensitivity"]),
        ("Outputs and\nvalidation", ["Figures 5-11", "Tables 3-6", "", "Automated tests:", "CLT scaling,",
                     "Little's law,", "formula vs discrete-", "event simulation"]),
    ]
    for i, (t, ls) in enumerate(items):
        x = 0.005 + i * (w + g)
        box(ax, x, y, w, h, t, ls, i)
        if i:
            arrow(ax, x - g + 0.001, y + h / 2, x - 0.001, y + h / 2)
    ax.text(0.5, 0.07, "Open-source Python: run_all.py, make_figures.py and make_tables.py rebuild every number,\n"
            "figure and table of Section 3 from the configuration file (seed 2026).",
            ha="center", va="center", fontsize=6.5, style="italic")
    save(fig, "Figure4_workflow")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig3()
    fig4()
