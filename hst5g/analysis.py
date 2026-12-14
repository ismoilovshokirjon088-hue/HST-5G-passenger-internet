"""Analyses built on the model: baselines, speed effect, TDD trade-off,
journey trajectory, two-train meeting, delay check and sensitivity.

Each function returns plain dicts / arrays so that scripts/run_all.py can
write them to results/data and scripts/make_figures.py can plot them.
"""
from __future__ import annotations

import numpy as np

from . import channel, corridor, delay, linkmodel, resources, scenarios, traffic

TDD_PATTERNS = ("DDDSU", "DDSUU", "DSUUU", "DDDDDDDSUU")


# ------------------------------------------------------------ multiplexing
def aggregation_levels(cfg, tr: traffic.TrainTraffic, q: float = 95) -> dict:
    """P95 demand of the four ways to size one train's link (Mbit/s, DL).

    per_seat_static : every seat active at the per-user P95 rate;
    sum_wagon_peaks : sum of each wagon's own P95 (no multiplexing across cars);
    train_p95       : P95 of the aggregated train (what Eq. 2 gives);
    plus the multiplexing gain wagon -> train.
    """
    rng = np.random.default_rng(cfg.simulation.seed)
    per_user_p95 = np.percentile(traffic.per_user_samples(cfg, 200_000, rng, "dl"), q)
    per_seat_static = cfg.train.n_seats * per_user_p95
    wagons = [tr.wagon_dl_del[:, :, w] for w in range(tr.wagon_dl_del.shape[2])]
    sum_wagon_peaks = float(sum(np.percentile(w, q) for w in wagons))
    train_p95 = float(np.percentile(tr.train_dl, q))
    return {
        "per_user_p95_mbps": float(per_user_p95),
        "per_seat_static_mbps": float(per_seat_static),
        "sum_wagon_peaks_mbps": sum_wagon_peaks,
        "train_p95_mbps": train_p95,
        "train_mean_mbps": float(np.mean(tr.train_dl)),
        "gain_wagon_to_train": traffic.multiplexing_gain(wagons, q),
        "wifi_limited_share": float(tr.wifi_limited_share),
    }


def wifi_cap_sweep(cfg, kin, caps=(25, 50, 75, 100, 150, 300), n_runs=None) -> list[dict]:
    """Effect of the per-car Wi-Fi capacity (the wagon-level bottleneck of Eq. 2).

    Same seed for every capacity, so only the cap differs between rows.
    """
    rows = []
    for cap in caps:
        c = _cfg(cfg, train__wifi_cap_mbps=float(cap))
        tr = traffic.simulate_train(c, kin, n_runs=n_runs)
        off = tr.wagon_dl_off + tr.wagon_ul_off
        rows.append({"wifi_cap_mbps": cap,
                     "car_offered_p95_mbps": float(np.percentile(off, 95)),
                     "car_offered_max_mbps": float(off.max()),
                     "share_car_minutes_limited": float(tr.wifi_limited_share),
                     "train_dl_offered_p95": float(np.percentile(tr.train_dl_offered, 95)),
                     "train_dl_delivered_p95": float(np.percentile(tr.train_dl, 95)),
                     "dl_lost_share": float(1 - tr.wagon_dl_del.sum() / tr.wagon_dl_off.sum())})
    return rows


def cv_vs_users(cfg, n_users=(1, 5, 20, 50, 100, 200, 400), m=20_000, seed=3) -> dict:
    """Coefficient of variation of the sum of n i.i.d. user rates (CLT: ~1/sqrt(n))."""
    rng = np.random.default_rng(seed)
    out = {"n": list(n_users), "cv": [], "cv_theory": []}
    for n in n_users:
        s = traffic.per_user_samples(cfg, m * n, rng, "dl").reshape(m, n).sum(axis=1)
        out["cv"].append(float(s.std() / s.mean()))
        out["cv_theory"].append(float(cfg.passenger.dl_cv / np.sqrt(n)))
    return out


