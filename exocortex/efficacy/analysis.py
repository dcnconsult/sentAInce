"""The A4 decision law (PREREG §8), stdlib only, deterministic under a seed.

A trial record is a dict with at least:
    model, arm ("A0" | "A1" | "A2" | "A3" | ...), family, task, replicate, success (bool)
and optionally: delivered (bool), excluded (bool), excluded_reason (str).

Unit = task. Per-task success rate = mean over its non-excluded replicates. A contrast X - Y is the mean
over tasks (present in both arms) of rate_X - rate_Y. Excluded trials are dropped from rates but counted
and reported; undelivered trials stay in (intention to treat).
"""
from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass, field, asdict

PRIMARY_CONTRASTS: tuple[tuple[str, str], ...] = (("A2", "A0"), ("A2", "A1"))
ALPHA = 0.05
MIN_EFFECT = 0.10        # +1 needs a point estimate of at least +10 pp
NEGLIGIBLE = MIN_EFFECT  # -1 when the CI upper bound rules out the smallest promotable effect (+10 pp).
#                          v0.1 used +5 pp; simulation (2026-11-19) showed that bound is unreachable under a
#                          true null at any affordable size, so -1 could never fire (PREREG amendment v0.2).
MIN_DELIVERY = 0.80      # +1 needs A2 delivery >= 0.8
N_FLIPS = 10_000
N_BOOT = 2_000


@dataclass
class Contrast:
    model: str
    treat: str
    ref: str
    n_tasks: int
    estimate: float | None
    ci: tuple[float, float] | None
    p: float | None
    p_holm: float | None = None
    delivery: float | None = None
    disposition: int | None = None
    reason: str = ""
    excluded: int = 0
    per_task: dict = field(default_factory=dict)


def task_rates(trials: list[dict], model: str, arm: str) -> dict[tuple[str, str], float]:
    acc: dict[tuple[str, str], list[int]] = defaultdict(list)
    for t in trials:
        if t["model"] == model and t["arm"] == arm and not t.get("excluded"):
            acc[(t["family"], t["task"])].append(1 if t["success"] else 0)
    return {k: sum(v) / len(v) for k, v in acc.items() if v}


def delivery_rate(trials: list[dict], model: str, arm: str) -> float | None:
    rows = [t for t in trials if t["model"] == model and t["arm"] == arm and not t.get("excluded")]
    return (sum(1 for t in rows if t.get("delivered")) / len(rows)) if rows else None


def sign_flip_p(diffs: list[float], n_flips: int = N_FLIPS, seed: int = 0) -> float:
    """Two-sided paired sign-flip permutation p, with the +1 correction (never exactly 0)."""
    if not diffs:
        return 1.0
    rng = random.Random(seed)
    obs = abs(sum(diffs))
    hits = 0
    for _ in range(n_flips):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs)
        hits += abs(s) >= obs - 1e-12
    return (hits + 1) / (n_flips + 1)


def bootstrap_ci(diffs: list[float], n_boot: int = N_BOOT, seed: int = 1) -> tuple[float, float]:
    """Percentile 95% CI of the mean, resampling tasks (the analysis unit)."""
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return means[int(0.025 * n_boot)], means[int(0.975 * n_boot) - 1]


def holm(ps: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, same order as the input."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    m = len(ps)
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * ps[i]))
        adj[i] = running
    return adj


def contrast(trials: list[dict], model: str, treat: str, ref: str, *, seed: int = 0,
             n_flips: int = N_FLIPS, n_boot: int = N_BOOT) -> Contrast:
    a, b = task_rates(trials, model, treat), task_rates(trials, model, ref)
    keys = sorted(set(a) & set(b))
    diffs = [a[k] - b[k] for k in keys]
    excluded = sum(1 for t in trials if t["model"] == model and t["arm"] in (treat, ref) and t.get("excluded"))
    if not diffs:
        return Contrast(model, treat, ref, 0, None, None, None, excluded=excluded,
                        reason="no task present in both arms")
    return Contrast(model, treat, ref, len(diffs), sum(diffs) / len(diffs),
                    bootstrap_ci(diffs, n_boot, seed + 1), sign_flip_p(diffs, n_flips, seed),
                    delivery=delivery_rate(trials, model, treat), excluded=excluded,
                    per_task={f"{k[0]}/{k[1]}": round(d, 4) for k, d in zip(keys, diffs)})


