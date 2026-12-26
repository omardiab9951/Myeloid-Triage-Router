import numpy as np

from config import LABELS
from conformal import can_defer


def class_shares(y):
    y = np.asarray(y)
    return np.array([(y == label).mean() for label in LABELS], dtype=float)


def assumed_shares(p_pos, cml_fraction_of_pos=146 / 2886):
    
    if not (0.0 <= p_pos <= 1.0):
        raise ValueError(f"p_pos must be between 0 and 1, got {p_pos}.")
    return np.array(
        [
            p_pos * cml_fraction_of_pos,
            p_pos * (1.0 - cml_fraction_of_pos),
            1.0 - p_pos,
        ],
        dtype=float,
    )


def prior_shift(P, pi_train, pi_new):
   
    P = np.asarray(P, dtype=float)
    pi_train = np.asarray(pi_train, dtype=float)
    pi_new = np.asarray(pi_new, dtype=float)
    if P.ndim != 2 or P.shape[1] != 3:
        raise ValueError(f"P must have shape (n, 3), got {P.shape}.")
    if np.any(pi_train <= 0):
        raise ValueError("pi_train must contain strictly positive class shares.")
    if np.any(pi_new < 0) or pi_new.sum() <= 0:
        raise ValueError("pi_new must be non-negative with a positive sum.")

    Q = P * (pi_new / pi_train)
    row_sums = Q.sum(axis=1, keepdims=True)
    fallback = pi_new / pi_new.sum()
    safe_sums = np.where(row_sums > 0, row_sums, 1.0)
    return np.where(row_sums > 0, Q / safe_sums, fallback)


def route(P, t, t_cml, C_ngs, C_pcr, C_miss, pi_train, pi_new):
  
    P = np.asarray(P, dtype=float)
    Q = prior_shift(P, pi_train, pi_new)
    s_adj = 1.0 - Q[:, 2]

    cost_pcr_first = C_pcr + (1.0 - Q[:, 0]) * C_ngs
    c_best = np.minimum(C_ngs, cost_pcr_first)

    safety_ok = can_defer(P, t, t_cml)
    cost_ok = (s_adj * C_miss) < c_best
    defer = safety_ok & cost_ok

    pcr_first = Q[:, 0] > (C_pcr / C_ngs)
    return np.where(defer, "C", np.where(pcr_first, "B", "A"))


def budget(y_test, path, pi_new, C_ngs, C_pcr, n=1000):
    y_test = np.asarray(y_test)
    path = np.asarray(path)
    pi_new = np.asarray(pi_new, dtype=float)

    mix = {"A": 0.0, "B": 0.0, "C": 0.0}
    cost = 0.0
    missed = 0.0

    for label, pi in zip(LABELS, pi_new):
        mask = y_test == label
        if not np.any(mask):
            continue
        rates = {k: float((path[mask] == k).mean()) for k in ("A", "B", "C")}
        for k in ("A", "B", "C"):
            mix[k] += pi * rates[k]
        pcr_branch_cost = C_pcr + (0.0 if label == "CML" else C_ngs)
        cost += pi * (rates["A"] * C_ngs + rates["B"] * pcr_branch_cost)
        if label != "NEG":
            missed += pi * rates["C"]

    saving = n * (C_ngs - cost)
    missed_per_n = n * missed
    return {
        "share_A": mix["A"],
        "share_B": mix["B"],
        "share_C": mix["C"],
        "test_cost_per_1000": n * cost,
        "saving_per_1000": saving,
        "missed_per_1000": missed_per_n,
        "break_even_C_miss": saving / missed_per_n if missed_per_n > 0 else float("inf"),
    }
