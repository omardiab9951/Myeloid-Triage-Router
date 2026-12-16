from lightgbm import LGBMClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from config import SEED


def make_pipeline(name):
    """Build an untrained preprocessing and classifier pipeline."""
    models = {
        "lr": (LogisticRegression(max_iter=3000, random_state=SEED), True),
        "lgbm": (LGBMClassifier(objective="multiclass", random_state=SEED, verbose=-1), False),
        "mlp": (MLPClassifier(early_stopping=True, max_iter=800, n_iter_no_change=15, random_state=SEED), True),
    }
    if name not in models:
        raise ValueError(f"Unknown model {name!r}; choose one of {tuple(models)}.")

    model, scale = models[name]
    steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale:
        steps.append(("scaler", StandardScaler()))
    steps.append(("model", model))
    return Pipeline(steps)
