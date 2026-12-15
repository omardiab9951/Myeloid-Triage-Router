# Cost-Safe Molecular Test Router: Project Structure

## 1. The structure

```text
cost-safe-router/
├── data/
│   ├── raw/
│   │   └── Elsafty_Reports_of_Myeloid_Neoplasms_2024.xlsx
│   └── processed/
│       ├── real_clean.csv
│       ├── synthetic_clean.csv
│       └── split.json
├── notebooks/
│   ├── 01_build_tables.ipynb
│   ├── 02_split.ipynb
│   ├── 03_eda.ipynb
│   ├── 04_shortcut_audit.ipynb
│   ├── 05_features_preprocessing.ipynb
│   ├── 06_models_E1.ipynb
│   ├── 07_experiments_E2_E3_E4.ipynb
│   └── 08_comparison_and_figures.ipynb
├── src/
│   ├── config.py
│   ├── data.py
│   ├── features.py
│   ├── models.py
│   ├── conformal.py
│   ├── router.py
│   ├── evaluate.py
│   └── run.py
├── results/
│   ├── models/
│   ├── predictions/
│   ├── tables/
│   └── figures/
├── app/
│   └── streamlit_app.py
├── report/
├── requirements.txt
├── README.md
└── .gitignore
```

## 2. How the system works

```text
Excel file (data/raw)
      ↓  data.py
Clean tables (data/processed)
      ↓  split once
Train 60%  |  Calibration 20%  |  Test 20%
      ↓  EDA + shortcut audit (training part only)
      ↓  features.py
Features
      ↓  models.py + run.py
Trained and calibrated models (LR, LightGBM, MLP)
      ↓  conformal.py (uses the calibration part)
Safety threshold
      ↓  router.py
Decision: Full NGS  |  PCR first  |  Defer
      ↓  evaluate.py (uses the test part)
Tables and figures (results)
      ↓
Streamlit app + Report
```

## 3. Why every folder exists

| Folder | What is inside | Why we need it |
|---|---|---|
| `data/` | All datasets | Keeps data separate from code |
| `data/raw/` | The original file | An untouched copy we can always go back to. **Never edit it** |
| `data/processed/` | Clean data and the split | So we clean once and the whole team uses the same data |
| `notebooks/` | Jupyter notebooks | To explore, run steps and see outputs. Numbered in working order |
| `src/` | Python files | Reusable code, written once and imported anywhere |
| `results/` | Everything the code produces | So outputs don't get mixed with code or data |
| `results/models/` | Trained models | So we can use a model again without retraining |
| `results/predictions/` | Predicted probabilities and run info | Evaluation and the app read from here |
| `results/tables/` | Result tables | Numbers for the report |
| `results/figures/` | Charts | Images for the report and slides |
| `app/` | The web app | Keeps the product separate from the research code |
| `report/` | Report and slides | What we present to the doctor |

## 4. Why every file exists

### Data files

| File | Why we need it |
|---|---|
| `Elsafty_..._2024.xlsx` | The source dataset, with its 4 sheets |
| `real_clean.csv` | Real patients only. Used for training, calibration and testing |
| `synthetic_clean.csv` | Simulated patients. **Never** used for calibration or the main test set |
| `split.json` | Records which rows are train, calibration and test, so all teammates compare on the same patients |

### Notebooks

| File | Why we need it |
|---|---|
| `01_build_tables.ipynb` | Turn the Excel sheets into clean tables and check them |
| `02_split.ipynb` | Create the split once, before looking at the data closely |
| `03_eda.ipynb` | Understand the data: distributions, missing values, outliers |
| `04_shortcut_audit.ipynb` | Investigate why the classes are so suspiciously easy to separate |
| `05_features_preprocessing.ipynb` | Test whether engineered features help |
| `06_models_E1.ipynb` | Train the 3 models on real data (the main experiment) |
| `07_experiments_E2_E3_E4.ipynb` | Test the effect of synthetic data and run the stress test |
| `08_comparison_and_figures.ipynb` | Compare the models and draw the final charts |