# -------------------------------------------------------------- baselines
def baselines(cfg, res: dict, tr: traffic.TrainTraffic) -> list[dict]:
    """Utilisation that each simpler dimensioning rule would report, against
    the channel-aware multi-source value (DL, mean and P95 over snapshots)."""
    rows = []
    a_dl, _ = resources.tdd_fractions(cfg.radio.tdd_pattern)
    budget = a_dl * resources.nominal_bw_mhz(cfg)
    se_ref = cfg.cell.se_reference
    agg = aggregation_levels(cfg, tr)
    for k, r in res.items():
        bw = np.sum(list(r.bw_dl.values()), axis=0)
        hst = [s for s in r.offered_dl if s.startswith("HST")]
        n_hst = len(hst)
        rows.append({
            "scenario": k,
            "channel_aware_mean": float(np.mean(bw) / budget),
            "channel_aware_p95": float(np.percentile(bw, 95) / budget),
            "constant_se_mean": float(np.mean(r.total("dl")) / (se_ref * budget)),
            "single_train_mean": float(np.mean(r.offered_dl[hst[0]]) / (se_ref * budget)) if n_hst else np.nan,
            "per_seat_static": float(n_hst * agg["per_seat_static_mbps"] / (se_ref * budget)),
            "sum_of_peaks": float((n_hst * agg["sum_wagon_peaks_mbps"]
                                   + sum(np.percentile(v, 95) for s, v in r.offered_dl.items() if s not in hst))
                                  / (se_ref * budget)),
        })
    return rows


# ------------------------------------------------------------ radio views
def se_vs_position(cfg, env="desert", v_kmh=230.0, n=181, m=400, seed=5) -> dict:
    """Median and P10/P90 TAU and in-car handset SE along one ISD (DL)."""
    rng = np.random.default_rng(seed)
    half = channel.isd_m(cfg, env) / 2
    y = np.linspace(-half, half, n)
    out = {"y_m": y}
    for term in ("tau", "handset_train"):
        yy = np.repeat(y, m)
        s, _ = channel.sinr_db(cfg, rng, yy, cfg.radio.track_offset_m, env, term, "dl", v_kmh)
        se = linkmodel.effective_se(cfg, s, "dl", term).reshape(n, m)
        out[term] = np.percentile(se, [10, 50, 90], axis=1)
    return out


def se_vs_speed(cfg, speeds=(0, 60, 120, 160, 230, 300, 350, 400, 500), residuals=(0.1, 1.0),
                env="desert", m=300, seed=6) -> dict:
    """Crossing-average TAU SE and handover availability vs speed."""
    out = {"v_kmh": list(speeds), "doppler_hz": [float(channel.doppler_hz(v, cfg.radio.fc_ghz)) for v in speeds],
           "availability": [float(linkmodel.handover_availability(cfg, v)) for v in speeds]}
    for res_ in residuals:
        c = _cfg(cfg, radio__doppler_residual=res_)
        vals = []
        for v in speeds:
            rng = np.random.default_rng(seed)   # common random numbers across speeds
            se = scenarios._tau_se(c, rng, m, env, max(v, 1e-3), "dl")
            vals.append(float(np.mean(se) * linkmodel.handover_availability(c, v)))
        out[f"se_res_{res_}"] = vals
        out[f"ici_db_res_{res_}"] = [float(10 * np.log10(max(channel.ici_ratio(v, c.radio.fc_ghz, c.radio.scs_khz, res_), 1e-30)))
                                     for v in speeds]
    return out


def _cfg(cfg, **kw):
    from .config import with_overrides
    return with_overrides(cfg, **kw)