def dispose(c: Contrast) -> Contrast:
    """+1 / 0 / -1 per PREREG §8. Requires p_holm to be set."""
    if c.estimate is None or c.ci is None or c.p_holm is None:
        c.disposition, c.reason = 0, c.reason or "not estimable"
        return c
    needs_delivery = c.treat in ("A2", "A3")
    delivered_ok = (not needs_delivery) or (c.delivery is not None and c.delivery >= MIN_DELIVERY)
    if c.p_holm <= ALPHA and c.estimate >= MIN_EFFECT and delivered_ok:
        c.disposition, c.reason = 1, "Holm p <= 0.05, estimate >= +10 pp, delivery >= 0.8"
    elif c.ci[1] < NEGLIGIBLE:
        c.disposition, c.reason = -1, "CI upper bound < +10 pp (rules out a promotable effect)"
    else:
        c.disposition = 0
        why = []
        if c.p_holm > ALPHA:
            why.append(f"Holm p {c.p_holm:.3f} > 0.05")
        if c.estimate < MIN_EFFECT:
            why.append(f"estimate {c.estimate:+.3f} < +0.10")
        if not delivered_ok:
            why.append(f"delivery {c.delivery} < 0.8")
        c.reason = "; ".join(why) or "undecided"
    return c


def analyse(trials: list[dict], *, contrasts=PRIMARY_CONTRASTS, seed: int = 0,
            n_flips: int = N_FLIPS, n_boot: int = N_BOOT) -> dict:
    """The whole primary analysis: every contrast x model, one Holm family, dispositions."""
    models = sorted({t["model"] for t in trials})
    out = [contrast(trials, m, x, y, seed=seed, n_flips=n_flips, n_boot=n_boot)
           for m in models for (x, y) in contrasts
           if any(t["arm"] == x and t["model"] == m for t in trials)
           and any(t["arm"] == y and t["model"] == m for t in trials)]
    estimable = [c for c in out if c.p is not None]
    for c, pa in zip(estimable, holm([float(c.p) for c in estimable if c.p is not None])):
        c.p_holm = pa
    for c in out:
        dispose(c)
    return {"n_trials": len(trials),
            "n_excluded": sum(1 for t in trials if t.get("excluded")),
            "holm_family_size": len(estimable),
            "contrasts": [asdict(c) for c in out]}


# ---------------------------------------------------------------------------- sizing
def required_tasks(sd: float, *, effect: float = 0.15, alpha: float = ALPHA / 4, power: float = 0.8,
                   margin: float = NEGLIGIBLE) -> dict:
    """Tasks needed so that BOTH branches of the law have the stated power (normal approximation).

    promote:   a true ``effect`` rejects at ``alpha`` (default: Holm's strictest step over 4 contrasts)
    falsify:   a true zero effect puts the 95% CI upper bound below ``margin`` (the -1 branch)
    ``sd`` is the SD of per-task differences, which depends on the replicate count; measure it."""
    from math import ceil
    from statistics import NormalDist
    z = NormalDist().inv_cdf
    zp = z(power)
    promote = ceil((sd * (z(1 - alpha / 2) + zp) / effect) ** 2)
    falsify = ceil((sd * (z(0.975) + zp) / margin) ** 2)
    return {"promote": promote, "falsify": falsify, "required": max(promote, falsify)}


# ---------------------------------------------------------------------------- simulation
def simulate(*, effects: dict[str, float], base: float = 0.5, n_tasks: int = 40, replicates: int = 3,
             model: str = "sim", task_sd: float = 0.15, delivery: float = 1.0, seed: int = 0) -> list[dict]:
    """Synthetic trials with a KNOWN arm effect over A0, for testing the law before real data.

    ``effects`` maps arm -> additive shift in success probability (A0 is 0 by definition).
    Each task draws its own baseline from N(base, task_sd), clipped to [0.05, 0.95]."""
    rng = random.Random(seed)
    arms = ["A0"] + [a for a in effects if a != "A0"]
    out = []
    for i in range(n_tasks):
        p0 = min(0.95, max(0.05, rng.gauss(base, task_sd)))
        fam, task = f"fam{i // 5}", f"t{i}"
        for arm in arms:
            p = min(0.99, max(0.01, p0 + effects.get(arm, 0.0)))
            for r in range(replicates):
                out.append({"model": model, "arm": arm, "family": fam, "task": task, "replicate": r,
                            "success": rng.random() < p, "delivered": rng.random() < delivery})
    return out