### Source code

| File | Why we need it | Think of it as |
|---|---|---|
| `config.py` | Seed, column names, paths, safety targets in one place | The settings menu |
| `data.py` | Functions that load and clean the data | The cleaner |
| `features.py` | Functions that create new columns such as `ANC` and `NLR` | The chef's prep |
| `models.py` | Defines, tunes and calibrates LR, LightGBM and MLP | The brain |
| `conformal.py` | Computes the threshold below which deferral is allowed | The safety guard |
| `router.py` | Chooses Full NGS, PCR first or Defer, and computes costs | The decision maker |
| `evaluate.py` | Sensitivity, specificity, AUROC, confidence intervals | The examiner |
| `run.py` | Connects training, calibration, thresholds and saving for one experiment | The manager |

### App and root files

| File | Why we need it |
|---|---|
| `app/streamlit_app.py` | An interactive simulator for trying prices, prevalence and safety targets |
| `requirements.txt` | Lists libraries and versions, so the project runs the same on every laptop |
| `README.md` | The first file a new person reads: what the project is and how to run it |
| `.gitignore` | Tells Git what not to upload, such as cache files and virtual environments |

## 5. API contract: how the parts talk to each other

An **API contract** is an agreement between two pieces of code: *"You give me this input, in this shape, and I promise to return this output."*

It's like a restaurant menu. You don't need to know how the kitchen works, only what to order and what you'll get back.

This project has **no web server or REST API**. The files communicate in two ways:
1. **Function calls** (one file imports a function from another)
2. **Saved files** (one step writes a file, a later step reads it)

### 5.1 Who calls whom

```text
config.py  ← settings imported by the other files

data.py ──► real, synthetic tables
               │
               ▼
features.py ─► tables with features
               │
               ▼
run.py ──────► models.py      tune() then calibrate()
  │
  ├──────────► conformal.py   conformal_rule()
  ├──────────► router.py      class_shares()
  │
  ▼
results/predictions/  +  results/models/
  │
  ├──► evaluate.py  ──► conformal.py  can_defer()
  └──► streamlit_app.py ──► router.py  route(), budget()
                        └─► evaluate.py  eval_deferral()

router.py ──► conformal.py  can_defer()
```

### 5.2 The contract of each function

`n` = number of patients.

| File | Function | You give it | It returns |
|---|---|---|---|
| `data.py` | `load_real(path)` | Excel path | Table, 10,794 rows: `row_id`, Age, Gender, 11 CBC columns, `label`, `source`, `subcat` |
| `data.py` | `load_synthetic(path)` | Excel path | Table, 3,647 rows: `row_id`, 11 CBC columns, `subcat`, `label`, `source` |
| `features.py` | `add_features(df)` | Table with the 11 CBC columns | Copy of the table + 11 new columns |
| `models.py` | `make_pipeline(name)` | `"lr"`, `"lgbm"` or `"mlp"` | Untrained pipeline |
| `models.py` | `tune(name, X, y)` | Model name, training features and labels | Fitted search object (`best_estimator_`, `best_params_`, `best_score_`) |
| `models.py` | `calibrate(pipe, X, y, method)` | Best pipeline, training data, `"sigmoid"` or `"isotonic"` | Calibrated model with `predict_proba` |
| `conformal.py` | `conformal_threshold(pos_scores, alpha)` | Scores of positive patients, e.g. `alpha=0.05` | A float `t`, or `None` if there are too few patients |
| `conformal.py` | `conformal_rule(P_cal, y_cal, alpha, alpha_cml)` | Calibration probabilities and labels | `(t, t_cml)` |
| `conformal.py` | `can_defer(P, t, t_cml)` | Probabilities and thresholds | `n` booleans: `True` = passes the safety check |
| `router.py` | `class_shares(y)` | Labels | 3 shares: `[CML, MN, NEG]` |
| `router.py` | `assumed_shares(p_pos)` | Assumed prevalence, e.g. `0.10` | 3 shares: `[CML, MN, NEG]` |
| `router.py` | `prior_shift(P, pi_train, pi_new)` | Probabilities, old and new class shares | Adjusted probabilities, `(n, 3)` |
| `router.py` | `route(P, t, t_cml, C_ngs, C_pcr, C_miss, pi_train, pi_new)` | Probabilities, thresholds, costs, class shares | `n` letters: `"A"` NGS, `"B"` PCR first, `"C"` defer |
| `router.py` | `budget(y, path, pi_new, C_ngs, C_pcr)` | True labels, routes, class shares, prices | Dict: pathway shares, cost, saving, missed per 1,000, break-even |
| `evaluate.py` | `eval_deferral(P, y, t, t_cml)` | Probabilities, true labels, thresholds | Dict: deferred share, sensitivity (overall, CML, MN), specificity |
| `run.py` | `run_experiment(...)` | Experiment name, model name, train/cal/test data, feature columns | `(model, info)` and saves the files in 5.3 |