# ------------------------------------------------------------- TDD
def tdd_tradeoff(cfg, res: dict, patterns=TDD_PATTERNS) -> list[dict]:
    rows = []
    for pat in patterns:
        a_dl, a_ul = resources.tdd_fractions(pat)
        for k, r in res.items():
            bdl = np.sum(list(r.bw_dl.values()), axis=0)
            bul = np.sum(list(r.bw_ul.values()), axis=0)
            rdl = resources.utilisation(bdl, cfg, "dl", pat)
            rul = resources.utilisation(bul, cfg, "ul", pat)
            rows.append({"pattern": pat, "alpha_dl": a_dl, "alpha_ul": a_ul, "scenario": k,
                         "rho_dl_mean": float(np.mean(rdl)), "rho_dl_p95": float(np.percentile(rdl, 95)),
                         "rho_ul_mean": float(np.mean(rul)), "rho_ul_p95": float(np.percentile(rul, 95)),
                         "max_rho_p95": float(max(np.percentile(rdl, 95), np.percentile(rul, 95)))})
    return rows


# -------------------------------------------------- journey trajectory
def journey_utilisation(cfg, kin: corridor.Kinematics, tr: traffic.TrainTraffic,
                        m_pool: int = 600, seed: int = 11) -> dict:
    """rho_DL(t), rho_UL(t) of the cell serving the train, minute by minute.

    For every minute the train's offered traffic (each MC run) is divided by
    the crossing-average TAU SE of the environment and speed of that minute;
    the cell's background users of that environment are added.
    """
    rng = np.random.default_rng(seed)
    env_min = kin.per_minute(kin.env.astype(float), "first").astype(int)
    v_min = kin.per_minute(kin.v_kmh)
    R, T = tr.train_dl.shape
    T = min(T, len(env_min))
    bw = {"dl": np.zeros((R, T)), "ul": np.zeros((R, T))}
    pools = {}
    for t in range(T):
        env = corridor.ENVIRONMENTS[env_min[t]]
        vb = int(round(v_min[t] / 20) * 20)
        key = (env, vb)
        if key not in pools:
            pools[key] = {}
            avail = linkmodel.handover_availability(cfg, vb, channel.isd_m(cfg, env))
            bg = cfg.cell.background_users_urban if scenarios.channel.ENV_MODEL[env] == "uma" \
                else cfg.cell.background_users_rural
            for d in ("dl", "ul"):
                se = scenarios._tau_se(cfg, rng, m_pool, env, float(vb), d) * avail
                g = scenarios._handset_group(cfg, rng, int(bg), m_pool, env, "handset")
                pools[key][d] = (se, g[d][1])
        for d, arr in (("dl", tr.train_dl), ("ul", tr.train_ul)):
            se, bgbw = pools[key][d]
            i = rng.integers(0, m_pool, R)
            bw[d][:, t] = arr[:, t] / np.maximum(se[i], 1e-9) + bgbw[rng.integers(0, m_pool, R)]
    rho_dl = resources.utilisation(bw["dl"], cfg, "dl")
    rho_ul = resources.utilisation(bw["ul"], cfg, "ul")
    return {"minute": np.arange(T), "rho_dl": rho_dl, "rho_ul": rho_ul,
            "env": env_min[:T], "v_kmh": v_min[:T]}


