"""The A4 decision law must behave on simulated data before any real outcome is seen (PREREG §13.4)."""
import pytest

from exocortex.efficacy import analysis as A

FAST = dict(n_flips=1000, n_boot=500)


def test_holm_matches_textbook():
    assert A.holm([0.01, 0.04, 0.03, 0.005]) == pytest.approx([0.03, 0.06, 0.06, 0.02])


def test_sign_flip_p_is_never_zero_and_symmetric():
    assert 0 < A.sign_flip_p([0.5] * 20, n_flips=500) < 0.01
    assert A.sign_flip_p([0.3, -0.3] * 10, n_flips=500) > 0.5


def test_large_true_effect_is_promoted():
    trials = A.simulate(effects={"A1": 0.0, "A2": 0.30}, seed=3)
    r = A.analyse(trials, **FAST)
    c = next(c for c in r["contrasts"] if (c["treat"], c["ref"]) == ("A2", "A0"))
    assert c["disposition"] == 1, c


def test_true_null_is_never_promoted_and_tight_null_is_minus_one():
    trials = A.simulate(effects={"A1": 0.0, "A2": 0.0}, n_tasks=120, replicates=5, task_sd=0.05, seed=4)
    r = A.analyse(trials, **FAST)
    for c in r["contrasts"]:
        assert c["disposition"] != 1
    c = next(c for c in r["contrasts"] if (c["treat"], c["ref"]) == ("A2", "A0"))
    assert c["disposition"] == -1, c


def test_low_delivery_blocks_promotion():
    trials = A.simulate(effects={"A2": 0.30}, delivery=0.5, seed=5)
    r = A.analyse(trials, contrasts=(("A2", "A0"),), **FAST)
    c = r["contrasts"][0]
    assert c["disposition"] != 1 and "delivery" in c["reason"], c


def test_excluded_trials_are_dropped_and_counted():
    trials = A.simulate(effects={"A2": 0.0}, n_tasks=10, seed=6)
    for t in trials[:7]:
        t["excluded"] = True
    r = A.analyse(trials, contrasts=(("A2", "A0"),), **FAST)
    assert r["n_excluded"] == 7 and r["contrasts"][0]["excluded"] == 7


def test_false_positive_rate_under_the_null_is_near_alpha():
    """Calibration of the whole law: 200 simulated null studies, uncorrected per-contrast rejection rate."""
    rejections = 0
    for s in range(200):
        trials = A.simulate(effects={"A2": 0.0}, n_tasks=40, seed=1000 + s)
        c = A.contrast(trials, "sim", "A2", "A0", seed=s, n_flips=400, n_boot=50)
        rejections += c.p <= 0.05
    assert rejections / 200 <= 0.09     # nominal 0.05; the bound allows binomial noise at n=200


def test_sizing_is_driven_by_the_falsify_branch():
    s = A.required_tasks(0.37)
    assert s["falsify"] > s["promote"] and s["required"] == s["falsify"]


def test_power_at_the_sized_design():
    """Size with required_tasks at the simulated SD, then check both branches by simulation."""
    n = A.required_tasks(0.37)["required"]
    promote = falsify = 0
    for s in range(40):
        c = A.contrast(A.simulate(effects={"A2": 0.15}, n_tasks=n, seed=2000 + s), "sim", "A2", "A0",
                       seed=s, n_flips=400, n_boot=200)
        promote += c.p <= 0.0125
        c0 = A.contrast(A.simulate(effects={"A2": 0.0}, n_tasks=n, seed=3000 + s), "sim", "A2", "A0",
                        seed=s, n_flips=50, n_boot=200)
        falsify += c0.ci[1] < A.NEGLIGIBLE
    assert promote / 40 >= 0.65 and falsify / 40 >= 0.65, (n, promote, falsify)


def test_registered_v01_size_cannot_falsify():
    """The finding that forced amendment v0.2: at ~47 tasks a true null almost never reads -1."""
    falsify = sum(A.contrast(A.simulate(effects={"A2": 0.0}, n_tasks=47, seed=4000 + s), "sim", "A2", "A0",
                             seed=s, n_flips=50, n_boot=200).ci[1] < 0.05 for s in range(40))
    assert falsify / 40 <= 0.1, falsify
