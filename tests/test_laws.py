"""Checks that the model reproduces known laws and standard formulas.

Run: python -m pytest -q
"""
import numpy as np
import pytest

from hst5g import analysis, channel, config, corridor, delay, linkmodel, resources, traffic


@pytest.fixture(scope="module")
def cfg():
    return config.load()


@pytest.fixture(scope="module")
def kin(cfg):
    return corridor.build(cfg)


@pytest.fixture(scope="module")
def tr(cfg, kin):
    return traffic.simulate_train(cfg, kin, n_runs=30)


# ---------------------------------------------------------------- traffic
def test_clt_cv_scales_as_inverse_sqrt_n(cfg):
    """Sum of n i.i.d. user rates: CV = cv_1 / sqrt(n) (central limit / multiplexing)."""
    out = analysis.cv_vs_users(cfg, n_users=(5, 50, 200), m=20_000)
    for cv, th in zip(out["cv"], out["cv_theory"]):
        assert cv == pytest.approx(th, rel=0.08)


def test_multiplexing_gain_at_least_one(tr):
    """Quantiles are subadditive for positively skewed parts: sum of P95 >= P95 of sum."""
    wagons = [tr.wagon_dl_del[:, :, w] for w in range(tr.wagon_dl_del.shape[2])]
    assert traffic.multiplexing_gain(wagons) >= 1.0


def test_train_is_sum_of_wagons(cfg, tr):
    """Eq. (2): train traffic = sum over cars (+ declared operational flows)."""
    tel_dl, tel_ul = cfg.train.telemetry_mbps
    assert np.allclose(tr.train_dl, tr.wagon_dl_del.sum(axis=2) + tel_dl)
    assert np.allclose(tr.train_ul, tr.wagon_ul_del.sum(axis=2) + tel_ul + cfg.train.cctv_ul_mbps)


def test_wifi_cap_respected(cfg, kin):
    c = config.with_overrides(cfg, train__wifi_cap_mbps=10.0)
    t = traffic.simulate_train(c, kin, n_runs=4)
    assert np.all(t.wagon_dl_del + t.wagon_ul_del <= 10.0 + 1e-9)
    assert t.wifi_limited_share > 0


def test_lognormal_moments(cfg):
    rng = np.random.default_rng(0)
    x = traffic.per_user_samples(cfg, 400_000, rng, "dl")
    assert x.mean() == pytest.approx(cfg.passenger.dl_mean_mbps, rel=0.02)
    assert x.std() / x.mean() == pytest.approx(cfg.passenger.dl_cv, rel=0.05)


def test_reproducible(cfg, kin):
    a = traffic.simulate_train(cfg, kin, n_runs=3, seed=7).train_dl
    b = traffic.simulate_train(cfg, kin, n_runs=3, seed=7).train_dl
    assert np.array_equal(a, b)


# ------------------------------------------------------------- kinematics
def test_kinematics(cfg, kin):
    acc = np.diff(kin.v_ms)
    assert np.max(np.abs(acc)) <= cfg.journey.accel_ms2 + 1e-9
    shares = corridor.state_shares(kin)
    assert sum(shares.values()) == pytest.approx(1.0)
    assert all(shares[s] > 0 for s in corridor.STATES)
    assert len(kin.stop_minutes) == 3
    route_km = kin.x_m[-1] / 1000
    assert abs(route_km - cfg.journey.route_km) / cfg.journey.route_km < 0.01   # profile matches route length


# ------------------------------------------------------------------ radio
def test_doppler_formula():
    """f_D = v f_c / c: 350 km/h at 3.5 GHz -> 1135 Hz."""
    assert channel.doppler_hz(350, 3.5) == pytest.approx(350 / 3.6 * 3.5e9 / 299_792_458, rel=1e-12)
    assert channel.doppler_hz(350, 3.5) == pytest.approx(1135.0, abs=1.0)


def test_ici_small_offset():
    """(pi eps)^2 / 3, quadratic in speed."""
    r1 = channel.ici_ratio(100, 3.5, 30, 1.0)
    r2 = channel.ici_ratio(200, 3.5, 30, 1.0)
    assert r2 / r1 == pytest.approx(4.0)