# ------------------------------------------------------- two-train meeting
def meeting(cfg, res: dict, speeds=(120, 160, 230, 300, 350)) -> list[dict]:
    """Two HSTs in one cell (fluid model of the transient).

    Line cell (S1 -> S2): opposite-direction trains share a cell for
    ISD/(v1+v2) on average. Station cell (S4 -> S5): a passing train shares
    the cell with the dwelling one for ISD_urban/v. While both are present the
    load is the two-train scenario; if rho > 1 the excess R(1 - 1/rho) piles
    up as a backlog that drains afterwards at the spare rate of the
    one-train cell. Train traffic is held constant over the co-presence
    (seconds, shorter than the 60-s traffic step).
    """
    rows = []
    pairs = (("line", "S1", "S2", channel.isd_m(cfg, "desert"), 2.0),
             ("station", "S4", "S5", channel.isd_m(cfg, "station"), 1.0))
    for cell, k1, k2, isd, nv in pairs:
        r1, r2 = res[k1], res[k2]
        rho1, R1 = float(np.mean(r1.rho_dl)), float(np.mean(r1.total("dl")))
        spare = R1 / rho1 * (1 - rho1) if rho1 < 1 else 0.0
        for v in speeds:
            tau = isd / (nv * v / 3.6)
            for label, q in (("mean", None), ("p95", 95)):
                rho2 = float(np.mean(r2.rho_dl) if q is None else np.percentile(r2.rho_dl, q))
                R2 = float(np.mean(r2.total("dl")) if q is None else np.percentile(r2.total("dl"), q))
                backlog = R2 * (1 - 1 / rho2) * tau if rho2 > 1 else 0.0
                drain = backlog / spare if (backlog and spare) else (np.inf if backlog else 0.0)
                rows.append({"cell": cell, "v_kmh": v, "copresence_s": float(tau), "case": label,
                             "rho_meeting": rho2, "rho_single": rho1, "backlog_mbit": float(backlog),
                             "drain_s": float(drain),
                             # queueing delay of the last bit of the backlog at the cell rate C = R/rho
                             "peak_queue_delay_s": float(backlog / (R2 / rho2)) if backlog else 0.0})
    return rows


def cctv_limit(cfg, res: dict, keys=("S2", "S5")) -> list[dict]:
    """Onboard CCTV uplink per train at which the UL (DDDSU) reaches the DL utilisation
    and rho_UL = 1 (P95), with everything else fixed."""
    a_dl, a_ul = resources.tdd_fractions(cfg.radio.tdd_pattern)
    budget_ul = a_ul * resources.nominal_bw_mhz(cfg)
    rows = []
    for k in keys:
        r = res[k]
        hst = [s for s in r.bw_ul if s.startswith("HST")]
        se_ul = float(np.mean(np.sum([r.offered_ul[s] for s in hst], axis=0))
                      / np.mean(np.sum([r.bw_ul[s] for s in hst], axis=0)))
        rho_ul = float(np.percentile(r.rho_ul, 95))
        rho_dl = float(np.percentile(r.rho_dl, 95))
        per_mbps = len(hst) / (se_ul * budget_ul)          # d rho_UL / d CCTV per train
        c0 = cfg.train.cctv_ul_mbps
        rows.append({"scenario": k, "se_ul_tau": se_ul, "rho_ul_p95": rho_ul, "rho_dl_p95": rho_dl,
                     "cctv_at_rho_ul_1": float(c0 + (1 - rho_ul) / per_mbps),
                     "cctv_at_rho_ul_eq_dl": float(c0 + (min(rho_dl, 1) - rho_ul) / per_mbps)})
    return rows


# ---------------------------------------------------------- delay checks
def delay_validation(cfg, capacity_mbps=300.0, rhos=(0.3, 0.5, 0.7, 0.8, 0.9), ca2s=(1, 2, 4),
                     n_pkts=200_000) -> list[dict]:
    rows = []
    for ca2 in ca2s:
        for r in rhos:
            sim = delay.simulate_fifo(r, capacity_mbps, cfg, n_pkts=n_pkts, seed=int(100 * r) + ca2, ca2=ca2)
            rows.append({"ca2": ca2, "rho": r, "wq_formula_ms": float(delay.wait_kingman(r, capacity_mbps, cfg, ca2)),
                         "wq_des_ms": sim["wq_ms"], "L_little": sim["l_little"], "L_direct": sim["l_direct"],
                         "rho_hat": sim["rho_hat"]})
    return rows


