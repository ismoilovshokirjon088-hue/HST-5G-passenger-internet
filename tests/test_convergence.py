"""Monte Carlo size: 200 runs give a journey-mean DL with a 95% CI half-width below 1%."""
import numpy as np

from hst5g import config, corridor, traffic


def test_journey_mean_ci_below_one_percent():
    cfg = config.load()
    tr = traffic.simulate_train(cfg, corridor.build(cfg), n_runs=cfg.simulation.n_runs)
    per_run = tr.train_dl.mean(axis=1)
    half = 1.96 * per_run.std(ddof=1) / np.sqrt(len(per_run))
    assert half / per_run.mean() < 0.01