def test_shannon_bound_never_exceeded(cfg):
    snr = np.linspace(-20, 40, 601)
    se = linkmodel.se_per_layer(snr, 0.0)
    assert np.all(se <= np.log2(1 + 10 ** (snr / 10)) + 1e-12)
    assert np.all(np.diff(se) >= 0)
    assert se.max() == pytest.approx(7.4063)


def test_peak_rate_38306(cfg):
    """TS 38.306 4.1.2: 2 layers, 256QAM, 273 PRB, 30 kHz, OH 0.14 -> about 1.17 Gbit/s."""
    assert linkmodel.peak_rate_38306(cfg, 2) == pytest.approx(1168.5, abs=1.0)


def test_pathloss_38901(cfg):
    d = np.array([50.0, 200.0, 1000.0, 3000.0])
    for model in ("rma", "uma"):
        los = channel.pathloss(d, 3.5, 35 if model == "rma" else 25, 1.5, model, True)
        nlos = channel.pathloss(d, 3.5, 35 if model == "rma" else 25, 1.5, model, False)
        assert np.all(np.diff(los) > 0)
        assert np.all(nlos >= los - 1e-9)
    # UMa LOS, d <= d_BP: 28 + 22 log10(d3D) + 20 log10(fc)
    d3 = np.sqrt(100 ** 2 + 23.5 ** 2)
    assert channel.pathloss(np.array([100.0]), 3.5, 25, 1.5, "uma", True)[0] == pytest.approx(
        28 + 22 * np.log10(d3) + 20 * np.log10(3.5))


def test_handover_availability(cfg):
    v = 360.0      # 100 m/s
    expect = 1 - 100 / cfg.radio.isd_m * cfg.radio.ho_interrupt_ms * 1e-3
    assert linkmodel.handover_availability(cfg, v) == pytest.approx(expect)


# -------------------------------------------------------------- resources
def test_tdd_fractions():
    a_dl, a_ul = resources.tdd_fractions("DDDSU")
    assert a_dl == pytest.approx(52 / 70) and a_ul == pytest.approx(16 / 70)
    assert a_dl + a_ul + 2 / 70 == pytest.approx(1.0)


def test_eq4_eq5_identity(cfg):
    """A load equal to the TDD capacity at SE eta needs exactly the DL budget: rho = 1."""
    eta = 3.15
    cap = resources.capacity_mbps(cfg, eta, "dl")
    assert resources.utilisation(cap / eta, cfg, "dl") == pytest.approx(1.0)


def test_eq6_consistent_with_eq5(cfg):
    a_dl, _ = resources.tdd_fractions(cfg.radio.tdd_pattern)
    budget = a_dl * resources.nominal_bw_mhz(cfg)
    other, hst = 20.0, 35.0
    n = resources.n_max(cfg, other, hst, "dl", 1.0)
    assert (other + n * hst) / budget <= 1.0 < (other + (n + 1) * hst) / budget


# ------------------------------------------------------------------ delay
@pytest.mark.parametrize("rho", [0.5, 0.8])
def test_pollaczek_khinchine_matches_simulation(cfg, rho):
    sim = delay.simulate_fifo(rho, 300.0, cfg, n_pkts=300_000, seed=3, ca2=1.0)
    assert sim["wq_ms"] == pytest.approx(float(delay.wait_kingman(rho, 300.0, cfg, 1.0)), rel=0.06)


def test_little_law(cfg):
    sim = delay.simulate_fifo(0.7, 300.0, cfg, n_pkts=100_000, seed=4, ca2=2.0)
    assert sim["l_direct"] == pytest.approx(sim["l_little"], rel=0.01)


def test_kingman_heavy_traffic(cfg):
    """Kingman is exact as rho -> 1; within 20% at rho = 0.9."""
    sim = delay.simulate_fifo(0.9, 300.0, cfg, n_pkts=400_000, seed=5, ca2=2.0)
    assert sim["wq_ms"] == pytest.approx(float(delay.wait_kingman(0.9, 300.0, cfg, 2.0)), rel=0.2)


def test_tdd_alignment(cfg):
    """All-DL pattern needs no wait for DL; DDDSU waits longer for UL than for DL."""
    assert delay.tdd_alignment_ms("D", 30, "dl") == 0.0
    assert delay.tdd_alignment_ms("DDDSU", 30, "ul") > delay.tdd_alignment_ms("DDDSU", 30, "dl")
