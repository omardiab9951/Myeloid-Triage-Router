from pathlib import Path
import json
import sys
import time
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import log_loss
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import CBC11, FINAL_DIR, LABELS, SEED  # noqa: E402
from models import make_pipeline  # noqa: E402

OUTER_SPLITS = INNER_SPLITS = 5
CALIBRATION_SPLITS = 3
N_ITER = 6
LR_C_VALUES = [0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0]

PARAM_DISTRIBUTIONS = {
    "lr": {
        "model__C": LR_C_VALUES,
        "model__class_weight": [None, "balanced"],
    },
    "lgbm": {
        "model__n_estimators": [100, 200, 350],
        "model__learning_rate": [0.03, 0.06, 0.1],
        "model__num_leaves": [15, 31, 63],
        "model__max_depth": [-1, 6, 10],
        "model__min_child_samples": [10, 20, 40],
        "model__reg_lambda": [0.0, 0.5, 2.0, 5.0],
        "model__colsample_bytree": [0.8, 1.0],
        "model__n_jobs": [1],
    },
    "mlp": {
        "model__hidden_layer_sizes": [(64,), (100,), (64, 32), (100, 50), (128, 64)],
        "model__alpha": [1e-5, 1e-4, 1e-3, 1e-2],
        "model__learning_rate_init": [0.0005, 0.001, 0.003],
        "model__activation": ["relu", "tanh"],
    },
}


def make_search(name, calibrated=False, n_iter=None):
    if name not in PARAM_DISTRIBUTIONS:
        raise ValueError(f"Unknown model {name!r}; choose from {tuple(PARAM_DISTRIBUTIONS)}")
    estimator = make_pipeline(name, add_engineered=True)
    params = PARAM_DISTRIBUTIONS[name]
    if calibrated:
        estimator = CalibratedClassifierCV(estimator=estimator, method="sigmoid", cv=3, ensemble=True)
        params = {f"estimator__{key}": values for key, values in params.items()}
    return RandomizedSearchCV(
        estimator=estimator,
        param_distributions=params,
        n_iter=N_ITER if n_iter is None else n_iter,
        scoring="neg_log_loss",
        cv=StratifiedKFold(INNER_SPLITS, shuffle=True, random_state=SEED),
        random_state=SEED,
        n_jobs=1,
        refit=True,
        error_score="raise",
        return_train_score=False,
    )


def calibrated_pipeline(estimator):
    return CalibratedClassifierCV(
        estimator=estimator,
        method="sigmoid",
        cv=StratifiedKFold(CALIBRATION_SPLITS, shuffle=True, random_state=SEED),
        ensemble=False,
    )


def nested_cv(name, X, y, progress=print, calibrated_search=False, n_iter=None):
    """Tune on each outer-training fold and score calibrated predictions on untouched rows."""
    X = X.loc[:, CBC11].reset_index(drop=True)
    y = pd.Series(y).reset_index(drop=True)
    if list(X.columns) != CBC11 or set(y.unique()) != set(LABELS):
        raise ValueError("Expected exactly CBC11 inputs and all three configured labels.")

    outer = StratifiedKFold(OUTER_SPLITS, shuffle=True, random_state=SEED)
    probabilities = np.zeros((len(y), len(LABELS)), dtype=float)
    fold_losses, fold_params = [], []
    convergence_warnings = 0
    started = time.perf_counter()
    for fold, (train_idx, valid_idx) in enumerate(outer.split(X, y), start=1):
        search = make_search(name, calibrated=calibrated_search, n_iter=n_iter)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ConvergenceWarning)
            search.fit(X.iloc[train_idx], y.iloc[train_idx])
            if calibrated_search:
                model = search.best_estimator_
            else:
                model = calibrated_pipeline(search.best_estimator_)
                model.fit(X.iloc[train_idx], y.iloc[train_idx])
        convergence_warnings += sum(issubclass(w.category, ConvergenceWarning) for w in caught)
        fold_probabilities = model.predict_proba(X.iloc[valid_idx])
        probabilities[valid_idx] = fold_probabilities
        loss = log_loss(y.iloc[valid_idx], fold_probabilities, labels=LABELS)
        fold_losses.append(float(loss))
        fold_params.append(search.best_params_)
        progress(f"Outer fold {fold}/{OUTER_SPLITS}: log-loss={loss:.6f}; best parameters={search.best_params_}")

    return {
        "probabilities": probabilities,
        "fold_log_losses": fold_losses,
        "fold_best_params": fold_params,
        "log_loss": float(log_loss(y, probabilities, labels=LABELS)),
        "log_loss_std": float(np.std(fold_losses, ddof=1)),
        "convergence_warnings": convergence_warnings,
        "elapsed_seconds": time.perf_counter() - started,
    }


