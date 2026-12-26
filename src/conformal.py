import numpy as np


def conformal_threshold(pos_scores, alpha):
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be between 0 and 1, got {alpha}.")
    scores = np.sort(np.asarray(pos_scores, dtype=float))
    n = len(scores)
    k = int(np.floor(alpha * (n + 1)))
    if k < 1:
        return None
    return float(scores[k - 1])


def conformal_rule(P_cal, y_cal, alpha, alpha_cml=0.05):
    P_cal = np.asarray(P_cal, dtype=float)
    y_cal = np.asarray(y_cal)
    if P_cal.ndim != 2 or P_cal.shape[1] != 3:
        raise ValueError(f"P_cal must have shape (n, 3), got {P_cal.shape}.")

    s_cal = 1.0 - P_cal[:, 2]
    t = conformal_threshold(s_cal[y_cal != "NEG"], alpha)
    if alpha_cml is None:
        t_cml = None
    else:
        t_cml = conformal_threshold(P_cal[y_cal == "CML", 0], alpha_cml)
        if t_cml is None:
            t_cml = 0.0
    return t, t_cml


def can_defer(P, t, t_cml=None):
    P = np.asarray(P, dtype=float)
    if P.ndim != 2 or P.shape[1] != 3:
        raise ValueError(f"P must have shape (n, 3), got {P.shape}.")
    if t is None:
        return np.zeros(len(P), dtype=bool)

    s = 1.0 - P[:, 2]
    ok = s < t
    if t_cml is not None:
        ok &= P[:, 0] < t_cml
    return ok
