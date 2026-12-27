# Modeling Report: Cost-Safe Molecular Test Router

Research simulation only. Not a clinical tool.

## 1. Goal
Predict three classes from 11 blood count values: **CML**, **MN** (other myeloid neoplasm) and **NEG** (NGS-negative). The router then suggests Full NGS, PCR first or Defer.

## 2. Data
|Part|Rows|CML|MN|NEG|Use|
|---|---|---|---|---|---|
|Train|6476|146|2740|3590|Training and tuning|
|Calibration|2159|49|913|1197|Safety thresholds|
|Test|2159|48|914|1197|Final evaluation|

- Inputs: Hgb, Hct, MCV, MCH, RDW%, PLT, WBC, NEUTRO%, LYMPH%, MONO%, EOSINO%.
- 11 engineered features are created inside each pipeline (22 in total).
- Missing values are filled with the training median.

**Shortcut audit:** all 11 inputs separated positive from NEG with AUROC 0.996. This is unusually easy, and the dataset cannot tell us why, so results may be optimistic.

## 3. Training
- Models: Logistic Regression (baseline), LightGBM, MLP.
- Hyperparameters tuned on training data with nested cross-validation.
- Probabilities calibrated with the sigmoid method (3-fold).
- Winner chosen by log-loss on training data only (lower is better).

|Model|Log-loss (mean ± SD)|
|---|---|
|LightGBM|0.071 ± 0.009|
|MLP|0.143 ± 0.014|
|Logistic Regression|0.322 ± 0.014|

**Selected model: LightGBM.**

**Problem found and fixed:** Logistic Regression was first tuned before calibration but scored after it (log-loss 0.447). Tuning the calibrated pipeline directly gave 0.322. All three models were then tuned this way.

## 4. Safety thresholds (set on the calibration set only)
|Model|Target|Threshold t|CML threshold|
|---|---|---|---|
|Logistic Regression|95%|0.310|0.127|
|Logistic Regression|99%|0.054|0.127|
|LightGBM|95%|0.678|0.458|
|LightGBM|99%|0.151|0.458|
|MLP|95%|0.545|0.370|
|MLP|99%|0.045|0.370|

A patient passes the safety check only if `1 - p_NEG` is below `t` **and** `p_CML` is below the CML threshold.

## 5. Test results (real patients, safety check only, before the cost rule)
Sensitivity = share of positive patients who are **not** deferred.

|Model|Test log-loss|AUROC (positive vs NEG)|
|---|---|---|
|Logistic Regression|0.336|0.946|
|LightGBM|0.084|0.996|
|MLP|0.148|0.992|

|Model|Target|Sensitivity|95% CI|CML|MN|Deferred|
|---|---|---|---|---|---|---|
|Logistic Regression|95%|93.6%|91.9% to 94.9%|100.0%|93.2%|45.3%|
|Logistic Regression|99%|98.2%|97.4% to 99.1%|100.0%|98.1%|20.1%|
|LightGBM|95%|94.7%|93.2% to 96.2%|95.8%|94.6%|57.0%|
|LightGBM|99%|99.0%|98.2% to 99.5%|97.9%|99.0%|52.7%|
|MLP|95%|94.1%|92.6% to 95.4%|100.0%|93.8%|56.2%|
|MLP|99%|98.6%|97.9% to 99.4%|100.0%|98.6%|48.6%|

Some point estimates are below their target. Report them as they are.

### Precision and recall per class
|Model|Class|Precision|Recall|Patients|
|---|---|---|---|---|
|Logistic Regression|CML|81.1%|89.6%|48|
|Logistic Regression|MN|90.3%|85.1%|914|
|Logistic Regression|NEG|89.9%|93.4%|1197|
|LightGBM|CML|97.8%|91.7%|48|
|LightGBM|MN|96.5%|96.7%|914|
|LightGBM|NEG|97.5%|97.6%|1197|
|MLP|CML|91.5%|89.6%|48|
|MLP|MN|94.6%|94.1%|914|
|MLP|NEG|95.8%|96.3%|1197|

**Simple baseline:** a clinician-style blood count rule deferred 9.3% with 88.0% sensitivity.

### LightGBM missed cases by sub-type
|Sub-type|Target|Missed / total|
|---|---|---|
|Acute Leukemia|95%|0 / 94|
|CML|95%|2 / 48|
|Clonal Hematopoiesis (CH)|95%|4 / 50|
|MDS|95%|37 / 329|
|MDS/MPN|95%|4 / 146|
|MPN|95%|4 / 295|
|Acute Leukemia|99%|0 / 94|
|CML|99%|1 / 48|
|Clonal Hematopoiesis (CH)|99%|1 / 50|
|MDS|99%|7 / 329|
|MDS/MPN|99%|0 / 146|
|MPN|99%|1 / 295|

## 6. Synthetic data experiments
- **E2:** real training data plus synthetic positives.
- **E3:** real NEG plus synthetic positives only.
- **E4:** synthetic CML follow-up patients, used as a stress test.

|Experiment|Model|Test log-loss|Sensitivity at 95%|CML recall|
|---|---|---|---|---|
|E1|Logistic Regression|0.336|93.6%|89.6%|
|E1|LightGBM|0.084|94.7%|91.7%|
|E1|MLP|0.148|94.1%|89.6%|
|E2|Logistic Regression|0.504|93.5%|0.0%|
|E2|LightGBM|0.106|94.1%|79.2%|
|E2|MLP|0.175|93.8%|85.4%|
|E3|Logistic Regression|0.824|95.1%|0.0%|
|E3|LightGBM|0.626|95.5%|0.0%|
|E3|MLP|0.982|95.4%|0.0%|

Synthetic data did not improve log-loss.

### E4: share of follow-up patients that would be deferred
|Model|At 95%|At 99%|
|---|---|---|
|Logistic Regression|34.9%|18.7%|
|LightGBM|48.0%|21.6%|
|MLP|23.5%|9.3%|

**The router must not be used for CML follow-up patients.**

## 7. Cost scenarios (LightGBM, 95% target, full router)
Assumptions, not real prices: NGS 400 USD, PCR 50 USD, missed-case loss 10 × NGS.

|Assumed positives|Deferred|Missed per 1,000|Saving per 1,000 patients (EGP, at 50 per USD)|
|---|---|---|---|
|5.0%|93.6%|2.23|18.77 million|
|10.0%|87.9%|2.91|17.66 million|
|20.0%|76.6%|2.91|15.49 million|

## 8. Saved models and app
- `models/lr_calibrated.joblib`, `models/lgbm_calibrated.joblib`, `models/mlp_calibrated.joblib`
- FastAPI (`app/backend/main.py`) with `/health` and `/predict`; LightGBM is the default.
- Streamlit frontend (`app/streamlit_app.py`).

## 9. Limitations
- Team members had seen test results before the final evaluation, so the test was not blind.
- One data source and no external validation.
- No patient ID, so one patient could appear in more than one part.
- NEG does not prove that a patient has no disease.
- Only 243 real CML patients.
- About 45% positives, which may not match a real clinic.
- Retraining LightGBM can give slightly different numbers.

## Source
Numbers come from the CSV files in `results/tables/`, except the split counts, the shortcut audit AUROC and the earlier 0.447 score, which come from the project notes and training runs.
