# Myeloid Triage Router

This project compares calibrated classifiers for `CML`, `MN`, and `NEG` using only the 11 raw CBC11 inputs from `data/final/train.csv`. `src/models.py` adds 11 row-wise CBC-derived features inside each pipeline. Training and model selection use `train.csv` only; conformal thresholds use `cal.csv`; notebook 08 evaluates the frozen models on `test.csv`.

## Dataset

The project uses the [Elsafty Reports of Myeloid Neoplasms 2024 dataset](https://figshare.com/articles/dataset/Elsafty_Reports_of_Myeloid_Neoplasms_2024/27307665) (Figshare DOI: `10.6084/m9.figshare.27307665.v1`). The official Figshare record does not specify a license; its license metadata field is empty. Do not assume reuse permissions from the repository defaults.

## Train and run

The saved models and reported results were produced with Python 3.14.4. From the repository root in PowerShell, install the pinned packages:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the backend in the first PowerShell window:

```powershell
python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in a second PowerShell window:

```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run app\frontend\streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501). The frontend calls the FastAPI backend and does not load model files. It supports LightGBM, Logistic Regression, and MLP, displays probabilities and the routed pathway, and offers three example CBC rows from `train.csv`. The form allows EOSINO% to be omitted. This is a research prototype, not a diagnosis, and is not for CML follow-up patients. The pinned model-stack versions are listed in `requirements.txt`.

The training script runs the same workflow as the three model notebooks. Each model uses `RandomizedSearchCV` with five-fold stratified CV, negative log-loss, and seed 42, inside five-fold outer CV. The outer loop repeats tuning and calibration using each outer-training fold only. Logistic regression searches all 16 C/class-weight combinations with sigmoid calibration inside the search, so selection optimizes the calibrated log-loss. LightGBM and MLP use the same calibrated-estimator search with six randomized candidates each. Final deployable models use `train.csv` only.

The notebooks show out-of-fold precision and recall by class, confusion matrices, one-vs-rest ROC and calibration curves, best parameters, training time, hardware, and library versions. They save only `models/lr_calibrated.joblib`, `models/lgbm_calibrated.joblib`, and `models/mlp_calibrated.joblib`. All three final estimators are sigmoid-calibrated inside randomized search. The API loads these three files and defaults to LightGBM; no extra winner copy is created. The aggregate comparison is saved to `results/tables/cbc11_calibrated_cv.csv`.

## Nested outer-CV results

These are calibrated, out-of-fold estimates from five outer folds over the 6,476 rows in `train.csv`. They are not a held-out test-set result.

| Model | Multiclass log-loss (mean +/- fold SD) | Outer CV time | Final tune + calibration time | Selected |
|---|---:|---:|---:|---|
| Logistic regression | 0.322186 +/- 0.014471 | 4.12 min | 0.83 min | No |
| LightGBM | 0.070764 +/- 0.009079 | 6.57 min | 1.50 min | Yes |
| MLP | 0.143116 +/- 0.014316 | 9.22 min | 2.13 min | No |

### Logistic-regression log-loss check

The earlier 0.335825 result was reproduced on the same outer folds with C=1, no class weighting, and the default sigmoid calibrated ensemble. The tuned run had selected C=30 using uncalibrated log-loss, then used a single-model sigmoid calibrator. That search objective did not match the deployed calibrated probabilities: at C=30, uncalibrated log-loss was 0.281982, but sigmoid-calibrated log-loss rose to 0.446038 (0.447237 with `ensemble=False`). At C=1, sigmoid was 0.335825 with the default ensemble and 0.344300 with `ensemble=False`. C=10 had the best uncalibrated score (0.281956), yet its sigmoid-calibrated score was 0.405179. This explains why selecting by raw log-loss favored an overconfident, high-C model.

No `ConvergenceWarning` occurred across the C/class-weight/calibration diagnostic or the corrected nested search. Balanced class weights did not help: the best sigmoid result with balanced weights was 0.341130. Isotonic calibration scored 0.292461 at C=0.3 in the same-fold diagnostic; it remains a diagnostic comparison, not the selected method, because choosing calibration from those outer-fold results would use the evaluation folds for model selection. The corrected 16-combination randomized search scores sigmoid-calibrated pipelines inside each inner fold and selects C=0.1, `class_weight=None`. Its nested outer-CV log-loss is 0.322186 +/- 0.014471.

The fixed-configuration diagnostic took 1.92 minutes and is saved in `results/tables/lr_calibration_diagnostic.csv`.

The recorded environment used an AMD64 CPU with 8 logical cores and 13.9 GiB RAM; these estimators ran on CPU (no GPU). See notebook output cells for the exact Python and library versions and per-class metrics.

## API

