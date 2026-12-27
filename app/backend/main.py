from contextlib import asynccontextmanager
from pathlib import Path
import sys
from typing import Annotated, Literal

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from fastapi.staticfiles import StaticFiles

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import CBC11  # noqa: E402
from router import prior_shift, route  # noqa: E402

ROUTER_ASSUMPTIONS = {
    "label": "assumptions, not measured local prices or prevalence",
    "ngs_usd": 400.0,
    "pcr_usd": 50.0,
    "egp_per_usd": 50.0,
    "positive_prevalence": 0.10,
    "miss_loss_multiple_of_ngs": 10.0,
}

MODEL_NAMES = ("lr", "lgbm", "mlp")
FRONTEND_DIR = PROJECT_ROOT / "app" / "frontend"
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Percentage = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]


class CBCInput(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    Hgb: Positive
    Hct: Positive
    MCV: Positive
    MCH: Positive
    RDW_percent: Percentage = Field(alias="RDW%")
    PLT: Positive
    WBC: Positive
    NEUTRO_percent: Percentage = Field(alias="NEUTRO%")
    LYMPH_percent: Percentage = Field(alias="LYMPH%")
    MONO_percent: Percentage = Field(alias="MONO%")
    EOSINO_percent: Percentage | None = Field(default=None, alias="EOSINO%")
    model: Literal["lr", "lgbm", "mlp"] = "lgbm"

    @model_validator(mode="after")
    def check_differential_total(self):
        values = (self.NEUTRO_percent, self.LYMPH_percent, self.MONO_percent, self.EOSINO_percent)
        if self.EOSINO_percent is not None and sum(values) > 100.5:
            raise ValueError("NEUTRO%, LYMPH%, MONO%, and EOSINO% must sum to 100.5 or less.")
        return self


@asynccontextmanager
async def lifespan(app: FastAPI):
    paths = {name: PROJECT_ROOT / "models" / f"{name}_calibrated.joblib" for name in MODEL_NAMES}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"Trained model files are missing: {', '.join(missing)}")
    app.state.models = {name: joblib.load(path) for name, path in paths.items()}
    yield
    del app.state.models


app = FastAPI(title="CBC11 classifier API", lifespan=lifespan)


@app.get("/health")
def health(request: Request):
    models = getattr(request.app.state, "models", {})
    return {"status": "ok", "model_loaded": len(models) == len(MODEL_NAMES), "models_loaded": sorted(models)}


@app.post("/predict")
def predict(payload: CBCInput, request: Request):
    values = payload.model_dump(by_alias=True, exclude={"model"})
    row = pd.DataFrame([values], columns=CBC11).astype("float64")
    model_name = payload.model
    model = request.app.state.models[model_name]
    probabilities = model.predict_proba(row)[0]
    classes = model.classes_
    P = probabilities.reshape(1, -1)
    pi_train = model.router_training_shares_
    pi_pos = np.asarray(pi_train[:2], dtype=float)
    pi_pos /= pi_pos.sum()
    prevalence = ROUTER_ASSUMPTIONS["positive_prevalence"]
    pi_new = [prevalence * pi_pos[0], prevalence * pi_pos[1], 1.0 - prevalence]
    costs = {key: ROUTER_ASSUMPTIONS[key] * ROUTER_ASSUMPTIONS["egp_per_usd"]
             for key in ("ngs_usd", "pcr_usd")}
    costs["miss"] = ROUTER_ASSUMPTIONS["miss_loss_multiple_of_ngs"] * costs["ngs_usd"]
    threshold = model.router_thresholds_["95"]
    pathway_code = str(route(
        P, threshold["t"], threshold["t_cml"], costs["ngs_usd"], costs["pcr_usd"],
        costs["miss"], pi_train, pi_new,
    )[0])
    shifted = prior_shift(P, pi_train, pi_new)[0]
    expected_cost = {
        "A": costs["ngs_usd"],
        "B": costs["pcr_usd"] + (1.0 - shifted[0]) * costs["ngs_usd"],
        "C": (1.0 - shifted[2]) * costs["miss"],
    }[pathway_code]
    return {
        "model": model_name,
        "prediction": str(classes[probabilities.argmax()]),
        "probabilities": {
            str(label): float(probability)
            for label, probability in zip(classes, probabilities)
        },
        "pathway": {
            "code": pathway_code,
            "name": {"A": "full NGS", "B": "PCR first", "C": "defer"}[pathway_code],
            "threshold_target": "95%",
            "expected_cost_egp": float(expected_cost),
        },
        "assumptions": ROUTER_ASSUMPTIONS,
    }


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
