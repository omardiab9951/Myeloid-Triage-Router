# System guide

## What it does

This research prototype uses a blood count (CBC) to estimate whether a record belongs to `CML`, `MN` (other myeloid neoplasm), or `NEG` (negative). It then suggests a testing pathway. It is not a diagnosis or a substitute for clinical judgment, and it must not be used for patients being followed up for CML.

## Project map

- `app/` - `backend/main.py` serves predictions; `streamlit_app.py` is the browser form.
- `data/final/` - `train.csv` for model fitting, `cal.csv` for thresholds, and `test.csv` for final evaluation.
- `data/processed/` - cleaned real and synthetic data plus the saved data split.
- `data/raw/` - source workbook `Elsafty_Reports_of_Myeloid_Neoplasms_2024.xlsx`.
- `models/` - the three saved calibrated models: `lr_calibrated.joblib`, `lgbm_calibrated.joblib`, and `mlp_calibrated.joblib`.
- `notebooks/` - 06a-06c train the models; 07 runs experiments; 08 compares models and reports results.
- `results/predictions/` - saved prediction arrays and run metadata.
- `results/tables/` - saved model metrics, thresholds, baselines, and analysis tables.
- `scripts/` - `train_calibrated.py` runs the model training workflow.
- `src/` - shared data, feature, model, calibration, evaluation, and routing code.
- `team/` - preserved contributor notebooks under `jana/` and `mirna/`.

## Flow

```mermaid
flowchart TD
    A[train.csv: 11 CBC inputs] --> B[06a-06c notebooks or train_calibrated.py]
    B --> C[Fit and tune calibrated LR, LightGBM, and MLP]
    C --> D[Three saved model files]
    E[cal.csv] --> F[95% and 99% thresholds per model]
    D --> F
    F --> G[FastAPI loads models and their thresholds]
    H[Browser form] --> I[Streamlit frontend]
    I --> G
    G --> J[Class probabilities and recommended pathway]
    K[test.csv] --> L[Notebook 08 frozen final evaluation]
    D --> L
    F --> L
```

## Data and models

The classifier uses these 11 input columns: `Hgb`, `Hct`, `MCV`, `MCH`, `RDW%`, `PLT`, `WBC`, `NEUTRO%`, `LYMPH%`, `MONO%`, and `EOSINO%`. The fitted pipeline derives additional CBC features internally. `EOSINO%` can be left blank; the pipeline imputes it. The other values must be non-negative, and percentage inputs must be between 0 and 100.

The three saved models are Logistic Regression (`lr`), LightGBM (`lgbm`), and a multilayer perceptron (`mlp`). They use the same 11 raw inputs and sigmoid calibration. LightGBM is the selected model and is the API default. Each model keeps its own thresholds. Model tuning and selection used `train.csv`; thresholds came from `cal.csv`.

## How pathway routing works

The API first gets the model's probabilities. It then adjusts them using the assumed class prevalence and compares them with that model's saved 95% thresholds. A record can be deferred only when both the general non-negative score and the separate CML safeguard pass, and the assumed cost of missing a positive case is lower than the alternatives. Otherwise, it chooses PCR first when the adjusted CML probability is above the PCR cost share; it chooses full NGS in other cases.

Pathway codes are `A` = full NGS, `B` = PCR first, and `C` = defer. The routing calculations use assumptions: NGS USD 400, PCR USD 50, USD/EGP 50, positive prevalence 10%, and a missed-case cost 10 times the NGS cost. These are scenario inputs, not measured local prices or prevalence.

## API

- `GET /health` reports whether all three models loaded.
- `POST /predict` accepts the CBC values and an optional `model` (`lr`, `lgbm`, or `mlp`; default `lgbm`). It returns the predicted class, probabilities, pathway, expected cost, and assumptions.

Example request:

```json
{
  "Hgb": 12.4, "Hct": 37.2, "MCV": 86, "MCH": 28.7, "RDW%": 13,
  "PLT": 250, "WBC": 7.5, "NEUTRO%": 60, "LYMPH%": 30, "MONO%": 7,
  "EOSINO%": 2, "model": "lgbm"
}
```

Real response from the running local API for that request:

```json
{
  "model": "lgbm",
  "prediction": "MN",
  "probabilities": {"CML": 0.0018274834, "MN": 0.5640082308, "NEG": 0.4341642859},
  "pathway": {"code": "A", "name": "full NGS", "threshold_target": "95%", "expected_cost_egp": 20000.0},
  "assumptions": {
    "label": "assumptions, not measured local prices or prevalence",
    "ngs_usd": 400.0, "pcr_usd": 50.0, "egp_per_usd": 50.0,
    "positive_prevalence": 0.1, "miss_loss_multiple_of_ngs": 10.0
  }
}
```

## Install and run

The saved models and reported results use Python 3.14.4. From the project root in PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000
```

In a second PowerShell window, from the project root with the same environment activated:

```powershell
python -m streamlit run app\streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

Open `http://127.0.0.1:8501`. Stop each app with `Ctrl+C` in its window.

## Results and limits

Saved E1 results on 2,159 rows in `test.csv`:

| Model | Log-loss | AUROC | Macro OVR AUROC | Deferred at 95% | Sensitivity at 95% |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.3356 | 0.9464 | 0.9608 | 45.3% | 93.6% |
| LightGBM | 0.0840 | 0.9964 | 0.9972 | 57.0% | 94.7% |
| MLP | 0.1477 | 0.9917 | 0.9930 | 56.2% | 94.1% |

The 95% sensitivity target was not reached overall by any model. Team members had already viewed test results before this final evaluation, so the test was not blind. The results do not establish clinical safety or performance on other populations. The router is not for CML follow-up patients. Cost and prevalence calculations are assumptions; they are not observed savings or local estimates.