Check health and request a prediction from another PowerShell window:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
$body = '{"Hgb":12.4,"Hct":37.2,"MCV":86,"MCH":28.7,"RDW%":13,"PLT":250,"WBC":7.5,"NEUTRO%":60,"LYMPH%":30,"MONO%":7}'
Invoke-RestMethod -Uri http://127.0.0.1:8000/predict -Method Post -ContentType 'application/json' -Body $body
```

`EOSINO%` may be omitted and is imputed inside the fitted pipeline. `/predict` accepts an optional `model` field: `lr`, `lgbm`, or `mlp`; it defaults to `lgbm`. Each choice uses that model's own saved E1 thresholds. `/health` lists the three loaded models. Stop the server with `Ctrl+C`.

## Frozen experiments and final evaluation

Notebook 07 adapts Mirna's experiment/evaluation workflow to the official CBC11 pipelines. E1 uses the original real `train.csv`; E2 adds synthetic CML-new and MN records to real training rows; E3 uses real training negatives plus synthetic positives. E4 is a separate synthetic CML-follow-up stress cohort, not real test evidence. Synthetic rows are never used for calibration or final test evaluation.

The model, calibration method, parameters, experiment setup, and winner were frozen from `train.csv` only. `cal.csv` was used only to compute each model's 95% and 99% conformal thresholds. The selected E1 model is LightGBM, with train-only nested-CV log-loss 0.070764. Each of the three official model files carries its own thresholds and training class shares. Notebook 08 loads the three E1 files as-is, fits E2/E3 models in memory from frozen choices, and loads `test.csv` once. It does not change the official models or thresholds based on test results. Team members had already viewed test results before this final evaluation, so this is not a blind evaluation.

The real test split contains 2,159 rows (48 CML, 914 MN, 1,197 NEG). E1 results:

| Model | Log-loss | Binary AUROC | Macro OVR AUROC | 95% deferred | 95% sensitivity (95% bootstrap CI) | 99% deferred | 99% sensitivity (95% bootstrap CI) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic regression | 0.3356 | 0.9464 | 0.9608 | 45.3% | 93.6% (91.9–94.9%) | 20.1% | 98.2% (97.4–99.1%) |
| LightGBM | 0.0840 | 0.9964 | 0.9972 | 57.0% | 94.7% (93.2–96.2%) | 52.7% | 99.0% (98.2–99.5%) |
| MLP | 0.1477 | 0.9917 | 0.9930 | 56.2% | 94.1% (92.6–95.4%) | 48.6% | 98.6% (97.9–99.4%) |

At the 95% threshold, LightGBM's achieved sensitivity was 95.8% for CML (95% bootstrap CI 89.6–100%) and 94.6% for MN (93.2–96.1%). At 99%, it was 97.9% for CML (93.8–100%) and 99.0% for MN (98.4–99.6%). Its argmax per-class precision/recall was CML 97.8%/91.7%, MN 96.5%/96.7%, and NEG 97.5%/97.6%. The nominal 95% target was not reached overall by any E1 model (LightGBM achieved 94.7%); this is reported without changing the threshold. Full E1/E2/E3 metrics, per-class results, confusion matrices, ROC curves, bootstrap intervals, subtype misses, and permutation importance are in notebook 08 and `results/tables/final_test_*.csv`.

For comparison, the NGS-for-everyone baseline has 100% sensitivity and no deferrals. The reporting-only clinician CBC rule deferred 9.3%, with 88.0% overall sensitivity, 100% CML sensitivity, and 87.4% MN sensitivity. Router budget calculations are assumptions: NGS USD 400, PCR USD 50, missed-case loss 10 times NGS, positive prevalence 5%/10%/20%, and exchange rate EGP/USD 30/50/60. For the selected E1 LightGBM at the 95% threshold, assumed missed cases per 1,000 and assumed savings (EGP per 1,000) are shown together:

| Assumed prevalence | Misses / 1,000 | EGP/USD 30 saving | EGP/USD 50 saving | EGP/USD 60 saving |
|---:|---:|---:|---:|---:|
| 5% | 2.23 | 11.26m | 18.77m | 22.52m |
| 10% | 2.91 | 10.60m | 17.66m | 21.19m |
| 20% | 2.91 | 9.29m | 15.49m | 18.58m |

These are scenario outputs from explicit assumptions, not observed local prices, prevalence, or realized savings. `final_router_budget_assumptions.csv` contains all models, E1/E2/E3 experiments, both thresholds, and scenario combinations. In `/predict`, pathway A means full NGS, B means PCR first, and C means defer. The API response returns the selected path, assumed expected cost, and all price/prevalence assumptions. Routing uses the saved 95% thresholds through `src/router.py`.