### 5.3 The contract of the saved files

| File | Written by | Read by | Contents |
|---|---|---|---|
| `split.json` | Split notebook | All training and evaluation code | `train`, `cal`, `test` row ids + `seed` |
| `{exp}_{model}.joblib` | `run.py` | E4, explainability | The calibrated model |
| `{exp}_{model}_P_cal.npy` | `run.py` | Checks and analysis | Calibration probabilities, `(n, 3)` |
| `{exp}_{model}_P_test.npy` | `run.py` | Evaluation, app | Test probabilities, `(n, 3)` |
| `y_cal.npy`, `y_test.npy` | `run.py` | Evaluation, app | True labels |
| `{exp}_{model}_info.json` | `run.py` | Evaluation, E4, app | Best params, CV log-loss, `pi_train`, thresholds |

Example: `E1_lgbm_P_test.npy` = LightGBM's test probabilities in Experiment 1.

### 5.4 One patient's journey

*The numbers are made up to show the flow.*

```text
1. Input        WBC = 6.2, Hgb = 13.5, PLT = 240, ...
2. features.py  adds ANC, ALC, NLR, ...
3. model        P = [0.01, 0.03, 0.96]        # CML, MN, NEG
4. score        s = 0.01 + 0.03 = 0.04
5. safety       Is s < t (say 0.10)?  Yes.  Is p_CML < t_cml?  Say yes.
6. cost         Is adjusted_s × C_miss < cost of the cheapest test?  Say yes.
7. router.py    Both checks passed → "C" (Defer)
```

If step 5 or 6 had failed, the patient would get `"B"` (PCR first) or `"A"` (Full NGS).

### 5.5 Rules the whole team must not break

1. **Probability columns are always in the order `[CML, MN, NEG]`.** `P[:, 0]` is CML and `P[:, 2]` is NEG.
2. **Labels are exactly `"CML"`, `"MN"`, `"NEG"`.** (`"CML_FU"` exists only for Experiment E4.)
3. **Same feature columns, in the same order**, for training and prediction.
4. **The safety check uses the original score.** Only the cost checks use the prior-shifted score.
5. **`t = None` means nobody can be deferred.** `t_cml = None` means only the extra CML check is off.
6. **Don't change a function's inputs, outputs or a saved file's name without telling the team.** That is breaking the contract.

## 6. Rules to remember

1. **Never edit** anything in `data/raw/`.
2. **Make the split once.** Everyone uses the same `split.json`.
3. **Fit everything on the training data only** (imputer, scaler, model, calibrator).
4. **The calibration set** is for the safety threshold.
5. **The test set** is for the final evaluation only. Never tune on it.
6. **Code used more than once goes in `src/`.**
