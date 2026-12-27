import numpy as np
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score, roc_curve

from config import LABELS, SEED
from conformal import can_defer


def spec_at_sens(y_bin, s, target):
    fpr, tpr, _ = roc_curve(np.asarray(y_bin, int), np.asarray(s, float))
    return float(1.0 - fpr[int(np.argmax(tpr >= target))])


def eval_deferral(P, y, t, t_cml=None):
    defer = can_defer(P, t, t_cml)
    y = np.asarray(y)
    pos = y != "NEG"
    return {
        "deferred_share": float(defer.mean()),
        "sens_overall": float(1.0 - defer[pos].mean()),
        "spec": float(defer[~pos].mean()),
        "sens_CML": float(1.0 - defer[y == "CML"].mean()),
        "sens_MN": float(1.0 - defer[y == "MN"].mean()),
    }


def eval_summary(P, y, thr):
    P, y = np.asarray(P, float), np.asarray(y)
    s, y_bin = 1.0 - P[:, 2], (y != "NEG").astype(int)
    row = {
        "AUROC": float(roc_auc_score(y_bin, s)),
        "spec@95sens": spec_at_sens(y_bin, s, 0.95),
        "spec@99sens": spec_at_sens(y_bin, s, 0.99),
        "logloss": float(log_loss(y, P, labels=LABELS)),
        "brier_pos": float(brier_score_loss(y_bin, s)),
    }
    for key in ("95", "99"):
        if key in thr:
            d = eval_deferral(P, y, thr[key]["t"], thr[key]["t_cml"])
            row.update({f"{key}_{k}": v for k, v in d.items()})
    return row


def stratified_bootstrap(y, fn, B=1000, seed=SEED):
    y = np.asarray(y)
    rng = np.random.default_rng(seed)
    groups = [np.where(y == c)[0] for c in np.unique(y)]
    vals = [fn(np.concatenate([rng.choice(g, len(g), True) for g in groups])) for _ in range(B)]
    lo, hi = np.nanpercentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def paired_diff(y, fn_a, fn_b, B=1000, seed=SEED):
    return stratified_bootstrap(y, lambda i: fn_a(i) - fn_b(i), B=B, seed=seed)


def at_prevalence(sens, spec, p):
    deferred = spec * (1.0 - p) + (1.0 - sens) * p
    return {
        "deferred_share": float(deferred),
        "missed_per_1000": float(1000.0 * p * (1.0 - sens)),
        "NPV": float(spec * (1.0 - p) / deferred) if deferred > 0 else float("nan"),
    }
