"""Make the result figures (Figures 5-11) from results/data.

    python scripts/make_figures.py

Figures are written to results/figures as PNG (600 dpi) and PDF, sized for
the MDPI full text width (about 17.5 cm) with 8-pt text.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hst5g.corridor import ENVIRONMENTS, STATES  # noqa: E402

DATA = ROOT / "results" / "data"
FIG = ROOT / "results" / "figures"
W = 6.9  # inches

plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
    "axes.spines.right": False, "savefig.bbox": "tight", "font.family": "DejaVu Sans",
})
C = {"dl": "#1f5fa8", "ul": "#c0504d", "ref": "#7f7f7f", "aware": "#1f5fa8", "tdd": "#e6a23c",
     "HST": "#1f5fa8", "HST1": "#1f5fa8", "HST2": "#5b8fd1", "Conventional train": "#8c564b",
     "Station users": "#e6a23c", "Background users": "#7f7f7f", "Railway IoT": "#2ca02c"}
ENV_COL = {"urban": "#d9d9d9", "open": "#e8f0e0", "desert": "#f6ead2", "mountain": "#e1d9ec", "station": "#f4cccc"}


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", dpi=600)
    fig.savefig(FIG / f"{name}.pdf")
    plt.close(fig)


def clock_axis(ax, clock_min):
    ticks = np.arange(np.ceil(clock_min[0] / 60) * 60, clock_min[-1] + 1, 60)
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{int(t // 60):02d}:00" for t in ticks])
    ax.set_xlim(clock_min[0], clock_min[-1])


def shade_env(ax, clock_min, env):
    start = 0
    for i in range(1, len(env) + 1):
        if i == len(env) or env[i] != env[start]:
            ax.axvspan(clock_min[start], clock_min[min(i, len(env) - 1)], color=ENV_COL[ENVIRONMENTS[int(env[start])]],
                       lw=0, zorder=0)
            start = i


def fig5():
    d = np.load(DATA / "single_train.npz")
    t = d["clock_min"]
    fig, ax = plt.subplots(3, 1, figsize=(W, 6.2), sharex=True)
    a = ax[0]
    shade_env(a, t, d["env"])
    a.fill_between(t, d["active_p5"], d["active_p95"], color=C["dl"], alpha=0.25, lw=0, label="Active users, P5–P95")
    a.plot(t, d["active_mean"], color=C["dl"], lw=1, label="Active users, mean")
    a.plot(t, d["occupied_mean"], color="k", lw=0.8, ls="--", label="Occupied seats, mean")
    a.set_ylabel("Users per train")
    a.set_ylim(0, 420)
    a.legend(loc="upper right", ncol=3, frameon=False)
    n_runs = json.loads((DATA / "summary.json").read_text())["n_runs"]
    a.set_title(f"(a) Occupied seats and active Internet users ({n_runs} Monte Carlo runs)", loc="left")

    a = ax[1]
    shade_env(a, t, d["env"])
    wm = d["wagon_dl_mean"]
    for w in range(wm.shape[1]):
        a.plot(t, wm[:, w], lw=0.7, label=f"Car {w + 1}")
    a.fill_between(t, d["wagon_dl_p5"].min(axis=1), d["wagon_dl_p95"].max(axis=1), color="0.5", alpha=0.15, lw=0,
                   label="P5–P95 envelope")
    a.set_ylabel("Car DL (Mbit/s)")
    a.legend(loc="upper right", ncol=8, frameon=False, fontsize=6)
    a.set_title("(b) Downlink offered traffic per car (mean of runs)", loc="left")

    a = ax[2]
    shade_env(a, t, d["env"])
    a.fill_between(t, d["train_dl_p5"], d["train_dl_p95"], color=C["dl"], alpha=0.25, lw=0)
    a.plot(t, d["train_dl_mean"], color=C["dl"], lw=1, label="DL mean (band: P5–P95)")
    a.fill_between(t, d["train_ul_p5"], d["train_ul_p95"], color=C["ul"], alpha=0.25, lw=0)
    a.plot(t, d["train_ul_mean"], color=C["ul"], lw=1, label="UL mean (band: P5–P95)")
    a.set_ylabel("Train link (Mbit/s)")
    b = a.twinx()
    b.plot(t, d["v_kmh"], color="k", lw=0.6, ls=":", label="Speed")
    b.set_ylabel("Speed (km/h)")
    b.spines["right"].set_visible(True)
    b.set_ylim(0, 300)
    h1, l1 = a.get_legend_handles_labels()
    h2, l2 = b.get_legend_handles_labels()
    a.legend(h1 + h2, l1 + l2, loc="upper right", ncol=3, frameon=False)
    a.set_title("(c) Train-to-ground offered traffic (delivered by car Wi-Fi, plus CCTV and telemetry)", loc="left")
    clock_axis(a, t)
    a.set_xlabel("Time of day (modeled timeline)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=ENV_COL[e]) for e in ENVIRONMENTS]
    fig.legend(handles, ENVIRONMENTS, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.02))
    fig.subplots_adjust(hspace=0.35, bottom=0.1)
    save(fig, "Figure5_single_train")


def fig6():
    s = pd.read_csv(DATA / "scenario_sources.csv")
    sc = pd.read_csv(DATA / "scenarios.csv")
    keys = list(sc["scenario"])
    fig, ax = plt.subplots(1, 2, figsize=(W, 2.8))
    for a, d in zip(ax, ("dl", "ul")):
        bottom = np.zeros(len(keys))
        sources = ["HST", "HST1", "HST2", "Conventional train", "Station users", "Background users", "Railway IoT"]
        for src in sources:
            vals = np.array([s[(s.scenario == k) & (s.source == src)][f"{d}_mean"].sum() for k in keys])
            if vals.sum() == 0:
                continue
            lab = {"HST1": "_nolegend_", "HST2": "Second HST"}.get(src, src)
            a.bar(keys, vals, bottom=bottom, color=C[src], label=lab, width=0.6)
            bottom += vals
        a.errorbar(keys, sc[f"{d}_mean"], yerr=[np.zeros(len(keys)), sc[f"{d}_p95"] - sc[f"{d}_mean"]],
                   fmt="none", ecolor="k", capsize=3, lw=0.8)
        a.set_ylabel(f"{d.upper()} offered traffic (Mbit/s)")
        a.set_title(f"({'a' if d == 'dl' else 'b'}) {d.upper()}: mean by source, whisker to P95 of total", loc="left")
    h, lab = ax[0].get_legend_handles_labels()
    fig.legend(h, lab, frameon=False, fontsize=6.5, loc="lower center", ncol=6, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, "Figure6_cell_traffic_by_source")


def fig7():
    p = np.load(DATA / "se_vs_position.npz")
    sp = pd.read_csv(DATA / "se_vs_speed.csv")
    fig, ax = plt.subplots(1, 2, figsize=(W, 2.6))
    a = ax[0]
    for term, col, lab in (("tau", C["dl"], "Roof relay (TAU), 2 layers"),
                           ("handset_train", C["Conventional train"], "Handset inside car, 1 layer")):
        q = p[term]
        a.fill_between(p["y_m"], q[0], q[2], color=col, alpha=0.2, lw=0)
        a.plot(p["y_m"], q[1], color=col, lw=1, label=lab + " (median, P10–P90)")
    a.axhline(3.15, color=C["ref"], ls="--", lw=0.8, label="Constant SE, 3.15 bit/s/Hz")
    a.set_xlabel("Position along the track from the serving site (m)")
    a.set_ylabel("DL spectral efficiency (bit/s/Hz)")
    a.legend(frameon=False, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=1)
    a.set_title("(a) SE along one ISD (230 km/h, RMa)", loc="left")
    a = ax[1]
    for res_, ls in (("0.1", "-"), ("1.0", "--")):
        a.plot(sp["v_kmh"], sp[f"se_res_{res_}"], marker="o", ms=3, ls=ls, color=C["dl"],
               label=f"Residual Doppler {float(res_):.0%} of $f_D$")
    a.set_xlabel("Train speed (km/h)")
    a.set_ylabel("Crossing-average TAU SE (bit/s/Hz)")
    a.set_ylim(0, 4.5)
    a.legend(frameon=False, fontsize=6, loc="lower left")
    a.set_title("(b) TAU SE vs speed (Doppler ICI, handover)", loc="left")
    fig.tight_layout()
    save(fig, "Figure7_spectral_efficiency")


def fig8():
    sc = pd.read_csv(DATA / "scenarios.csv")
    td = pd.read_csv(DATA / "tdd_tradeoff.csv")
    keys = list(sc["scenario"])
    x = np.arange(len(keys))
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.6), gridspec_kw={"width_ratios": [1.3, 1, 1.3]})
    a = ax[0]
    a.bar(x - 0.27, sc["rho_dl_ref_nominal"], 0.27, color=C["ref"], label="Constant SE, nominal BW")
    a.bar(x, sc["rho_dl_ref_tdd"], 0.27, color=C["tdd"], label="Constant SE, TDD")
    a.bar(x + 0.27, sc["rho_dl_mean"], 0.27, color=C["aware"], label="Channel-aware (mean, whisker P95)")
    a.errorbar(x + 0.27, sc["rho_dl_mean"], yerr=[np.zeros(len(x)), sc["rho_dl_p95"] - sc["rho_dl_mean"]],
               fmt="none", ecolor="k", capsize=2, lw=0.7)
    a.axhline(1, color="k", lw=0.6)
    a.set_xticks(x, keys)
    a.set_ylabel(r"DL utilization $\rho_{DL}$")
    a.legend(frameon=False, fontsize=6, loc="upper left")
    a.set_title("(a) Downlink", loc="left")
    a = ax[1]
    a.bar(x, sc["rho_ul_mean"], 0.5, color=C["ul"])
    a.errorbar(x, sc["rho_ul_mean"], yerr=[np.zeros(len(x)), sc["rho_ul_p95"] - sc["rho_ul_mean"]],
               fmt="none", ecolor="k", capsize=2, lw=0.7)
    a.axhline(1, color="k", lw=0.6)
    a.set_ylim(0, max(1.05, a.get_ylim()[1]))
    a.set_xticks(x, keys)
    a.set_ylabel(r"UL utilization $\rho_{UL}$")
    a.set_title("(b) Uplink (DDDSU)", loc="left")
    a = ax[2]
    pats = list(dict.fromkeys(td["pattern"]))
    wbar = 0.8 / len(pats)
    for i, pat in enumerate(pats):
        v = td[td.pattern == pat].set_index("scenario").loc[keys, "max_rho_p95"]
        a.bar(x - 0.4 + wbar * (i + 0.5), v, wbar, label=pat)
    a.axhline(1, color="k", lw=0.6)
    a.set_xticks(x, keys)
    a.set_ylabel(r"max($\rho_{DL}$, $\rho_{UL}$), P95")
    a.set_title("(c) TDD pattern", loc="left")
    a.legend(frameon=False, fontsize=6, loc="upper left")
    fig.tight_layout()
    save(fig, "Figure8_utilisation")


def fig9():
    d = np.load(DATA / "journey_rho.npz")
    t = d["clock_min"]
    fig, a = plt.subplots(1, 1, figsize=(W, 2.4))
    shade_env(a, t, d["env"])
    for k, col, lab in (("dl", C["dl"], "DL"), ("ul", C["ul"], "UL")):
        a.fill_between(t, d[f"rho_{k}_p5"], d[f"rho_{k}_p95"], color=col, alpha=0.25, lw=0)
        a.plot(t, d[f"rho_{k}_mean"], color=col, lw=1, label=f"$\\rho_{{{lab}}}$ mean (band: P5–P95)")
    a.axhline(0.8, color="k", lw=0.6, ls="--", label="Planning target 0.8")
    a.set_ylabel("Utilization of the serving cell")
    a.set_xlabel("Time of day (modeled timeline)")
    clock_axis(a, t)
    h, lab = a.get_legend_handles_labels()
    h += [plt.Rectangle((0, 0), 1, 1, color=ENV_COL[e]) for e in ENVIRONMENTS]
    lab += list(ENVIRONMENTS)
    a.legend(h, lab, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=4, fontsize=6)
    fig.tight_layout()
    save(fig, "Figure9_journey_utilisation")


def fig10():
    dv = pd.read_csv(DATA / "delay_validation.csv")
    mt = pd.read_csv(DATA / "meeting.csv")
    fig, ax = plt.subplots(1, 2, figsize=(W, 2.6))
    a = ax[0]
    for ca2, mk in zip(sorted(dv.ca2.unique()), ("o", "s", "^")):
        s = dv[dv.ca2 == ca2]
        a.plot(s.rho, s.wq_formula_ms * 1e3, lw=1, label=f"$c_a^2$={ca2}: " + ("P-K (exact)" if ca2 == 1 else "Kingman"))
        a.plot(s.rho, s.wq_des_ms * 1e3, mk, ms=3, color=a.lines[-1].get_color(), mfc="none",
               label=f"$c_a^2$={ca2}: discrete-event simulation")
    a.set_yscale("log")
    a.set_xlabel(r"Utilization $\rho$")
    a.set_ylabel(r"Mean queueing delay ($\mu$s) at 300 Mbit/s")
    a.legend(frameon=False, fontsize=5.5)
    a.set_title("(a) Queueing delay: formula vs simulation", loc="left")
    a = ax[1]
    s = mt[(mt.cell == "station")]
    for case, ls in (("mean", "-"), ("p95", "--")):
        q = s[s.case == case]
        a.plot(q.v_kmh, q.peak_queue_delay_s, ls=ls, marker="o", ms=3, color=C["dl"],
               label=f"Peak queueing delay, {case.upper() if case == 'p95' else case} load")
        a.plot(q.v_kmh, q.drain_s, ls=ls, marker="s", ms=3, color=C["ul"], label=f"Backlog drain time, {case.upper() if case == 'p95' else case} load")
    a.set_xlabel("Speed of the passing train (km/h)")
    a.set_ylabel("Seconds")
    a.legend(frameon=False, fontsize=6)
    a.set_title("(b) Station cell: second HST passes a dwelling HST", loc="left")
    fig.tight_layout()
    save(fig, "Figure10_delay")


def fig11():
    s = pd.read_csv(DATA / "sensitivity.csv").iloc[::-1]
    base = s.rho_base.iloc[0]
    fig, a = plt.subplots(figsize=(W * 0.62, 2.6))
    y = np.arange(len(s))
    a.barh(y, s.rho_low - base, left=base, color=C["ul"], label="Low value")
    a.barh(y, s.rho_high - base, left=base, color=C["dl"], label="High value")
    a.axvline(base, color="k", lw=0.6)
    lab = (s.label.str.replace("Neighbour", "Neighbor").str.replace("+/-", "\u00b1", regex=False)
           .str.replace("x10", "\u00d710", regex=False))
    a.set_yticks(y, lab)
    a.set_xlabel(r"Mean $\rho_{DL}$, two HSTs in a line cell (S2)")
    a.legend(frameon=False, fontsize=6, loc="lower right")
    fig.tight_layout()
    save(fig, "Figure11_sensitivity")


if __name__ == "__main__":
    for f in (fig5, fig6, fig7, fig8, fig9, fig10, fig11):
        f()
    print("figures written to", FIG)
    print(json.loads((DATA / "summary.json").read_text())["n_runs"], "runs")