def lr_calibration_diagnostic(X, y, progress=print):
    """Compare C, class_weight, and calibration choices on identical outer folds."""
    X = X.loc[:, CBC11].reset_index(drop=True)
    y = pd.Series(y).reset_index(drop=True)
    outer = StratifiedKFold(OUTER_SPLITS, shuffle=True, random_state=SEED)
    rows = []
    started = time.perf_counter()
    for C in LR_C_VALUES:
        for class_weight in (None, "balanced"):
            methods = ["none", "sigmoid", "isotonic"]
            if C in (1.0, 30.0):
                methods.append("sigmoid_single_current")
            for method in methods:
                probabilities = np.zeros((len(y), len(LABELS)), dtype=float)
                fold_losses = []
                convergence_warnings = 0
                for train_idx, valid_idx in outer.split(X, y):
                    base = make_pipeline("lr", add_engineered=True).set_params(
                        model__C=C, model__class_weight=class_weight
                    )
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always", ConvergenceWarning)
                        if method == "none":
                            model = base.fit(X.iloc[train_idx], y.iloc[train_idx])
                        elif method == "sigmoid_single_current":
                            model = CalibratedClassifierCV(
                                estimator=base,
                                method="sigmoid",
                                cv=StratifiedKFold(CALIBRATION_SPLITS, shuffle=True, random_state=SEED),
                                ensemble=False,
                            ).fit(X.iloc[train_idx], y.iloc[train_idx])
                        else:
                            model = CalibratedClassifierCV(
                                estimator=base, method=method, cv=CALIBRATION_SPLITS, ensemble=True
                            ).fit(X.iloc[train_idx], y.iloc[train_idx])
                    convergence_warnings += sum(issubclass(w.category, ConvergenceWarning) for w in caught)
                    fold_probabilities = model.predict_proba(X.iloc[valid_idx])
                    probabilities[valid_idx] = fold_probabilities
                    fold_losses.append(log_loss(y.iloc[valid_idx], fold_probabilities, labels=LABELS))
                rows.append({
                    "C": C,
                    "class_weight": "None" if class_weight is None else class_weight,
                    "calibration": method,
                    "oof_log_loss": log_loss(y, probabilities, labels=LABELS),
                    "fold_log_loss_sd": np.std(fold_losses, ddof=1),
                    "convergence_warnings": convergence_warnings,
                })
        progress(f"Calibration diagnostic finished C={C}")
    results = pd.DataFrame(rows)
    results.attrs["elapsed_seconds"] = time.perf_counter() - started
    return results


def fit_final(name, X, y, output_path=None, progress=print, calibrated_search=False, n_iter=None):
    """Tune and calibrate on train.csv, then save the selected whole pipeline."""
    X = X.loc[:, CBC11]
    search = make_search(name, calibrated=calibrated_search, n_iter=n_iter)
    started = time.perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        search.fit(X, y)
        model = search.best_estimator_ if calibrated_search else calibrated_pipeline(search.best_estimator_).fit(X, y)
    warning_count = sum(issubclass(w.category, ConvergenceWarning) for w in caught)
    progress(f"Final training ConvergenceWarnings: {warning_count}")
    progress(f"Final training best parameters: {search.best_params_}")
    elapsed = time.perf_counter() - started
    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, output_path)
    return model, search.best_params_, float(-search.best_score_), elapsed


def load_training_data():
    data = pd.read_csv(FINAL_DIR / "train.csv")
    X = data.loc[:, CBC11]
    y = data["label"]
    if X.isna().all(axis=1).any():
        raise ValueError("A training row has no CBC measurements.")
    return X, y



def main():
    X, y = load_training_data()
    rows = []
    for name in PARAM_DISTRIBUTIONS:
        print(f"\n=== {name}: nested randomized search ===", flush=True)
        n_iter = 16 if name == "lr" else N_ITER
        result = nested_cv(name, X, y, calibrated_search=True, n_iter=n_iter)
        model_path = PROJECT_ROOT / "models" / f"{name}_calibrated.joblib"
        model, best_params, inner_loss, final_seconds = fit_final(name, X, y, model_path, calibrated_search=True, n_iter=n_iter)
        assert list(model.classes_) == LABELS
        row = {
            "model": name,
            "outer_cv_log_loss": result["log_loss"],
            "outer_cv_log_loss_std": result["log_loss_std"],
            "final_inner_cv_log_loss": inner_loss,
            "outer_cv_seconds": result["elapsed_seconds"],
            "final_fit_seconds": final_seconds,
            "best_parameters": json.dumps(best_params, sort_keys=True),
        }
        row.update({f"fold_{i}": score for i, score in enumerate(result["fold_log_losses"], 1)})
        rows.append(row)
        pd.DataFrame([row]).to_csv(PROJECT_ROOT / "results" / "tables" / f"{name}_nested_cv.csv", index=False)
        print(f"{name}: nested calibrated log-loss={result['log_loss']:.6f} ? {result['log_loss_std']:.6f}; saved {model_path}")

    results = pd.DataFrame(rows).sort_values("outer_cv_log_loss").reset_index(drop=True)
    results["selected"] = results["model"].eq(results.loc[0, "model"])
    table_path = PROJECT_ROOT / "results" / "tables" / "cbc11_calibrated_cv.csv"
    results.to_csv(table_path, index=False)
    print(f"Selected {results.loc[0, 'model']} by nested outer-CV log-loss; wrote {table_path}")


if __name__ == "__main__":
    main()
