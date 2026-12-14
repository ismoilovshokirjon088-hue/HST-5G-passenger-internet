"""Run the full study and write every number used in the manuscript.

    python scripts/run_all.py            # reference run (about 2-3 min)
    python scripts/run_all.py --quick    # smaller Monte Carlo, for a smoke test

Outputs go to results/data (CSV / NPZ / JSON). Figures and tables are made
from these files by scripts/make_figures.py and scripts/make_tables.py.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hst5g import analysis as A          # noqa: E402
from hst5g import config, corridor, scenarios, traffic  # noqa: E402

OUT = ROOT / "results" / "data"


def main(quick: bool = False) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = config.load()
    n_runs = 40 if quick else cfg.simulation.n_runs
    m = 3000 if quick else cfg.cell.n_samples
    t0 = time.time()

    pd.DataFrame(config.parameter_table()).to_csv(OUT / "parameters.csv", index=False)

    kin = corridor.build(cfg)
    tr = traffic.simulate_train(cfg, kin, n_runs=n_runs)
    q = lambda a, p: np.percentile(a, p, axis=0)   # noqa: E731
    np.savez_compressed(
        OUT / "single_train.npz",
        minute=tr.minutes, clock_min=cfg.journey.start_clock_min + tr.minutes,
        activity=tr.activity,
        active_mean=tr.active.sum(axis=2).mean(axis=0),
        active_p5=q(tr.active.sum(axis=2), 5), active_p95=q(tr.active.sum(axis=2), 95),
        occupied_mean=tr.seats_occupied.sum(axis=2).mean(axis=0),
        wagon_dl_mean=tr.wagon_dl_del.mean(axis=0), wagon_dl_p5=q(tr.wagon_dl_del, 5),
        wagon_dl_p95=q(tr.wagon_dl_del, 95),
        train_dl_mean=tr.train_dl.mean(axis=0), train_dl_p5=q(tr.train_dl, 5),
        train_dl_p95=q(tr.train_dl, 95),
        train_ul_mean=tr.train_ul.mean(axis=0), train_ul_p5=q(tr.train_ul, 5),
        train_ul_p95=q(tr.train_ul, 95),
        v_kmh=kin.per_minute(kin.v_kmh), state=kin.per_minute(kin.state.astype(float), "first"),
        env=kin.per_minute(kin.env.astype(float), "first"),
        dl_per_seat_mean=tr.train_dl.mean(axis=0) / cfg.train.n_seats,
    )
    shares = corridor.state_shares(kin)

    res = scenarios.run_all(cfg, tr, m=m)
    summary = pd.DataFrame([scenarios.summary_row(cfg, r) for r in res.values()])
    summary.to_csv(OUT / "scenarios.csv", index=False)
    rows = []
    for k, r in res.items():
        for src in r.offered_dl:
            rows.append({"scenario": k, "source": src,
                         "dl_mean": float(np.mean(r.offered_dl[src])), "ul_mean": float(np.mean(r.offered_ul[src])),
                         "dl_p95": float(np.percentile(r.offered_dl[src], 95)),
                         "ul_p95": float(np.percentile(r.offered_ul[src], 95)),
                         "bw_dl_mean": float(np.mean(r.bw_dl[src])), "bw_ul_mean": float(np.mean(r.bw_ul[src])),
                         "se_dl": float(np.mean(r.offered_dl[src]) / max(np.mean(r.bw_dl[src]), 1e-12)),
                         "se_ul": float(np.mean(r.offered_ul[src]) / max(np.mean(r.bw_ul[src]), 1e-12))})
    pd.DataFrame(rows).to_csv(OUT / "scenario_sources.csv", index=False)

    pd.DataFrame(A.baselines(cfg, res, tr)).to_csv(OUT / "baselines.csv", index=False)
    pd.DataFrame(A.tdd_tradeoff(cfg, res)).to_csv(OUT / "tdd_tradeoff.csv", index=False)
    pd.DataFrame(A.meeting(cfg, res)).to_csv(OUT / "meeting.csv", index=False)
    pd.DataFrame(A.cctv_limit(cfg, res)).to_csv(OUT / "cctv_limit.csv", index=False)
    pd.DataFrame(A.n_max_table(cfg, res)).to_csv(OUT / "n_max.csv", index=False)
    pd.DataFrame(A.delay_validation(cfg, n_pkts=60_000 if quick else 400_000)).to_csv(
        OUT / "delay_validation.csv", index=False)
    pd.DataFrame(A.cv_vs_users(cfg)).to_csv(OUT / "clt_check.csv", index=False)
    pd.DataFrame(A.wifi_cap_sweep(cfg, kin, n_runs=n_runs)).to_csv(OUT / "wifi_cap.csv", index=False)

    sp = A.se_vs_speed(cfg, m=80 if quick else 400)
    pd.DataFrame(sp).to_csv(OUT / "se_vs_speed.csv", index=False)
    pos = A.se_vs_position(cfg, m=100 if quick else 400)
    np.savez_compressed(OUT / "se_vs_position.npz", y_m=pos["y_m"], tau=pos["tau"],
                        handset_train=pos["handset_train"])

    j = A.journey_utilisation(cfg, kin, tr, m_pool=300 if quick else 1500)
    np.savez_compressed(OUT / "journey_rho.npz", minute=j["minute"],
                        clock_min=cfg.journey.start_clock_min + j["minute"], env=j["env"], v_kmh=j["v_kmh"],
                        rho_dl_mean=j["rho_dl"].mean(axis=0), rho_dl_p5=q(j["rho_dl"], 5),
                        rho_dl_p95=q(j["rho_dl"], 95), rho_ul_mean=j["rho_ul"].mean(axis=0),
                        rho_ul_p5=q(j["rho_ul"], 5), rho_ul_p95=q(j["rho_ul"], 95))

    sens = A.sensitivity(cfg, kin, "S2", n_runs=20 if quick else 60, m=1500 if quick else 6000)
    pd.DataFrame(sens).to_csv(OUT / "sensitivity.csv", index=False)
    st = A.station_sensitivity(cfg, tr, m=m)
    pd.DataFrame(st).to_csv(OUT / "station_sensitivity.csv", index=False)

    agg = A.aggregation_levels(cfg, tr)
    meta = {
        "quick": quick, "n_runs": n_runs, "cell_samples": m, "seed": cfg.simulation.seed,
        "runtime_s": round(time.time() - t0, 1), "state_shares": shares,
        "aggregation": agg,
        "train_dl_journey_mean": float(tr.train_dl.mean()),
        "train_dl_mean_profile_min": float(tr.train_dl.mean(axis=0).min()),
        "train_dl_mean_profile_max": float(tr.train_dl.mean(axis=0).max()),
        "train_ul_journey_mean": float(tr.train_ul.mean()),
        "journey_rho_dl_mean": float(j["rho_dl"].mean()),
        "journey_rho_dl_p95": float(np.percentile(j["rho_dl"], 95)),
        "journey_rho_ul_mean": float(j["rho_ul"].mean()),
        "journey_rho_ul_p95": float(np.percentile(j["rho_ul"], 95)),
        "journey_share_rho_dl_gt_0_8": float(np.mean(j["rho_dl"] > 0.8)),
    }
    (OUT / "summary.json").write_text(json.dumps(meta, indent=2))
    print(summary.round(3).to_string())
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    main(ap.parse_args().quick)
