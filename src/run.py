import json
from pathlib import Path

import numpy as np
from sklearn.calibration import CalibratedClassifierCV

from config import CBC11, LABELS, PREDICTIONS_DIR, PROJECT_ROOT, SEED, TABLES_DIR
from conformal import conformal_rule
from models import make_pipeline
from router import class_shares

ALPHAS = {"95": 0.05, "99": 0.01}
ALPHA_CML = 0.05


def _fixed_pipeline(name, best_params):
    pipe = make_pipeline(name, add_engineered=True)
    params = {}
    for key, value in best_params.items():
        key = key.removeprefix("estimator__")
        if key.endswith("hidden_layer_sizes") and isinstance(value, list):
            value = tuple(value)
        params[key] = value
    return pipe.set_params(**params)


def _thresholds(P_cal, y_cal):
    thresholds = {}
    for key, alpha in ALPHAS.items():
        t, t_cml = conformal_rule(P_cal, y_cal, alpha, ALPHA_CML)
        thresholds[key] = {
            "alpha": alpha,
            "alpha_cml": ALPHA_CML,
            "t": t,
            "t_cml": t_cml,
        }
    return thresholds


def run_experiment(exp, name, X_train, y_train, X_cal, y_cal, feature_cols=CBC11,
                   best_params=None, model=None, add_engineered=True):
    """Adapted from Mirna's mlp_work/src/run.py; consumes train and calibration only."""
    if list(feature_cols) != CBC11:
        raise ValueError("Official experiments require exactly the CBC11 columns in configured order.")
    Xtr, Xca = X_train.loc[:, CBC11], X_cal.loc[:, CBC11]
    ytr, yca = np.asarray(y_train), np.asarray(y_cal)

    if model is None:
        if best_params is None:
            raise ValueError("Pass the frozen training-only best_params for E2/E3.")
        pipe = _fixed_pipeline(name, best_params)
        model = CalibratedClassifierCV(estimator=pipe, method="sigmoid", cv=3, ensemble=True)
        model.fit(Xtr, ytr)
    if list(model.classes_) != LABELS:
        raise ValueError(f"Unexpected probability class order: {list(model.classes_)}")

    P_cal = model.predict_proba(Xca)
    thresholds = _thresholds(P_cal, yca)
    pi_train = class_shares(ytr)
    model.router_thresholds_ = thresholds
    model.router_training_shares_ = pi_train.tolist()
    model.router_metadata_ = {
        "exp": exp,
        "model_name": name,
        "input_columns": CBC11,
        "add_engineered": bool(add_engineered),
        "calibration_method": "sigmoid",
        "calibration_cv": 3,
        "threshold_source": "data/final/cal.csv",
        "alphas": ALPHAS,
        "alpha_cml": ALPHA_CML,
        "pi_train": pi_train.tolist(),
        "seed": SEED,
    }

    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    np.save(PREDICTIONS_DIR / f"{exp}_{name}_P_cal.npy", P_cal)

    params_for_json = best_params or {}
    info = {
        "exp": exp,
        "model": name,
        "seed": SEED,
        "input_columns": CBC11,
        "add_engineered": bool(add_engineered),
        "best_params": params_for_json,
        "calibration_method": "sigmoid",
        "threshold_source": "data/final/cal.csv",
        "thr": thresholds,
        "pi_train": pi_train.tolist(),
        "n_train": int(len(ytr)),
        "cal_log_loss": None,
        "model_path": str(PROJECT_ROOT / "models" / f"{name}_calibrated.joblib") if exp == "E1" else None,
        "in_memory_only": exp != "E1",
    }
    from sklearn.metrics import log_loss
    info["cal_log_loss"] = float(log_loss(yca, P_cal, labels=LABELS))
    (PREDICTIONS_DIR / f"{exp}_{name}_info.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    return model, info
