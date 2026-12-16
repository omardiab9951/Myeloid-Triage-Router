# Cost-Safe Molecular Test Router: Project Progress

**Last updated:** 16 December 2026

## 1. The project in short

For a patient already referred for molecular testing, our system reads the blood count (CBC) and recommends one of three pathways: **Full NGS**, **PCR first**, or **Defer**. It is an offline research simulation. It does not diagnose.

## 2. Status

| Step | Status | Where |
|---|---|---|
| Project setup (conda env `router`, seed 42) | Done | `requirements.txt`, `src/config.py` |
| Build clean data | Done | `notebooks/01_build_tables.ipynb` |
| Train / calibration / test split | Done, locked | `notebooks/02_split.ipynb` |
| EDA | Done | `notebooks/03_eda.ipynb` |
| Shortcut audit | Done | `notebooks/04_shortcut_audit.ipynb` |
| Feature engineering + preprocessing | Done | `notebooks/05_features_preprocessing.ipynb` |
| Save final datasets to `data/final/` | **In progress** (prompt written, result not confirmed yet) | `notebooks/05_features_preprocessing.ipynb` |
| Safety threshold + router | To do | `src/conformal.py`, `src/router.py` |
| Train and tune LR, LightGBM, MLP | To do | `notebooks/06_models_E1.ipynb` |
| Experiments E2, E3, E4 | To do | `notebooks/07_experiments_E2_E3_E4.ipynb` |
| Model comparison and evaluation | To do | `notebooks/08_comparison_and_figures.ipynb` |
| Streamlit app | To do | `app/streamlit_app.py` |
| Report and slides | To do | `report/` |

## 3. What we did

### Step 1: Setup
- Created the project structure.
- Created a conda environment called `router` (Python 3.11).
- Fixed the random seed at **42** so results are repeatable.

### Step 2: Clean data
We read the 4 Excel sheets and kept only the approved columns. No diagnosis text, gene results or flow cytometry.

| Data | Rows | CML | MN | NEG | CML_FU |
|---|---:|---:|---:|---:|---:|
| Real | 10,794 | 243 | 4,567 | 5,984 | - |
| Synthetic | 3,647 | 120 | 2,879 | - | 648 |

`CML` = chronic myeloid leukemia, `MN` = other myeloid neoplasm, `NEG` = NGS-negative, `CML_FU` = CML follow-up.

Only `EOSINO%` has missing values: 101 in real, 168 in synthetic.

### Step 3: Split
We split the real patients **before** exploring them, stratified by class.

| Group | Rows | CML | MN | NEG | Used for |
|---|---:|---:|---:|---:|---|
| Train | 6,476 | 146 | 2,740 | 3,590 | Training and tuning |
| Calibration | 2,159 | 49 | 913 | 1,197 | Safety threshold |
| Test | 2,159 | 48 | 914 | 1,197 | Final evaluation only |

The split is saved in `data/processed/split.json`. **Never regenerate it.**

### Step 4: EDA (training data only)
- 44.6% of patients are positive (CML or MN), 55.4% are NEG.
- No full duplicate rows and no repeated CBC profiles.
- Strongest single features (AUROC, positive vs NEG): `LYMPH%` 0.877, `NEUTRO%` 0.775, `RDW%` 0.765.
- All 60 missing `EOSINO%` values in training are in NEG.
- Median age: CML 65, NEG 72, MN 77.
- Synthetic positives look different from real positives (median `NEUTRO%` 43.8 vs 73.6).

### Step 5: Shortcut audit (training data only)
We checked whether the classes are suspiciously easy to separate.

| Test | AUROC | Meaning |
|---|---:|---|
| All 11 CBC features, positive vs NEG | 0.996 | Unusually easy |
| CML vs the rest | 1.000 | Almost perfectly separable |
| Differential % only | 0.982 | Most of the signal is here |
| All except differential % | 0.952 | Signal remains without them |
| `LYMPH%` only | 0.945 | Very strong for one feature |
| Differential sum only | 0.737 | Possible fingerprint (CML never above 94.5) |
| `EOSINO%` missing or not | 0.508 | Close to a coin flip |
| Real vs synthetic positives | 0.998 | Very different sources |

**Conclusion:** the separation could be real biology or differences in how each sheet was produced. This dataset cannot tell us which, so our results may be optimistic and need validation on data from another hospital.

### Step 6: Features and preprocessing
- Created 11 new features: `ANC`, `ALC`, `AMC`, `AEC`, `NLR`, `RBC_est`, `Mentzer`, `MCHC`, `logWBC`, `logPLT`, `WBC_PLT_ratio`.
- Compared raw vs engineered features with 5-fold cross-validation and a rule set in advance.
- **Result: 22 features** (11 original + 11 engineered), saved in `results/tables/feature_set.json`.
- Age and Gender were tested but stay out of the main model.
- Pipelines: median imputation for all 3 models, plus scaling for LR and MLP.

## 4. Decisions we made

1. Split before EDA.
2. Real patients only for the main model. Synthetic data is only for separate experiments.
3. Imputation and scaling happen inside the Pipeline, fitted on training folds only.
4. No missing-value indicator and no differential sum as features.
5. Outliers are kept, because extreme values can be real disease.
6. All 3 models use the same 22 features.
7. Charts display inside the notebooks and are not saved as images.

## 5. Limitations for the report

- No patient ID, so the same patient could appear in more than one group.
- NGS-negative does not prove the patient has no disease.
- Only 243 real CML patients, so CML results will be unstable.
- About 45% positives, which may not match a real clinic.
- Classes are unusually separable (see the audit).
- One data source, with no external validation.

## 6. Fixes still to do

- [ ] Apply the CML safety check to **all** patients, not only those with a high `p_CML`.
- [ ] Rerun the full router for each prevalence, cost and price setting, because sensitivity and specificity can change.
- [ ] State the "same CML / non-CML mix" assumption for the missed-case limit and add a stress test.
- [ ] Choose the winning model on training out-of-fold predictions, not on the test set.
- [ ] Compare the actual training score with the CV score in the overfitting check.
- [ ] Report `safety-only` and `full router` results separately, in the report and the app.
- [ ] Make sure `calibrate()` is in `models.py` and the best model is saved for SHAP.
- [ ] Make the idea document and the code agree on inputs (the idea says CBC + smear, we use CBC only).

## 7. Next steps

1. Confirm `data/final/` has `train.csv`, `cal.csv` and `test.csv`.
2. Write `conformal.py` and `router.py` and test them on fake scores.
3. Train and tune LR, LightGBM and MLP.
4. Calibrate the probabilities and set the safety threshold.
5. Run the experiments and compare the models.
6. Build the Streamlit app.
7. Write the report and slides.
