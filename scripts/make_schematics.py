"""Schematic Figures 3 and 4 of the revised manuscript (resource model and workflow).

Run: python scripts/make_schematics.py  -> results/figures/Figure3_*.png/.pdf, Figure4_*.png/.pdf
Coordinates are in inches, so the icons keep their shape.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge

OUT = Path(__file__).resolve().parents[1] / "results" / "figures"
plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans",
                     "svg.fonttype": "none", "pdf.fonttype": 42})
W = 6.9
FILL = ["#e4eefa", "#e6f3e1", "#fdeedd", "#efe6f7", "#dcf1f1"]
HEAD = ["#cfe0f5", "#d3ebcb", "#fbd9b4", "#ddcdee", "#bfe5e5"]
EDGE = ["#2f6db5", "#3d8c3d", "#d27a12", "#7b52ab", "#1f8a8f"]
DARK = "#1f2d3d"


# ---------- primitives ----------
def canvas(h):
    fig = plt.figure(figsize=(W, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, h); ax.set_aspect("equal"); ax.set_axis_off()
    return fig, ax


def rbox(ax, x, y, w, h, fc="white", ec="#9aa5b1", lw=0.7, ls="-", r=0.05, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))


def txt(ax, x, y, s, size=6.2, **kw):
    kw.setdefault("ha", "center"); kw.setdefault("va", "center"); kw.setdefault("color", DARK)
    ax.text(x, y, s, fontsize=size, zorder=6, **kw)


def chevron(ax, x, y, w, h, k, title, sub, first=False):
    d = 0.12
    pts = [(x, y), (x + w - d, y), (x + w, y + h / 2), (x + w - d, y + h), (x, y + h)]
    if not first:
        pts.append((x + d, y + h / 2))
    ax.add_patch(Polygon(pts, closed=True, fc=HEAD[k], ec=EDGE[k], lw=0.8, zorder=2))
    cx = x + w / 2 + (0 if first else d / 4)
    txt(ax, cx, y + h * 0.65, title, 6.6, weight="bold")
    txt(ax, cx, y + h * 0.28, sub, 6.0)


def arrow(ax, x0, y0, x1, y1, color="#2f6db5", lw=1.3, ms=9):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=ms, lw=lw,
                                 color=color, zorder=4, shrinkA=0, shrinkB=0))


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=600, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


# ---------- icons (centre cx, cy; size s in inches) ----------
def icon_train(ax, cx, cy, s, c):
    w, h = s * 1.4, s * 0.55
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={h*0.4}",
                                fc=c, ec="none", zorder=5))
    for i in range(4):
        ax.add_patch(Rectangle((cx - w / 2 + w * (0.12 + 0.19 * i), cy), w * 0.12, h * 0.25, fc="white",
                               ec="none", zorder=6))
    for dx in (-0.28, 0.28):
        ax.add_patch(Circle((cx + dx * w, cy - h / 2), h * 0.15, fc=DARK, ec="none", zorder=6))


def icon_people(ax, cx, cy, s, c, n=2):
    offs = [-0.28, 0.28] if n == 2 else [-0.42, 0, 0.42]
    for i, dx in enumerate(offs):
        sc = 1.0 if (n == 3 and i == 1) else 0.85
        x = cx + dx * s
        ax.add_patch(Circle((x, cy + 0.17 * s * sc), 0.13 * s * sc, fc=c, ec="none", zorder=5))
        ax.add_patch(Wedge((x, cy - 0.24 * s), 0.27 * s * sc, 0, 180, fc=c, ec="none", zorder=5))


def icon_tower(ax, cx, cy, s, c):
    ax.add_patch(Polygon([(cx - 0.22 * s, cy - 0.5 * s), (cx, cy + 0.25 * s), (cx + 0.22 * s, cy - 0.5 * s)],
                         closed=True, fill=False, ec=c, lw=1.1, zorder=5))
    ax.plot([cx - 0.14 * s, cx + 0.14 * s], [cy - 0.25 * s] * 2, color=c, lw=0.8, zorder=5)
    ax.add_patch(Circle((cx, cy + 0.3 * s), 0.06 * s, fc=c, ec="none", zorder=5))
    for r in (0.22, 0.38):
        for a0 in (-40, 140):
            ax.add_patch(Arc((cx, cy + 0.3 * s), 2 * r * s, 2 * r * s, theta1=a0, theta2=a0 + 80,
                             color=c, lw=1.0, zorder=5))


def icon_gear(ax, cx, cy, s, c):
    n = 40
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.where((np.arange(n) // 2) % 2 == 0, 0.32, 0.24) * s
    ax.add_patch(Polygon(np.c_[cx + r * np.cos(t), cy + r * np.sin(t)], closed=True, fc=c, ec="none", zorder=5))
    ax.add_patch(Circle((cx, cy), 0.1 * s, fc="white", ec="none", zorder=6))


def icon_gauge(ax, cx, cy, s, c):
    ax.add_patch(Wedge((cx, cy - 0.15 * s), 0.45 * s, 0, 180, width=0.12 * s, fc=c, ec="none", zorder=5))
    a = np.deg2rad(55)
    ax.plot([cx, cx + 0.36 * s * np.cos(a)], [cy - 0.15 * s, cy - 0.15 * s + 0.36 * s * np.sin(a)],
            color=DARK, lw=1.2, zorder=6, solid_capstyle="round")
    ax.add_patch(Circle((cx, cy - 0.15 * s), 0.05 * s, fc=DARK, ec="none", zorder=6))


def icon_spectrum(ax, cx, cy, s, c):
    hs = [0.35, 0.6, 0.45, 0.8, 0.55, 0.3]
    bw = 0.13 * s
    x0 = cx - len(hs) * bw * 0.6
    for i, hh in enumerate(hs):
        ax.add_patch(Rectangle((x0 + i * bw * 1.2, cy - 0.4 * s), bw, hh * s, fc=c, ec="none", zorder=5))
    ax.plot([x0 - 0.03, x0 + len(hs) * bw * 1.2], [cy - 0.4 * s] * 2, color=DARK, lw=0.8, zorder=6)


def icon_donut(ax, cx, cy, s, c, frac=0.72):
    ax.add_patch(Wedge((cx, cy), 0.45 * s, 90 - 360 * frac, 90, width=0.16 * s, fc=c, ec="none", zorder=5))
    ax.add_patch(Wedge((cx, cy), 0.45 * s, 90, 450 - 360 * frac, width=0.16 * s, fc="#b9c7d6", ec="none",
                       zorder=5))
    txt(ax, cx, cy, r"$\rho$", 9)


# ---------- Figure 3: radio-resource model ----------
def fig3():
    H = 3.8
    fig, ax = canvas(H)
    n, gap = 5, 0.06
    cw = (W - (n - 1) * gap) / n
    ch = 0.42
    top = H - 0.02 - ch
    py0, py1 = 1.0, top - 0.06
    heads = [("1. Cell traffic", "per source, DL and UL"), ("2. Radio link", "of each source"),
             ("3. Spectral eff.", "and availability"), ("4. Bandwidth", "required, TDD shares"),
             ("5. Utilization", "train bound and delay")]
    xs = [i * (cw + gap) for i in range(n)]
    for i, (t, s) in enumerate(heads):
        chevron(ax, xs[i], top, cw, ch, i, t, s, first=(i == 0))
        rbox(ax, xs[i] + 0.02, py0, cw - 0.04, py1 - py0, fc=FILL[i], ec=EDGE[i], ls=(0, (4, 2)), lw=0.7, r=0.06)
    ix, iw = 0.08, cw - 0.16

    # 1: sources
    x, k = xs[0], 0
    rows = [(icon_train, "HST", "roof relay (TAU)"), (icon_train, "Conventional", "train, handsets"),
            (lambda a, cx, cy, s, c: icon_people(a, cx, cy, s, c, 3), "Station", "users"),
            (lambda a, cx, cy, s, c: icon_people(a, cx, cy, s, c, 2), "Background", "users"),
            (icon_gear, "Railway", "IoT")]
    rh, y = 0.33, py1 - 0.06
    for f, l1, l2 in rows:
        y -= rh
        rbox(ax, x + ix, y, iw, rh - 0.05, ec=EDGE[k], lw=0.6, r=0.04, z=3)
        f(ax, x + 0.3, y + (rh - 0.05) / 2, 0.24, EDGE[k])
        txt(ax, x + 0.53, y + (rh - 0.05) / 2, f"{l1}\n{l2}", 6.1, ha="left", linespacing=1.15)
    rbox(ax, x + ix, py0 + 0.07, iw, 0.24, fc="#f7fbff", ec=EDGE[k], lw=0.6, r=0.04, z=3)
    txt(ax, x + cw / 2, py0 + 0.19, r"$R_k^q(t)$, Eqs. (1)–(4)", 6.4)

    # 2: radio link
    x, k = xs[1], 1
    icon_tower(ax, x + cw / 2, py1 - 0.33, 0.42, EDGE[k])
    yb = py1 - 0.66
    rbox(ax, x + ix, yb - 4 * 0.215 - 0.05, iw, 4 * 0.215 + 0.07, ec=EDGE[k], lw=0.6, r=0.04, z=3)
    items = ["Path loss and LOS", "Correlated shadowing", "Inter-cell interference", "Doppler ICI, Eqs. (5), (7)"]
    for j, it in enumerate(items):
        yy = yb - 0.1 - j * 0.215
        ax.add_patch(Circle((x + 0.16, yy), 0.022, fc=EDGE[k], ec="none", zorder=6))
        txt(ax, x + 0.21, yy, it, 5.7, ha="left")
    rbox(ax, x + ix, py0 + 0.07, iw, 0.5, fc="#f7fff4", ec=EDGE[k], lw=0.6, r=0.04, z=3)
    txt(ax, x + cw / 2, py0 + 0.38, r"$\mathrm{SINR}_k=\dfrac{S_k}{N_k+I_k+S_k\beta_{\mathrm{ICI}}}$", 6.4)
    txt(ax, x + cw / 2, py0 + 0.14, "Eq. (6)", 6.0)

    # 3: spectral efficiency
    x, k = xs[2], 2
    icon_gauge(ax, x + cw / 2, py1 - 0.28, 0.5, EDGE[k])
    rbox(ax, x + ix, py1 - 1.22, iw, 0.66, ec=EDGE[k], lw=0.6, r=0.04, z=3)
    txt(ax, x + cw / 2, py1 - 0.75, r"$\eta_k^q$: SNR-gap Shannon,")
    txt(ax, x + cw / 2, py1 - 0.93, "mapped to the TS 38.214")
    txt(ax, x + cw / 2, py1 - 1.1, "CQI table, Eq. (8)")
    rbox(ax, x + ix, py0 + 0.07, iw, 0.62, fc="#fffaf2", ec=EDGE[k], lw=0.6, r=0.04, z=3)
    txt(ax, x + cw / 2, py0 + 0.56, "Handover availability")
    txt(ax, x + cw / 2, py0 + 0.34, r"$h_k=1-\dfrac{v\,T_{\mathrm{HO}}}{\mathrm{ISD}}$", 6.6)
    txt(ax, x + cw / 2, py0 + 0.13, "Eq. (9)", 6.0)

    # 4: required bandwidth
    x, k = xs[3], 3
    icon_spectrum(ax, x + cw / 2, py1 - 0.26, 0.5, EDGE[k])
    rbox(ax, x + ix, py1 - 1.22, iw, 0.66, ec=EDGE[k], lw=0.6, r=0.04, z=3)
    txt(ax, x + cw / 2, py1 - 0.84, r"$B_{\mathrm{req}}^q=\sum_k\dfrac{R_k^q}{\eta_k^q\,h_k}$", 7.2)
    txt(ax, x + cw / 2, py1 - 1.12, "Eq. (10)", 6.0)
    rbox(ax, x + ix, py0 + 0.07, iw, 0.62, fc="#fbf7ff", ec=EDGE[k], lw=0.6, r=0.04, z=3)
    txt(ax, x + cw / 2, py0 + 0.56, "TDD pattern DDDSU")
    txt(ax, x + cw / 2, py0 + 0.37, r"$\alpha_{\mathrm{DL}}=0.743,\ \alpha_{\mathrm{UL}}=0.229$")
    txt(ax, x + cw / 2, py0 + 0.17, r"$B_{\mathrm{nom}}=2\times100$ MHz")

    # 5: utilization
    x, k = xs[4], 4
    icon_donut(ax, x + cw / 2, py1 - 0.31, 0.5, EDGE[k])
    rbox(ax, x + ix, py1 - 1.22, iw, 0.6, ec=EDGE[k], lw=0.6, r=0.04, z=3)
    txt(ax, x + cw / 2, py1 - 0.87, r"$\rho^q=\dfrac{B_{\mathrm{req}}^q}{\alpha_q\,B_{\mathrm{nom}}}$", 7.2)
    txt(ax, x + cw / 2, py1 - 1.13, "Eq. (11)", 6.0)
    rbox(ax, x + ix, py0 + 0.07, iw, 0.62, fc="#f4fcfc", ec=EDGE[k], lw=0.6, r=0.04, z=3)
    txt(ax, x + cw / 2, py0 + 0.56, r"$N_{\max}$ trains, Eq. (12)", 6.0)
    txt(ax, x + cw / 2, py0 + 0.37, "Queueing and TDD wait,", 6.0)
    txt(ax, x + cw / 2, py0 + 0.19, "backlog, Eqs. (14)–(16)", 6.0)

    for i in range(1, n):
        arrow(ax, xs[i] - gap - 0.03, (py0 + py1) / 2, xs[i] + 0.05, (py0 + py1) / 2, ms=8)

    # calculation chain
    rbox(ax, 0.02, 0.03, W - 0.04, 0.88, fc="#f3f7fb", ec="#6f8fb3", lw=0.7, r=0.06)
    txt(ax, W / 2, 0.76, "Calculation chain for every source and direction", 7, weight="bold")
    chain = [r"$R_k^q(t)$", r"$\mathrm{SINR}_k$", r"$\eta_k^q,\ h_k$", r"$B_{\mathrm{req}}^q$",
             r"$\rho^q,\ N_{\max},\ W_q$"]
    bw, bh, by = 0.95, 0.38, 0.13
    for i, s in enumerate(chain):
        cx = xs[i] + cw / 2
        rbox(ax, cx - bw / 2, by, bw, bh, fc=HEAD[i], ec=EDGE[i], lw=0.7, r=0.05, z=3)
        txt(ax, cx, by + bh / 2, s, 7.4)
        if i:
            arrow(ax, xs[i - 1] + cw / 2 + bw / 2 + 0.03, by + bh / 2, cx - bw / 2 - 0.03, by + bh / 2, ms=8)
    save(fig, "Figure3_resource_model")


# ---------- Figure 4: evaluation workflow ----------
def card(ax, x, y, w, h, text, k, fc="white", italic=False):
    rbox(ax, x, y, w, h, fc=fc, ec="#8f99a6", lw=0.6, r=0.03, z=3)
    ax.add_patch(Rectangle((x, y + 0.01), 0.045, h - 0.02, fc=EDGE[k], ec="none", zorder=4))
    txt(ax, x + 0.09, y + h / 2, text, 6.1, ha="left", linespacing=1.15, style="italic" if italic else "normal")


def column(ax, x, y_top, w, items, k, gap_arrow=True, ch=0.4, step=0.53):
    y = y_top
    for j, t in enumerate(items):
        y -= step
        card(ax, x, y + (step - ch), w, ch, t, k)
        if gap_arrow and j < len(items) - 1:
            arrow(ax, x + w / 2, y + (step - ch) - 0.01, x + w / 2, y + 0.01, color=DARK, lw=0.8, ms=6)
    return y


def fig4():
    H = 3.35
    fig, ax = canvas(H)
    n, gap = 5, 0.13
    cw = (W - (n - 1) * gap) / n
    heads = ["Inputs", "Hierarchical\ntraffic model", "Radio-resource\nmodel", "Delay and\nchecks",
             "Reported\nresults"]
    top, hh = H - 0.03, 0.42
    xs = [i * (cw + gap) for i in range(n)]
    for i, t in enumerate(heads):
        x = xs[i]
        rbox(ax, x, 0.03, cw, top - 0.03, fc="white", ec="#5d6b7a", lw=0.8, r=0.06)
        ax.add_patch(FancyBboxPatch((x + 0.012, top - hh), cw - 0.024, hh - 0.012,
                                    boxstyle="round,pad=0,rounding_size=0.05", fc=HEAD[i], ec="none", zorder=2))
        txt(ax, x + cw / 2, top - hh / 2 - 0.005, t, 7.2, weight="bold", linespacing=1.1)
        if i:
            arrow(ax, x - gap + 0.015, (top - hh) / 2 + 0.03, x - 0.015, (top - hh) / 2 + 0.03, color=DARK,
                  lw=1.0, ms=8)
    ix, iw = 0.07, cw - 0.14
    y0 = top - hh - 0.08

    # inputs
    column(ax, xs[0] + ix, y0, iw, ["Route and timetable:\n1022 km, three stops", "Train: 7 cars,\n389 seats",
                                    "Traffic, radio and TDD\nparameters (Table 1)",
                                    "Cell scenarios S1–S5\n(Table 2)"], 0, gap_arrow=False, ch=0.48, step=0.6)
    # traffic hierarchy
    column(ax, xs[1] + ix, y0, iw, ["User: on/off sessions", "Car: Wi-Fi limit", "Train: + CCTV and\ntelemetry",
                                    "Cell: + station, back-\nground and IoT users"], 1, ch=0.4, step=0.52)
    card(ax, xs[1] + ix, 0.1, iw, 0.4, "DL and UL apart;\n200 Monte Carlo runs", 1, fc="#f2faef",
         italic=True)
    # radio-resource
    column(ax, xs[2] + ix, y0, iw, ["SINR and spectral\nefficiency of each\nsource (Eqs. 5–9)",
                                    "Required bandwidth,\nDL and UL (Eq. 10)",
                                    "Utilization and train\nbound (Eqs. 11, 12)"], 2, ch=0.56, step=0.8)
    # delay and checks
    column(ax, xs[3] + ix, y0, iw, ["Queueing delay and\nTDD wait (Eqs. 14, 15)",
                                    "Train-meeting\nbacklog (Eq. 16)", "Simpler sizing rules\nand 3GPP target",
                                    "One-at-a-time\nsensitivity"], 3, ch=0.44, step=0.6)
    # results
    res = ["Fig. 5: traffic of\none train", "Figs. 6–8: cell traffic,\nSE and utilization",
           "Fig. 9: utilization\nover the journey", "Fig. 10: delay", "Fig. 11: sensitivity",
           "Tables 3–6: values,\nrules and train bound"]
    y = y0
    for t in res:
        h = 0.4 if "\n" in t else 0.29
        y -= h + 0.07
        card(ax, xs[4] + ix, y, iw, h, t, 4)
    save(fig, "Figure4_workflow")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig3()
    fig4()
    print("schematics written to", OUT)