# ------------------------------------------------------------ Eq. (6)
def n_max_table(cfg, res: dict, targets=(0.8, 1.0)) -> list[dict]:
    rows = []
    for k in ("S1", "S4"):
        r = res[k]
        hst = [s for s in r.bw_dl if s.startswith("HST")][0]
        other = np.sum([v for s, v in r.bw_dl.items() if not s.startswith("HST")], axis=0)
        for tgt in targets:
            for stat in ("mean", "p95"):
                f = np.mean if stat == "mean" else (lambda x: np.percentile(x, 95))
                rows.append({"cell": k, "rho_target": tgt, "statistic": stat,
                             "b_hst_mhz": float(f(r.bw_dl[hst])), "b_other_mhz": float(f(other)),
                             "n_max_channel_aware": resources.n_max(cfg, float(f(other)), float(f(r.bw_dl[hst])), "dl", tgt),
                             "n_max_constant_se": resources.n_max(
                                 cfg, float(f(r.total("dl") - r.offered_dl[hst])) / cfg.cell.se_reference,
                                 float(f(r.offered_dl[hst])) / cfg.cell.se_reference, "dl", tgt)})
    return rows


# ------------------------------------------------------------ sensitivity
SENSITIVITY = [
    # (dotted parameter, low, high, label)
    ("passenger.dl_mean_mbps", 0.8, 1.2, "Per-user DL demand"),
    ("passenger.activity_peak", 0.8, 1.2, "Peak passenger activity"),
    ("train.load_factor", 0.8, 1.0 / 0.85, "Seat occupancy"),
    ("cell.background_users_rural", 0.8, 1.2, "Background users"),
    ("radio.isd_m", 0.8, 1.2, "Inter-site distance"),
    ("radio.neighbour_load", 0.8, 1.2, "Neighbour-cell load"),
    ("radio.snr_gap_db", -1.0, 1.0, "SNR gap (+/-1 dB)"),
    ("radio.bs_tx_dbm", -3.0, 3.0, "BS power (+/-3 dB)"),
    ("radio.shadow_sigma_nlos_db", 0.8, 1.2, "Shadowing sigma"),
    ("radio.doppler_residual", 0.0, 10.0, "Doppler residual (0 / x10)"),
]


def sensitivity(cfg, kin, scenario="S2", n_runs=40, m=3000) -> list[dict]:
    """One-at-a-time variation; multiplicative unless the label says +/- dB."""
    base_tr = traffic.simulate_train(cfg, kin, n_runs=n_runs)
    base = scenarios.run_scenario(cfg, scenario, base_tr, m=m)
    b0 = float(np.mean(base.rho_dl))
    rows = []
    for dotted, lo, hi, label in SENSITIVITY:
        sec, key = dotted.split(".")
        v0 = getattr(getattr(cfg, sec), key)
        additive = "dB" in label
        vals = []
        for f in (lo, hi):
            v = v0 + f if additive else v0 * f
            if key == "background_users_rural":
                v = int(round(v))
            c = _cfg(cfg, **{f"{sec}__{key}": v})
            t = traffic.simulate_train(c, kin, n_runs=n_runs) if sec in ("passenger", "train") else base_tr
            vals.append(float(np.mean(scenarios.run_scenario(c, scenario, t, m=m).rho_dl)))
        rows.append({"parameter": dotted, "label": label, "base_value": v0,
                     "rho_base": b0, "rho_low": vals[0], "rho_high": vals[1],
                     "swing": abs(vals[1] - vals[0])})
    rows.sort(key=lambda r: -r["swing"])
    return rows


def station_sensitivity(cfg, train, scenarios_=("S4", "S5"), factors=(0.8, 1.0, 1.2),
                        m=3000) -> list[dict]:
    """Vary the number of active station users at the boarding peak in the
    station-cell scenarios; same train traffic and random numbers per case."""
    n0 = cfg.cell.station_users_peak
    rows = []
    for key in scenarios_:
        for f in factors:
            n = int(round(n0 * f))
            r = scenarios.run_scenario(cfg, key, train, m=m) if f == 1.0 else \
                scenarios.run_scenario(_cfg(cfg, cell__station_users_peak=n), key, train, m=m)
            rows.append({"scenario": key, "factor": f, "station_users_peak": n,
                         "rho_dl_mean": float(np.mean(r.rho_dl)),
                         "rho_dl_p95": float(np.percentile(r.rho_dl, 95)),
                         "p_overload_dl": float(np.mean(r.rho_dl > 1))})
    return rows
