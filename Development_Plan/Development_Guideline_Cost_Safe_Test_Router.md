# Development Guideline: Cost-Safe Molecular Test Router

**Project question:** *Which model lets a lab safely skip the most molecular tests?*
**Team:** 3 university students (beginner to intermediate in Data Science)
**Dataset:** `Elsafty_Reports_of_Myeloid_Neoplasms_2024.xlsx` (all 4 sheets used)
**Models:** Logistic Regression, Gradient Boosting (LightGBM), MLP neural network. All trained from scratch, no pretrained models.
**Duration:** 5 days (see Part P)
**Status:** research simulation only. Nothing here is a clinical recommendation.

---

## How to use this file

1. Work **top to bottom**. Every phase says what to do, why, the code, and a "done when" checklist.
2. Code blocks are **templates that work in principle**. Run them in small pieces, read the errors, and adapt names to your own notebook.
3. Anything marked **RULE** must never be broken. These rules protect you from data leakage, which is the number-one way to get a fake result.
4. Anything marked **ASSUMPTION** is a number we made up (prices, prevalence, ranges). Write it clearly in your report as an assumption.
5. Facts in Part D come from our first inspection of the file. **Re-run them yourself** on Day 1 and fix this file if a number differs.

### The 8 golden rules (print these)

| # | RULE |
|---|---|
| 1 | The test set is opened **once per experiment**, at the very end. Never tune on it. |
| 2 | Every fitted step (imputer, scaler, model, calibrator) is fitted on **training data only**. |
| 3 | The conformal threshold is computed **only** on the calibration set, using **real** positive patients. |
| 4 | Synthetic rows go in **training only**. Never in calibration or test. |
| 5 | Never use the raw CPC text, gene columns, mutation counts, sub-category, flow-cytometry fields, or sparse columns as model inputs. |
| 6 | Always report **missed cases per 1,000** next to any saving. |
| 7 | Never write "safe to skip tests" or "diagnoses cancer". We simulate a decision tool. |
| 8 | One random seed (`SEED = 42`) everywhere, and one saved split file shared by all three people. |

---

# Part A. The project in plain words

### A.1 The idea

A hospital has patients that a doctor **already suspects** have a blood cancer (a myeloid neoplasm). The doctor sends the blood for molecular testing. Two tests matter:

- **PCR for BCR-ABL1:** a cheaper, targeted test that confirms CML (chronic myeloid leukemia).
- **NGS panel:** an expensive test that reads many genes at once (66 genes in our dataset).

Our system reads only the **routine blood count (CBC)** and recommends one of three pathways:

| Pathway | Meaning |
|---|---|
| **A. Full NGS** | Default. Also used when the model is unsure. |
| **B. PCR first** | The blood count looks like CML. Do the cheap PCR first; if negative, continue to NGS. |
| **C. Defer** | The patient is very likely negative **and** a statistical safety rule passes. (Simulation only.) |

### A.2 Why three models

Your doctor will ask "which model is best?". We answer with a fair comparison: same data, same split, same features, same calibration, same safety rule. The only difference is the model family:

| # | Model | Family | Why it is in the comparison |
|---|---|---|---|
| 1 | Logistic Regression | Linear | Simple, interpretable baseline. Shows how much harder models add. |
| 2 | Gradient Boosting (LightGBM) | Trees | Usually strongest on tabular data. Works with SHAP explanations. |
| 3 | MLP (neural network) | Neural | Learns smooth non-linear patterns. Needs scaling and careful tuning. |

### A.3 What makes this project more than "train a model"

| # | Innovation | What you deliver |
|---|---|---|
| 1 | **"Too good to be true" audit.** CBC alone gave AUROC ~0.95 to ~1.0 in our quick check. | A written finding explaining why the classes are so separable. |
| 2 | **Safety guarantee** (conformal threshold). | Every model judged at the same guaranteed sensitivity (95% and 99%). |
| 3 | **Decision-focused comparison.** | Tests deferred and missed cases per 1,000, not only accuracy. |
| 4 | **Per-class safety check.** | Sensitivity reported separately for CML. |
| 5 | **Prevalence stress test.** | Results re-computed at 5%, 10%, 20% positive prevalence. |
| 6 | **Real versus synthetic experiments (E1 to E4).** | A 3 x 3 table of models x experiments. |
| 7 | **Cost simulator** (Streamlit) with exchange-rate slider. | A working app. |
| 8 | **Error analysis and explainability.** | Which sub-types get missed, and why. |

### A.4 What we can and cannot claim (claim ladder)

| Claim | Allowed? |
|---|---|
| "In our dataset, model X defers Y% of tests at guaranteed sensitivity >= 95%, with Z missed cases per 1,000, under assumed prices." | **Yes** (simulation result) |
| "Savings scale with the exchange rate if the dollar price is fixed." | **Yes** (arithmetic) |
| "The router saves X EGP per year in Egyptian hospitals." | **No** (no real prices or volumes) |
| "It is safe to skip tests." | **No** |
| "The model diagnoses cancer." | **No** |
| "It works on healthy people at a routine checkup." | **No** (all patients were already referred) |
| "Egypt cannot do molecular tests locally." | **No** (not supported) |

---

# Part B. Setup

### B.1 Tools

- Python 3.10+ in **Google Colab** (easiest for the team) or Jupyter locally.
- Git + a shared GitHub repo, or a shared Google Drive folder. Whichever you pick, **everyone must use the same split file**.

### B.2 Install

```bash
pip install pandas numpy scikit-learn lightgbm matplotlib seaborn scipy openpyxl joblib shap streamlit plotly
```

`requirements.txt` (pin the versions you actually use, run `pip freeze | grep -E "pandas|numpy|scikit-learn|lightgbm|shap|streamlit"` and paste the output).

### B.3 Folder structure

```
project/
  data/
    raw/        Elsafty_Reports_of_Myeloid_Neoplasms_2024.xlsx   (never edit)
    processed/  real_clean.csv, synthetic_clean.csv, split.json
  notebooks/
    01_build_tables.ipynb
    02_split.ipynb
    03_eda.ipynb
    04_shortcut_audit.ipynb
    05_features_preprocessing.ipynb
    06_models_E1.ipynb
    07_experiments_E2_E3_E4.ipynb
    08_comparison_and_figures.ipynb
  src/
    config.py  data.py  features.py  models.py  conformal.py  router.py  evaluate.py
  results/
    models/  tables/  figures/  predictions/
  app/
    streamlit_app.py
  report/
```

### B.4 `src/config.py` (everyone imports this)

```python
SEED = 42

# The 11 CBC columns that exist in ALL four sheets (real + synthetic)
CBC11 = ["Hgb", "Hct", "MCV", "MCH", "RDW%", "PLT", "WBC",
         "NEUTRO%", "LYMPH%", "MONO%", "EOSINO%"]

DEMOG = ["Age", "Gender"]          # real sheets only (synthetic has none)

LABELS = ["CML", "MN", "NEG"]      # alphabetical = the order sklearn uses in predict_proba
ALPHAS = {"95": 0.05, "99": 0.01}  # safety targets: 95% and 99% sensitivity

RAW_PATH = "data/raw/Elsafty_Reports_of_Myeloid_Neoplasms_2024.xlsx"
SPLIT_PATH = "data/processed/split.json"
```

**Why alphabetical?** scikit-learn orders the columns of `predict_proba` alphabetically by class name: `CML, MN, NEG`. We rely on this everywhere, and we `assert` it in code.

---

# Part C. Dataset facts (verify on Day 1)

### C.1 The four sheets

| Sheet | Rows | Columns | Role |
|---|---|---|---|
| `Real Non-CML MN` | 4,567 | 159 | Class **MN** (positive). Has a sub-category column. |
| `Real CML` | 243 | 35 | Class **CML** (positive). |
| `Real NGS Negative` | 5,984 | 20 | Class **NEG** (negative = no driver found by NGS, includes inconclusive cases). |
| `Synthetic Genomics` | 3,647 | 85 | Simulated, **all positive**. Training only. |

Real total = 10,794. Grand total = 14,441. Positive share in the real data = (243 + 4,567) / 10,794 = about 44.6%.

### C.2 Columns

**Use as inputs (CBC11):** `Hgb, Hct, MCV, MCH, RDW%, PLT, WBC, NEUTRO%, LYMPH%, MONO%, EOSINO%`

**Real sheets only (ablation, not main inputs):** `Age, Gender`

**Never use as inputs (leakage or inconsistent):**

| Column or group | Why it is forbidden |
|---|---|
| `Clinico-Pathologic Correlation ( CPC )` (raw text) | Contains the diagnosis. Example: "The presence of BCR::ABL1 major transcripts confirms a diagnosis of chronic myeloid leukemia." |
| All gene columns (`TET2 VAF%`, `... Amino Acid Changes`, `... Variant ID`, etc.) | They are the molecular result itself. |
| `Number of mutations/aberrations`, `Number of genes with mutations/aberrations`, `Number of AML-defining genes...` | Derived from the molecular result. |
| `Myeloid Neoplasm Sub-Category` | A diagnosis. Used **only** for error analysis, never as input. |
| `"p210 M-bcr" BCR::ABL1 Fusion Transcripts IS%` | The CML test result. |
| `NGS Myeloid Driver Mutations/Aberrations` | The label column of the negative sheet (all "Negative"). |
| `Dysplasia`, `BLAST by Flow Cytometry%`, `Promyelocyte by Flow Cytometry%` | Flow-cytometry results. Also filled very differently per class. |
| `BASO%`, `Myelo%`, `Meta%`, `nRBCs / 100 WBCs` | Present or filled very differently per sheet (for example `BASO%` is filled in 100% of CML rows but about 1% of other rows). The model would learn "is it filled?" instead of biology. |
| Synthetic: `CML History`, `Current/Previous BCR::ABL1 ...`, and all gene status columns | Molecular or treatment information. |

### C.3 Facts from our first inspection

| Fact | Value |
|---|---|
| Duplicate rows inside any real sheet | 0 |
| Identical CBC rows across real sheets or between real and synthetic | 0 |
| Missing `EOSINO%` | 101 rows (all in NEG); 168 in synthetic |
| Patient ID column | **None** |
| Date or turnaround-time column | **None** |
| Column saying PCR vs NGS per patient | **None** |
| Benign vs inconclusive split of NEG | **Not possible** (one label column, all "Negative") |
| Synthetic sub-categories | MPN 1,226; MDS/MPN 663; Acute Leukemia 553; **CML Follow-up 648**; MDS 305; Clonal Hematopoiesis 132; **CML New Case 120** |
| Synthetic has `Age` / `Gender` | **No** |
| Real MN sub-categories | MDS 1,746; MPN 1,380; MDS/MPN 745; Acute Leukemia 501; Clonal Hematopoiesis 195 |
| Median WBC | real MN 7.5, real CML 28.2, real NEG 6.5, synthetic 7.0 |
| CBC-only quick test, gradient boosting, 5-fold AUROC | positive vs NEG about 0.997; without differential % columns about 0.95; CML vs the rest about 1.0 |
| Median WBC of synthetic CML Follow-up rows | about 4.0 (treated patients look like negatives on a blood count) |

**Reading these facts:**
- The CPC text is generated by rules from the lab values (the WBC and Hgb numbers in the text matched the columns in all rows), then ends with the molecular diagnosis. Only the first sentences are blood-count-only. We do **not** use text in the main pipeline.
- The classes are unusually easy to separate. The reason could be real biology, different referral streams per sheet, or how the data were assembled. **We cannot prove which.** You will test it in Phase 4 and report it honestly.

### C.4 The labels

| Label | Source |
|---|---|
| `CML` | Real CML sheet; synthetic rows with sub-category `CML New Case` (E2 only) |
| `MN` | Real Non-CML MN sheet; synthetic rows with any other sub-category except CML Follow-up (E2 and E3 only) |
| `NEG` | Real NGS Negative sheet |
| `CML_FU` | Synthetic `CML Follow-up` (**held out**, used only in E4 as a stress test) |

Binary "positive" = `CML` or `MN`. Binary "negative" = `NEG`.


---

# Part D. Phase 1: Build the clean tables (Day 1, morning)

**Goal:** turn the messy 4-sheet workbook into two small clean tables, `real` and `synthetic`.

### D.1 Code (`src/data.py`)

```python
import numpy as np
import pandas as pd
from config import *

def load_real(path=RAW_PATH):
    nc  = pd.read_excel(path, sheet_name="Real Non-CML MN")
    cml = pd.read_excel(path, sheet_name="Real CML")
    neg = pd.read_excel(path, sheet_name="Real NGS Negative")

    parts = []
    for df, label, source in [(nc, "MN", "real_nonCML"),
                              (cml, "CML", "real_CML"),
                              (neg, "NEG", "real_NEG")]:
        t = df[DEMOG + CBC11].copy()
        t["label"] = label
        t["source"] = source
        sub = "Myeloid Neoplasm Sub-Category"
        t["subcat"] = df[sub].values if sub in df.columns else label
        parts.append(t)

    real = pd.concat(parts, ignore_index=True)
    real["Gender"] = real["Gender"].map({"Male": 1, "Female": 0})
    real.insert(0, "row_id", np.arange(len(real)))   # row_id == row position
    return real

def load_synthetic(path=RAW_PATH):
    syn = pd.read_excel(path, sheet_name="Synthetic Genomics")
    t = syn[CBC11].copy()
    sub = syn["Myeloid Neoplasm Sub-Category"].str.strip().replace(
        {"ACUTE LEUKEMIA": "Acute Leukemia"})
    t["subcat"] = sub.values
    t["label"] = np.where(sub == "CML New Case", "CML",
                  np.where(sub == "CML Follow-up", "CML_FU", "MN"))
    t["source"] = "synthetic"
    t.insert(0, "row_id", np.arange(len(t)))
    return t
```

### D.2 Sanity checks (write them as `assert`)

```python
real = load_real()
syn  = load_synthetic()

assert real.shape[0] == 10794
assert real.label.value_counts().to_dict() == {"NEG": 5984, "MN": 4567, "CML": 243}
assert syn.shape[0] == 3647
print(syn.label.value_counts())          # expect MN 2879, CML_FU 648, CML 120
print(real.isna().sum())                 # only EOSINO% should have gaps

real.to_csv("data/processed/real_clean.csv", index=False)
syn.to_csv("data/processed/synthetic_clean.csv", index=False)
```

**Tip:** reading the xlsx is slow. After this step everybody loads the CSVs.

**Done when:** both CSVs exist, assertions pass, and you wrote down the final column list.

---

# Part E. Phase 2: The locked split (Day 1, afternoon)

**RULE:** make the split **once**, **before** EDA, and share the file. Nobody makes their own split.

### E.1 Design

| Part | Share | Used for |
|---|---|---|
| Training | 60% | Fit models, tuning (cross-validation inside), probability calibration |
| Calibration | 20% | **Only** the conformal threshold |
| Test | 20% | Final numbers, opened once per experiment |

Stratified by class so every part has the same CML / MN / NEG proportions. Approximate sizes: training 6,476; calibration 2,159; test 2,159. CML: about 146 / 49 / 48.

### E.2 Code

```python
import json
from sklearn.model_selection import train_test_split
from config import *

y = real["label"].values
ids = real["row_id"].values

train_idx, temp_idx = train_test_split(
    ids, test_size=0.40, stratify=y, random_state=SEED)
cal_idx, test_idx = train_test_split(
    temp_idx, test_size=0.50, stratify=y[temp_idx], random_state=SEED)

# no overlap, nothing lost
assert len(set(train_idx) & set(cal_idx)) == 0
assert len(set(train_idx) & set(test_idx)) == 0
assert len(set(cal_idx) & set(test_idx)) == 0
assert len(train_idx) + len(cal_idx) + len(test_idx) == len(real)

json.dump({"train": train_idx.tolist(), "cal": cal_idx.tolist(),
           "test": test_idx.tolist(), "seed": SEED}, open(SPLIT_PATH, "w"))

for name, idx in [("train", train_idx), ("cal", cal_idx), ("test", test_idx)]:
    print(name, real.loc[idx, "label"].value_counts().to_dict())
```

(`y[temp_idx]` works because `row_id` equals the row position.)

### E.3 Limitation to write in the report

There is no patient ID. We split by **row**. If the same patient appears twice, the test would be too easy. We found no duplicated rows, but we cannot prove each row is a different patient.

### E.4 Helper to load the split

```python
def get_parts(real):
    s = json.load(open(SPLIT_PATH))
    return (real.loc[s["train"]].copy(),
            real.loc[s["cal"]].copy(),
            real.loc[s["test"]].copy())
```

**Done when:** `split.json` is committed and all 3 people printed identical class counts.

---

# Part F. Phase 3: EDA, done perfectly (Day 1)

**RULE:** do EDA on the **training part only** (`train_df`). The only exception is the overall class count table. This way nothing you learn comes from the test set.

**What EDA is for:** to understand the data before modeling, find problems, and write observations you can show your doctor. Under **every** plot write 1 to 3 sentences: *what do I see, and what does it mean?*

### F.1 The EDA checklist (tick each one)

| # | Step | What to look for |
|---|---|---|
| 1 | Shape, dtypes, `head()` | Are numbers stored as numbers? Any strings? |
| 2 | Missing values | Which columns, how many, which class? |
| 3 | Duplicates | Exact duplicate rows, and duplicate CBC rows |
| 4 | Class balance | Counts and percentages of CML / MN / NEG |
| 5 | Summary statistics **per class** | Mean, median, min, max, percentiles |
| 6 | Distributions per class | Histograms with 3 overlaid classes |
| 7 | Box plots per class | Medians, spread, outliers |
| 8 | Outliers and impossible values | IQR rule, medical plausibility |
| 9 | Consistency checks | Do the numbers obey medical relationships? |
| 10 | Correlations | Overall and per class |
| 11 | How well each feature separates the classes | Single-feature AUROC, effect size |
| 12 | Age and gender by class | Are the classes different populations? |
| 13 | MN sub-category analysis | Which sub-types look like NEG? |
| 14 | 2-D map (PCA) | Do the classes form separate clouds? |
| 15 | Real versus synthetic | Do they look alike? |
| 16 | Write the findings | One page, plain language |

### F.2 Steps 1 to 4: first look

```python
train_df, cal_df, test_df = get_parts(real)

print(train_df.shape)
print(train_df.dtypes)
display(train_df.head())

# missing
miss = train_df[CBC11 + DEMOG].isna().sum()
print(miss[miss > 0])
print(train_df.groupby("label")["EOSINO%"].apply(lambda s: s.isna().mean()))

# duplicates
print("dup rows:", train_df.duplicated(subset=CBC11 + DEMOG).sum())

# class balance
vc = real["label"].value_counts()
print(pd.DataFrame({"n": vc, "pct": (vc / vc.sum() * 100).round(1)}))
```

*Why:* 55% negatives and 45% positives is **not** what a real hospital looks like. Write this down. It is why we later stress-test at 5%, 10%, 20% prevalence.

### F.3 Step 5: summary statistics per class

```python
num = CBC11 + ["Age"]
summary = train_df.groupby("label")[num].describe(percentiles=[.05, .5, .95]).T
summary.to_csv("results/tables/eda_summary_by_class.csv")
display(train_df.groupby("label")[num].median().round(1))
```

Make a **table of medians per class** for your report. Circle the features where the three classes are very different (for example WBC, LYMPH%).

### F.4 Steps 6 and 7: distributions and boxplots

```python
import matplotlib.pyplot as plt, seaborn as sns
palette = {"CML": "#d62728", "MN": "#1f77b4", "NEG": "#2ca02c"}

fig, axes = plt.subplots(3, 4, figsize=(18, 11))
for ax, c in zip(axes.ravel(), num):
    for lab in LABELS:
        sns.kdeplot(train_df.loc[train_df.label == lab, c].dropna(),
                    ax=ax, label=lab, color=palette[lab], fill=True, alpha=.25,
                    common_norm=False)
    ax.set_title(c)
    if c in ["WBC", "PLT"]:
        ax.set_xscale("log")              # heavy right tail: use log axis
axes[0, 0].legend()
plt.tight_layout(); plt.savefig("results/figures/eda_distributions.png", dpi=150)

fig, axes = plt.subplots(3, 4, figsize=(18, 11))
for ax, c in zip(axes.ravel(), num):
    sns.boxplot(data=train_df, x="label", y=c, order=LABELS,
                palette=palette, ax=ax, showfliers=True)
    if c in ["WBC", "PLT"]:
        ax.set_yscale("log")
plt.tight_layout(); plt.savefig("results/figures/eda_boxplots.png", dpi=150)
```

**How to read them:**
- **KDE (smooth histogram):** if the three coloured curves barely overlap, that feature separates the classes. Heavy overlap means it is weak alone.
- **Box plot:** the box is the middle 50% of patients; the line is the median; dots are unusual values.
- **Log axis:** WBC goes from 0.7 to 382. A log axis makes the plot readable.

### F.5 Steps 8 and 9: outliers and consistency checks

```python
def iqr_outliers(s):
    q1, q3 = s.quantile([.25, .75]); i = q3 - q1
    return ((s < q1 - 1.5 * i) | (s > q3 + 1.5 * i)).mean()

print(train_df.groupby("label")[num].agg(iqr_outliers).round(3))
```

**Do not delete outliers automatically.** A WBC of 300 is a real leukemia, not an error. Only remove a value if it is **medically impossible**. Check:

```python
d = train_df.copy()
d["Hct_over_Hgb"]   = d["Hct"] / d["Hgb"]                  # usually about 2.7 to 3.2
d["diff_sum"]       = d[["NEUTRO%", "LYMPH%", "MONO%", "EOSINO%"]].sum(axis=1)  # must be <= 100
d["RBC_est"]        = d["Hct"] * 10 / d["MCV"]             # about 2 to 7 (x10^12/L)
d["MCH_check"]      = d["Hgb"] * 10 / d["RBC_est"]         # should be close to MCH

print(d.groupby("label")[["Hct_over_Hgb", "diff_sum", "RBC_est"]].describe().T)
print("diff_sum > 100.5:", (d["diff_sum"] > 100.5).sum())
print("MCH vs MCH_check max gap:", (d["MCH"] - d["MCH_check"]).abs().max())
```

*What to look for:* if a class has a very different `Hct_over_Hgb` or `diff_sum`, the data may have been produced differently per sheet. Write it down. Note that the four differential percentages do **not** sum to 100 in every row (other cells such as bands and blasts are not stored), and in our inspection the sum is lower in the MN and CML sheets than in NEG.

### F.6 Step 10: correlations

```python
fig, axes = plt.subplots(1, 4, figsize=(26, 6))
for ax, (title, df) in zip(axes, [("All", train_df)] +
                           [(l, train_df[train_df.label == l]) for l in LABELS]):
    sns.heatmap(df[num].corr(method="spearman"), vmin=-1, vmax=1, cmap="coolwarm",
                center=0, ax=ax, annot=False, square=True)
    ax.set_title(title)
plt.tight_layout(); plt.savefig("results/figures/eda_corr.png", dpi=150)
```

*Why Spearman:* it ignores extreme values and curved relationships. Expect `Hgb`, `Hct` and `MCH`/`MCV` to correlate strongly, and `NEUTRO%` and `LYMPH%` to be negatively correlated. Highly correlated features are fine for trees, but they make Logistic Regression coefficients unstable (it is why we regularize).

### F.7 Step 11: which features separate the classes

```python
from sklearn.metrics import roc_auc_score
from scipy.stats import ks_2samp

pos = train_df[train_df.label != "NEG"]
neg = train_df[train_df.label == "NEG"]
rows = []
for c in num:
    x = train_df[c].fillna(train_df[c].median())
    a = roc_auc_score((train_df.label != "NEG").astype(int), x)
    ks = ks_2samp(pos[c].dropna(), neg[c].dropna()).statistic
    rows.append({"feature": c, "AUROC_pos_vs_neg": max(a, 1 - a),
                 "direction": "higher in positives" if a > .5 else "lower in positives",
                 "KS": ks})
sep = pd.DataFrame(rows).sort_values("AUROC_pos_vs_neg", ascending=False)
sep.to_csv("results/tables/eda_feature_separation.csv", index=False)
display(sep)
```

*How to read:* AUROC of 0.5 means useless alone, 1.0 means perfect. In our quick check the best single feature was `LYMPH%` (about 0.88), then `NEUTRO%` (0.77) and `RDW%` (0.76). **Yet all features together gave about 0.997.** That gap is the heart of the shortcut audit in Phase 4.

### F.8 Step 12: age and gender

```python
print(train_df.groupby("label")["Age"].describe().round(1))
print(pd.crosstab(train_df["label"], train_df["Gender"], normalize="index").round(3))
sns.boxplot(data=train_df, x="label", y="Age", order=LABELS, palette=palette)
```

In our inspection, NEG patients had more females (about 56%) and the MN class was older (median age 77, versus 65 for CML and 72 for NEG). If the classes differ in age and sex, a model could pick up demographics. This is why `Age`/`Gender` are **excluded** from the main model and only used in an ablation.

### F.9 Step 13: MN sub-category analysis

```python
mn = train_df[train_df.label == "MN"]
print(mn["subcat"].value_counts())
print(mn.groupby("subcat")[["WBC", "Hgb", "PLT", "LYMPH%", "NEUTRO%"]].median().round(1))
sns.boxplot(data=pd.concat([mn, train_df[train_df.label == "NEG"].assign(subcat="NEG")]),
            x="subcat", y="Hgb")
plt.xticks(rotation=30)
```

*Why:* sub-types such as **Clonal Hematopoiesis** probably look the most like NEG, so they are the ones most likely to be wrongly deferred. This prepares the error analysis in Phase 10.

### F.10 Step 14: 2-D map with PCA

```python
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer

X = SimpleImputer(strategy="median").fit_transform(train_df[CBC11])
X = StandardScaler().fit_transform(np.log1p(X.clip(min=0)))
Z = PCA(n_components=2, random_state=SEED).fit_transform(X)
plt.figure(figsize=(7, 6))
for lab in LABELS:
    m = (train_df.label == lab).values
    plt.scatter(Z[m, 0], Z[m, 1], s=6, alpha=.4, c=palette[lab], label=lab)
plt.legend(); plt.title("PCA of CBC11 (training set)")
plt.savefig("results/figures/eda_pca.png", dpi=150)
```

*How to read:* separate clouds mean the classes are easy to separate; overlapping clouds mean hard. Report the explained variance (`pca.explained_variance_ratio_`).

### F.11 Step 15: real versus synthetic

```python
syn = pd.read_csv("data/processed/synthetic_clean.csv")
real_pos = train_df[train_df.label != "NEG"]
cols = CBC11
cmp = pd.DataFrame({
    "real_positive_median": real_pos[cols].median(),
    "synthetic_median": syn[syn.label != "CML_FU"][cols].median(),
    "synthetic_FU_median": syn[syn.label == "CML_FU"][cols].median(),
})
display(cmp.round(1))
```

Plot KDEs of `real_pos` versus `syn` for each feature. **Do not** compare synthetic with the NEG class: synthetic has no negatives, so use real **positives** only.

### F.12 Step 16: write the findings (1 page)

Use this template in your notebook's last cell:

```
1. Class balance: ...
2. Missing data: ...
3. Which features differ most between classes: ...
4. Outliers / impossible values found: ...
5. Consistency checks (Hct/Hgb, differential sum, MCH): ...
6. Age and gender differences between classes: ...
7. Which MN sub-types look closest to NEG: ...
8. How different synthetic data are from real positives: ...
9. Three things that worry us about the data: ...
```

**Done when:** the 6 figures and 3 tables are saved in `results/` and the findings page is written.

---

# Part G. Phase 4: The "too good to be true" audit (Day 1 to 2)

**Why this is your main innovation:** referred patients (a doctor already suspects a problem) should be **hard** to separate using a blood count. We found they are almost perfectly separable. A good data scientist investigates instead of celebrating.

### G.1 Experiment G1: feature-group ablation

```python
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score

cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
y_bin = (train_df.label != "NEG").astype(int).values

groups = {
    "red cells":      ["Hgb", "Hct", "MCV", "MCH", "RDW%"],
    "platelets":      ["PLT"],
    "WBC":            ["WBC"],
    "differential %": ["NEUTRO%", "LYMPH%", "MONO%", "EOSINO%"],
}
def auc_of(cols):
    m = HistGradientBoostingClassifier(random_state=SEED)   # accepts NaN
    return cross_val_score(m, train_df[cols], y_bin, cv=cv, scoring="roc_auc").mean()

rows = [{"setting": "ALL 11", "AUROC": auc_of(CBC11)}]
for g, cols in groups.items():
    rows.append({"setting": f"ONLY {g}", "AUROC": auc_of(cols)})
    rows.append({"setting": f"WITHOUT {g}", "AUROC": auc_of([c for c in CBC11 if c not in cols])})
audit = pd.DataFrame(rows); display(audit.round(3))
audit.to_csv("results/tables/audit_group_ablation.csv", index=False)
```

*How to read:* if "WITHOUT differential %" still gives about 0.95, the separability is spread across all features, not just one shortcut column.

### G.2 Experiment G2: value ranges per class

```python
q = train_df.groupby("label")[CBC11].quantile([0, .05, .95, 1]).round(1)
display(q)
```

*What we saw:* CML values sit in narrow bands (for example `LYMPH%` only 4 to 13, `MONO%` only 1 to 8), which is unusually tight for real patients. Real clinical data are normally messier. Write this as an observation, not a proof of anything.

### G.3 Experiment G3: can a model tell real positives from synthetic positives?

```python
syn_main = syn[syn.label != "CML_FU"]
A = pd.concat([real_pos[CBC11], syn_main[CBC11]])
yA = [0] * len(real_pos) + [1] * len(syn_main)       # 1 = synthetic
m = HistGradientBoostingClassifier(random_state=SEED)
print("real vs synthetic AUROC:",
      cross_val_score(m, A, yA, cv=cv, scoring="roc_auc").mean().round(3))
```

*How to read:* 0.5 means the model cannot tell them apart (synthetic is realistic). Near 1.0 means they are clearly different, so adding synthetic data to training may teach the model "synthetic style = positive". This number goes in the report.

### G.4 Experiment G4: only the first sentences of the text (optional, advanced)

Only do this if you have time (Day 4 at the earliest). The raw text is forbidden, but its first sentences (before any sentence mentioning "Molecular", "mutation", "transcript", "BCR", "confirms") describe only the blood count and smear. Notes from our inspection:
- The CML text has a different template (it always mentions myelocytes, metamyelocytes, nRBCs and absolute basophil count), which the other classes almost never do. A model on text could learn the template.
- The dysplasia words in the text ("dysgranulopoiesis" etc.) appear **exactly** in the rows where the flow-cytometry `Dysplasia` column is filled. They must be masked.
- Because of these problems, treat text features as a **separate side experiment**, not part of the three-model comparison.

### G.5 What to write in the report

> "Using the blood count alone, a gradient boosting model separated positive from NEG patients with AUROC about X (Y without differential percentages). This is much higher than expected for patients that were already suspected of disease. We examined feature groups, value ranges, and a real-vs-synthetic test. Possible explanations are different referral populations per sheet, different data collection per sheet, or genuinely distinct disease signatures. We cannot separate these explanations with this dataset, so our results are probably optimistic compared with a real hospital."

**Done when:** `audit_group_ablation.csv` exists, G2 and G3 are done, and the paragraph above is filled with your real numbers.

---

# Part H. Phase 5: Feature engineering (Day 2)

**Goal:** create a few features that carry clinical meaning, then decide with data whether they help.

### H.1 The features

| Feature | Formula | Meaning |
|---|---|---|
| `ANC` | `WBC x NEUTRO% / 100` | Absolute neutrophil count |
| `ALC` | `WBC x LYMPH% / 100` | Absolute lymphocyte count |
| `AMC` | `WBC x MONO% / 100` | Absolute monocyte count |
| `AEC` | `WBC x EOSINO% / 100` | Absolute eosinophil count |
| `NLR` | `ANC / max(ALC, 0.01)` | Neutrophil-to-lymphocyte ratio |
| `RBC_est` | `Hct x 10 / MCV` | Estimated red cell count (10^12/L). It is a formula of Hct and MCV, not a measured value. |
| `Mentzer` | `MCV / RBC_est` | A classic red-cell shape index |
| `MCHC` | `Hgb / Hct x 100` | Hemoglobin concentration |
| `logWBC`, `logPLT` | `log(1 + x)` | Tames the huge right tail. Helps Logistic Regression and MLP. |
| `WBC_PLT_ratio` | `WBC / PLT` | A simple combined signal |

**Why absolute counts:** a doctor reads "how many neutrophils" not just "what percent". A 70% neutrophil share means something different at WBC 3 and WBC 80.

### H.2 Code (`src/features.py`)

```python
import numpy as np
from config import CBC11

ENG = ["ANC", "ALC", "AMC", "AEC", "NLR", "RBC_est", "Mentzer", "MCHC",
       "logWBC", "logPLT", "WBC_PLT_ratio"]

def add_features(df):
    d = df.copy()
    d["ANC"] = d["WBC"] * d["NEUTRO%"] / 100
    d["ALC"] = d["WBC"] * d["LYMPH%"] / 100
    d["AMC"] = d["WBC"] * d["MONO%"] / 100
    d["AEC"] = d["WBC"] * d["EOSINO%"] / 100
    d["NLR"] = d["ANC"] / d["ALC"].clip(lower=0.01)
    d["RBC_est"] = d["Hct"] * 10 / d["MCV"]
    d["Mentzer"] = d["MCV"] / d["RBC_est"]
    d["MCHC"] = d["Hgb"] / d["Hct"] * 100
    d["logWBC"] = np.log1p(d["WBC"])
    d["logPLT"] = np.log1p(d["PLT"])
    d["WBC_PLT_ratio"] = d["WBC"] / d["PLT"]
    return d

FS_RAW = CBC11
FS_ENG = CBC11 + ENG
```

**Is it leakage to compute these before the split?** No. They are row-by-row formulas with no fitting (no means, no scaling). Leakage only happens when a step **learns** something from the data.

### H.3 Decide with data which feature set to use

Pick **one** feature set for **all three models** (fair comparison). Decide on the **training set only**, using cross-validation:

```python
from sklearn.model_selection import StratifiedKFold, cross_val_score
from models import make_pipeline        # defined in Part I

Xtr_raw = add_features(train_df)[FS_RAW];  Xtr_eng = add_features(train_df)[FS_ENG]
ytr = train_df["label"].values
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)

for name in ["lr", "lgbm", "mlp"]:
    for fs, X in [("raw", Xtr_raw), ("eng", Xtr_eng)]:
        s = cross_val_score(make_pipeline(name), X, ytr, cv=cv, scoring="neg_log_loss")
        print(name, fs, round(-s.mean(), 4), "+/-", round(s.std(), 4))
```

Rule of thumb: choose `eng` if it lowers the log-loss for at least two of the three models by more than the standard deviation. Otherwise choose `raw` (simpler is better). **Save this table. It is your feature ablation.**

### H.4 Extra ablation: add Age and Gender (real only)

Repeat the comparison above with `DEMOG + FS_chosen`. Report: "adding age and sex changes log-loss from X to Y." Never use them in the main model, because the synthetic sheet does not have them.

**Done when:** `features.py` works, the ablation table is saved, and the team agreed on one feature set.

---

# Part I. Phase 6: Preprocessing pipeline (Day 2)

**RULE:** everything that learns from data (imputer, scaler, model, calibrator) lives **inside a scikit-learn Pipeline** that is fitted on training data only.

### I.1 What each step does and why

| Step | Used by | Why |
|---|---|---|
| Median imputer (`EOSINO%` and `AEC`, `NLR`... that depend on it) | LR, MLP | Fills the 101 (real) / 168 (synthetic) gaps with the training median. **Do not add a "was missing" flag:** all real gaps are in NEG, so the flag would reveal the class. |
| Standard scaler | LR, MLP | These models are sensitive to feature scale. |
| Nothing | LightGBM | Trees do not need scaling and handle missing values natively. |
| Gender encoding | only in the ablation | Male = 1, Female = 0 (done in Part D). |

### I.2 Missing values in synthetic rows

Same pipeline, same median (the median comes from the training data of that experiment).

### I.3 Do not do these

- Do **not** drop `EOSINO%` rows with missing values.
- Do **not** remove outliers.
- Do **not** fit a scaler on the full dataset "just to look at it".
- Do **not** oversample before cross-validation.

**Done when:** `make_pipeline` (Part J) builds all three pipelines and `cross_val_score` runs without errors.

---

# Part J. Phase 7: The three models (Day 3)

**RULES:** same features, same training data, same CV folds (`StratifiedKFold(5, shuffle=True, random_state=SEED)`), same tuning metric (**multiclass log-loss**) for all three models.

**Why log-loss?** We need **trustworthy probabilities** (`p_CML`, `p_MN`, `p_NEG`), not only correct labels. Log-loss punishes confident wrong probabilities.

### J.1 Pipelines and search spaces (`src/models.py`)

```python
import numpy as np
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, cross_val_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from config import SEED, LABELS

def make_pipeline(name):
    if name == "lr":
        return Pipeline([("imp", SimpleImputer(strategy="median")),
                         ("sc", StandardScaler()),
                         ("clf", LogisticRegression(max_iter=3000))])
    if name == "lgbm":
        return Pipeline([("clf", LGBMClassifier(objective="multiclass",
                                                random_state=SEED, verbose=-1))])
    if name == "mlp":
        return Pipeline([("imp", SimpleImputer(strategy="median")),
                         ("sc", StandardScaler()),
                         ("clf", MLPClassifier(early_stopping=True, max_iter=800,
                                               n_iter_no_change=15, random_state=SEED))])
    raise ValueError(name)

PARAMS = {
    "lr": {"clf__C": [0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30],
           "clf__class_weight": [None, "balanced"]},
    "lgbm": {"clf__n_estimators": [100, 200, 400],
             "clf__learning_rate": [0.02, 0.05, 0.1],
             "clf__num_leaves": [7, 15, 31],
             "clf__min_child_samples": [10, 20, 40],
             "clf__reg_lambda": [0, 1, 5],
             "clf__subsample": [0.7, 0.9, 1.0], "clf__subsample_freq": [1],
             "clf__colsample_bytree": [0.7, 1.0]},
    "mlp": {"clf__hidden_layer_sizes": [(32,), (64,), (64, 32), (128, 64), (64, 64, 32)],
            "clf__alpha": [1e-4, 1e-3, 1e-2, 1e-1],
            "clf__learning_rate_init": [1e-3, 3e-3, 1e-2],
            "clf__batch_size": [64, 128, 256]},
}

def tune(name, X, y, n_iter=25):
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    search = RandomizedSearchCV(make_pipeline(name), PARAMS[name], n_iter=n_iter,
                                scoring="neg_log_loss", cv=cv, random_state=SEED,
                                n_jobs=-1, refit=True)
    return search.fit(X, y)          # LR has only 16 combos: a warning is normal
```

If LightGBM will not install, use `HistGradientBoostingClassifier(random_state=SEED)` with parameters `learning_rate`, `max_leaf_nodes`, `max_iter`, `l2_regularization`. (SHAP does not support it, use permutation importance instead.)

### J.2 What each model is and what to tune

**Model 1. Logistic Regression** (multinomial). Draws straight boundaries between classes. It multiplies each (scaled) feature by a weight, adds them, and turns the result into 3 probabilities (softmax).
- `C`: inverse of regularization strength. Small `C` = strong penalty = simpler model. Large `C` = flexible.
- `class_weight="balanced"`: gives CML more importance. It distorts base rates, but calibration (Part K) repairs that.
- *Strength:* you can read the coefficients. *Weakness:* cannot learn curved relations unless features are engineered.

**Model 2. LightGBM** (gradient boosting). Builds many small decision trees one after another; each tree fixes the mistakes of the previous ones.
- `n_estimators` x `learning_rate`: more trees need a smaller step.
- `num_leaves`, `min_child_samples`: tree complexity. Small = safer against overfitting.
- `reg_lambda`: penalty on big leaf values.
- `subsample`, `colsample_bytree`: random subsets of rows/columns per tree (reduces overfitting).
- *Strength:* usually best on tables. *Weakness:* more settings, can overfit small classes like CML.

**Model 3. MLP** (neural network). Layers of "neurons" that combine features and apply non-linear functions.
- `hidden_layer_sizes`: e.g. `(64, 32)` = two hidden layers.
- `alpha`: L2 penalty (regularization).
- `early_stopping=True`: stops when an internal validation score stops improving (prevents overfitting).
- *Strength:* smooth non-linear decisions. *Weakness:* needs scaled inputs, sensitive to random seed. Run it with 3 seeds and report the spread if time allows.

### J.3 Overfitting check (do it for each model)

```python
best = search.best_estimator_
tr_ll = -cross_val_score(best, Xtr, ytr, cv=cv, scoring="neg_log_loss").mean()
print("CV log-loss:", tr_ll, "| best params:", search.best_params_)
print("CV log-loss from the search:", -search.best_score_)
```

If the log-loss on the training predictions is far below the CV value, the model is memorizing. Pick simpler settings.

### J.4 Imbalance (CML has about 146 training rows)

First try nothing special, plus `class_weight="balanced"` for LR (already in the grid) and `class_weight` for LightGBM if CML recall is poor. **Never oversample before cross-validation.** If you use oversampling, use `imblearn.pipeline.Pipeline` so it only touches the training folds. Report CML metrics separately either way.

**Done when:** each person has a tuned, saved model (`joblib.dump`) and a table of best parameters and CV log-loss.

---

# Part K. Phase 8: Calibration, safety threshold and the router (Day 3 to 4)

### K.1 Probability calibration

A model that says "70% positive" should be right about 70% of the time. We make sure by calibration, fitted **inside the training set** with cross-validation:

```python
def calibrate(best_pipe, X, y, method="sigmoid"):
    cal = CalibratedClassifierCV(best_pipe, method=method, cv=5)
    cal.fit(X, y)
    assert list(cal.classes_) == LABELS          # ["CML", "MN", "NEG"]
    return cal

# choose "sigmoid" or "isotonic" by CV log-loss on the training set
for m in ["sigmoid", "isotonic"]:
    s = cross_val_score(CalibratedClassifierCV(best, method=m, cv=3), Xtr, ytr,
                        cv=cv, scoring="neg_log_loss")
    print(m, -s.mean())
```

*Sigmoid* is safer with few samples (CML). *Isotonic* is more flexible with many samples. Choose by data, and use the same rule for all three models.

Check the result with a **reliability curve** (on the calibration set, for display only):

```python
from sklearn.calibration import calibration_curve
P = cal.predict_proba(Xcal)
frac, mean_pred = calibration_curve((ycal != "NEG").astype(int), 1 - P[:, 2], n_bins=10)
```

The closer the curve is to the diagonal, the better.

### K.2 The score and the safety threshold

For every patient the model outputs `P = [p_CML, p_MN, p_NEG]` (in this order).

> **Score `s = p_CML + p_MN = 1 - p_NEG`** (the model's belief that there is any neoplasm)

**Conformal threshold (the safety guarantee).** Take the scores of the **real positive** patients in the **calibration set**. Choose a target `alpha` (0.05 for "95% sensitivity", 0.01 for "99%"). Sort the `n` scores from low to high. Let `k = floor(alpha x (n + 1))`. The threshold `t` is the `k`-th lowest score.

```python
# src/conformal.py
import numpy as np

def conformal_threshold(pos_scores, alpha):
    s = np.sort(np.asarray(pos_scores))
    n = len(s)
    k = int(np.floor(alpha * (n + 1)))
    if k < 1:
        return None                 # not enough positives: NEVER defer
    return float(s[k - 1])
```

**A patient may be deferred only if `s < t`.**

**Worked example.** `n = 962` calibration positives, `alpha = 0.05` gives `k = floor(0.05 x 963) = 48`, so `t` is the 48th lowest positive score. A new true positive falls below `t` with probability about `48/963 = 5%`. So about 95% of true positives are **not** deferred.

**What the guarantee means, and what it does not:**
- It holds **on average**, if a new patient comes from the same kind of population as the calibration set.
- It does **not** hold per patient, in another hospital, or for each class separately.
- It always uses the **real** calibration positives. Never include synthetic rows.
- It does **not** depend on how common the disease is (it uses the ranking of positives only).
- You must **check** it on the test set (achieved sensitivity with a confidence interval).

### K.3 Per-class safety (your extra innovation)

The overall guarantee mixes CML and MN. With 4,567 MN and only 243 CML, CML could be deferred far more often than 5% and the pooled guarantee would still hold. Two things to do:

1. **Always report sensitivity per class on the test set** (see Part M).
2. **Optional stricter rule.** Add a CML-specific threshold on `p_CML` among the CML calibration patients (about 49 of them):

```python
def conformal_rule(P_cal, y_cal, alpha, alpha_cml=0.05):
    s_cal = 1 - P_cal[:, 2]
    t = conformal_threshold(s_cal[y_cal != "NEG"], alpha)
    t_cml = conformal_threshold(P_cal[y_cal == "CML", 0], alpha_cml)   # about 49 values
    return t, t_cml

def can_defer(P, t, t_cml=None):
    s = 1 - P[:, 2]
    if t is None:
        return np.zeros(len(P), dtype=bool)
    ok = s < t
    if t_cml is not None:
        ok &= P[:, 0] < t_cml            # a likely-CML patient is never deferred
    return ok
```

Because deferral needs **both** conditions, the CML deferral rate is at most about `alpha_cml`, and the overall rate is at most about `alpha`. A **99% CML-specific guarantee is impossible** with about 49 CML calibration patients (`k = floor(0.01 x 50) = 0`, so the function returns `None`). Say so in the report. Compare "pooled rule" versus "pooled + CML rule" on the test set.

### K.4 The cost rule and the router (`src/router.py`)

**Placeholders (ASSUMPTION, never presented as facts):**

| Symbol | Meaning | Placeholder |
|---|---|---|
| `C_ngs` | Cost of one NGS send-out | 1,000 USD (a US list price we saw was 2,870 USD for a 50-gene panel, only for scale) |
| `C_pcr` | Cost of one local BCR-ABL1 PCR | 100 USD |
| `C_miss` | Loss for a positive patient that was deferred | 5x, 20x, 50x, 100x `C_ngs` (a parameter you vary, not a price on a life) |
| `FX` | EGP per USD | 30, 50, and a stress value such as 60 |
| `p` | Assumed share of positives in a real queue | 5%, 10%, 20% |

**Prior shift.** The dataset has about 45% positives, but a real queue may have far fewer. Adjust the probabilities for the **cost** step only:

```python
import numpy as np
from config import LABELS

def class_shares(y):
    return np.array([(y == c).mean() for c in LABELS])         # order CML, MN, NEG

def assumed_shares(p_pos, cml_fraction_of_pos=243/4810):
    return np.array([p_pos * cml_fraction_of_pos,
                     p_pos * (1 - cml_fraction_of_pos),
                     1 - p_pos])

def prior_shift(P, pi_train, pi_new):
    Q = P * (np.asarray(pi_new) / np.asarray(pi_train))
    return Q / Q.sum(axis=1, keepdims=True)

def route(P, t, t_cml, C_ngs, C_pcr, C_miss, pi_train, pi_new):
    """Returns array of 'A' (full NGS), 'B' (PCR first), 'C' (defer)."""
    Q = prior_shift(P, pi_train, pi_new)
    s_adj = 1 - Q[:, 2]                                  # adjusted score: cost checks only
    cost_pcr_first = C_pcr + (1 - Q[:, 0]) * C_ngs
    c_best = np.minimum(C_ngs, cost_pcr_first)           # cheaper of A and B
    safety_ok = can_defer(P, t, t_cml)                   # UNADJUSTED scores
    cost_ok = s_adj * C_miss < c_best
    defer = safety_ok & cost_ok
    pcr_first = Q[:, 0] > C_pcr / C_ngs
    return np.where(defer, "C", np.where(pcr_first, "B", "A"))
```

**Two score scales (very important).** The **safety** check uses the **unadjusted** score because `t` was computed on that scale. The **cost** check uses the **adjusted** score. A patient is deferred only if **both** pass. Never mix them.

**Budget per 1,000 referred patients:**

```python
def budget(y_test, path, pi_new, C_ngs, C_pcr, n=1000):
    mix = {"A": 0.0, "B": 0.0, "C": 0.0}
    cost = 0.0
    missed = 0.0
    for c, pi in zip(LABELS, pi_new):
        m = (y_test == c)
        r = {k: float((path[m] == k).mean()) for k in "ABC"}   # rates inside class c
        for k in "ABC":
            mix[k] += pi * r[k]
        cost += pi * (r["A"] * C_ngs + r["B"] * (C_pcr + (0 if c == "CML" else C_ngs)))
        if c != "NEG":
            missed += pi * r["C"]
    saving = n * (C_ngs - cost)
    return {"share_A": mix["A"], "share_B": mix["B"], "share_C": mix["C"],
            "test_cost_per_1000": n * cost,
            "saving_per_1000": saving,
            "missed_per_1000": n * missed,
            "break_even_C_miss": saving / (n * missed) if missed > 0 else np.inf}
```

*Notes:* (1) a CML patient who goes to PCR first pays only `C_pcr` (if PCR is positive there is no NGS, an assumption). (2) Deferred patients pay nothing. (3) **The saving never includes `C_miss`, so always show `missed_per_1000` next to it.** (4) `break_even_C_miss` = saving divided by missed cases: the loss per missed case at which the saving disappears.

**Currency stress test:** `Saving_EGP = Saving_USD x FX`. If the dollar price is fixed, going from FX 30 to 50 multiplies the pound value by 50/30 = 1.67. Plot saving versus FX for FX from 30 to 60.

**Done when:** for one model you can print `budget(...)` for FX = 30, 50, 60 and prevalence = 5%, 10%, 20%.

---

# Part L. Phase 9: The four experiments (Day 3 to 4)

You use the **whole dataset** (all 14,441 rows) through four experiments. Calibration and test are **always real-only**.

| Exp | Training data | Calibration + test | What it answers |
|---|---|---|---|
| **E1 (main)** | Real training part | Real | The honest main result |
| **E2 (augmentation)** | Real training part **+ synthetic** (`MN` and `CML` labels, 2,999 rows; CML Follow-up excluded) | Real | Does synthetic data help? Compare with E1. |
| **E3 (realism test)** | Real **NEG** from the training part **+ synthetic positives** (no real positives) | Real | Do synthetic positives teach the model what **real** positives look like? |
| **E4 (stress test)** | The three E1 models, no retraining | The **648 synthetic CML Follow-up rows** | How many treated CML patients would each model wrongly defer? |

All three models run on E1, E2 and E3 (9 runs). E4 reuses the three E1 models (3 evaluations).

**Why E3 is built like this:** the synthetic sheet has **no negatives**, so a model cannot be trained on synthetic data alone. E3 keeps the real negatives and replaces **all** real positives with synthetic ones. If performance on real positives collapses, the synthetic positives are not realistic. (The conformal rule stays valid in E3 because it is computed on real calibration positives; what changes is how many tests can be deferred.)

**Features in E1 to E4:** the feature set chosen in Part H, built only from `CBC11` (synthetic has no Age or Gender).

**Imports used by the code below:** `conformal.py` contains `conformal_threshold`, `conformal_rule` and `can_defer` (Part K). `router.py` starts with `from conformal import can_defer`.

### L.1 The experiment runner (`src/run.py`)

```python
import json, joblib
import numpy as np, pandas as pd
from config import *
from models import tune, calibrate
from conformal import conformal_rule
from router import class_shares
from features import add_features

CAL_METHOD = "sigmoid"        # or "isotonic": the one you picked in Part K, same for all models

def run_experiment(exp, name, Xtr, ytr, Xcal, ycal, Xte, yte, feature_cols):
    search = tune(name, Xtr[feature_cols], ytr)
    model = calibrate(search.best_estimator_, Xtr[feature_cols], ytr, CAL_METHOD)

    P_cal = model.predict_proba(Xcal[feature_cols])
    P_te  = model.predict_proba(Xte[feature_cols])

    thr = {}
    for key, a in ALPHAS.items():                 # "95" -> 0.05, "99" -> 0.01
        t, t_cml = conformal_rule(P_cal, ycal, a)
        thr[key] = {"t": t, "t_cml": t_cml}

    tag = f"{exp}_{name}"
    joblib.dump(model, f"results/models/{tag}.joblib")
    np.save(f"results/predictions/{tag}_P_test.npy", P_te)
    np.save(f"results/predictions/{tag}_P_cal.npy", P_cal)
    np.save("results/predictions/y_test.npy", yte)
    np.save("results/predictions/y_cal.npy", ycal)
    info = {"exp": exp, "model": name, "best_params": {k: str(v) for k, v in search.best_params_.items()},
            "cv_logloss": float(-search.best_score_),
            "pi_train": class_shares(ytr).tolist(), "thr": thr}
    json.dump(info, open(f"results/predictions/{tag}_info.json", "w"), indent=2)
    return model, info
```

### L.2 E1: real only

```python
train_df, cal_df, test_df = get_parts(real)
F = add_features(train_df), add_features(cal_df), add_features(test_df)
for name in ["lr", "lgbm", "mlp"]:                    # each person runs their own model
    run_experiment("E1", name, F[0], train_df.label.values,
                   F[1], cal_df.label.values, F[2], test_df.label.values, FS)
```

(`FS` is `FS_RAW` or `FS_ENG`, both built only from CBC11 columns, as decided in Part H.)

### L.3 E2: real + synthetic training

```python
syn = pd.read_csv("data/processed/synthetic_clean.csv")
syn_main = syn[syn.label != "CML_FU"]                 # 2,999 rows
Xtr2 = pd.concat([add_features(train_df)[FS], add_features(syn_main)[FS]], ignore_index=True)
ytr2 = np.concatenate([train_df.label.values, syn_main.label.values])
# calibration and test stay REAL (F[1], F[2])
run_experiment("E2", name, Xtr2, ytr2, F[1], cal_df.label.values,
               F[2], test_df.label.values, FS)
```

Note the training prior changes (more positives). `class_shares(ytr2)` is computed from the **actual** training labels, so the prior-shift step stays correct.

### L.4 E3: synthetic positives + real negatives

```python
neg_tr = train_df[train_df.label == "NEG"]
Xtr3 = pd.concat([add_features(neg_tr)[FS], add_features(syn_main)[FS]], ignore_index=True)
ytr3 = np.concatenate([neg_tr.label.values, syn_main.label.values])
run_experiment("E3", name, Xtr3, ytr3, F[1], cal_df.label.values,
               F[2], test_df.label.values, FS)
```

Expect worse results. That is the finding: it measures how much **real** structure the synthetic positives contain.

### L.5 E4: CML Follow-up stress test (no retraining)

```python
fu = syn[syn.label == "CML_FU"]                       # 648 rows (treated, simulated)
rows = []
for name in ["lr", "lgbm", "mlp"]:
    model = joblib.load(f"results/models/E1_{name}.joblib")
    info = json.load(open(f"results/predictions/E1_{name}_info.json"))
    P = model.predict_proba(add_features(fu)[FS])
    for key in ["95", "99"]:
        t, t_cml = info["thr"][key]["t"], info["thr"][key]["t_cml"]
        d = can_defer(P, t, t_cml)
        rows.append({"model": name, "target": key,
                     "deferred_share": d.mean(),
                     "predicted_NEG_share": (P.argmax(1) == 2).mean(),
                     "mean_p_CML": P[:, 0].mean()})
display(pd.DataFrame(rows).round(3))
```

*Reading it:* treated CML patients often have a normal-looking blood count (the median WBC of these rows is about 4). If a model **defers** many of them, it is dangerous in a real setting, because those patients still carry the disease. These rows are **simulated** and **not** referred-for-diagnosis patients, so report E4 as an **exploratory stress test**, not as a result about real patients.

### L.6 Optional: split-stability check (do it last)

Repeat E1 with 5 different `random_state` values for the split (for example 1 to 5). Report the mean and standard deviation of deferral share and achieved sensitivity. **Purpose:** show the result is not an accident of one split. **Never** use it to pick the best split.

**Done when:** `results/predictions/` contains `*_P_test.npy` and `*_info.json` for all 9 runs, plus the E4 table.

---

# Part M. Phase 10: Evaluation and the comparison (Day 4)

**RULE:** this is the only moment the test set is used. Use the saved `P_test` arrays, and do not retrain afterwards. If you change anything, you must say so in the report.

### M.1 Metric functions (`src/evaluate.py`)

```python
import numpy as np
from sklearn.metrics import roc_auc_score, roc_curve, log_loss, brier_score_loss
from config import *
from conformal import can_defer

def spec_at_sens(y_bin, s, target):
    """Best specificity when at least `target` of positives are kept (ROC based)."""
    fpr, tpr, _ = roc_curve(y_bin, s)
    return 1 - fpr[np.argmax(tpr >= target)]

def eval_deferral(P, y, t, t_cml=None):
    defer = can_defer(P, t, t_cml)
    pos = (y != "NEG")
    out = {
        "deferred_share": defer.mean(),
        "sens_overall": 1 - defer[pos].mean(),                 # positives NOT deferred
        "spec": defer[~pos].mean(),                            # negatives deferred
        "sens_CML": 1 - defer[y == "CML"].mean(),
        "sens_MN": 1 - defer[y == "MN"].mean(),
    }
    return out

def stratified_bootstrap(y, fn, B=1000, seed=SEED):
    """Resample inside each class so small classes (CML) keep their size."""
    rng = np.random.default_rng(seed)
    idx_by_class = {c: np.where(y == c)[0] for c in np.unique(y)}
    vals = []
    for _ in range(B):
        idx = np.concatenate([rng.choice(v, len(v), replace=True) for v in idx_by_class.values()])
        vals.append(fn(idx))
    return np.nanpercentile(vals, [2.5, 97.5])
```

**Using the bootstrap:** the function `fn` takes the resampled indices and returns one number, for example

```python
ci = stratified_bootstrap(y_test, lambda i: eval_deferral(P_test[i], y_test[i], t, t_cml)["sens_overall"])
```

Caveat to write in the report: the threshold `t` is held fixed, so the CI reflects uncertainty from the **test sample** only, not from the calibration sample.

### M.2 The metrics to report (per model x experiment)

| Metric | What it tells you | Needs CI |
|---|---|---|
| AUROC (positive vs NEG, score `s`) | Ranking quality | Yes |
| Specificity at 95% and 99% sensitivity (`spec_at_sens`) | Descriptive best case on the ROC curve | Yes |
| **Achieved sensitivity at the conformal threshold**, overall, CML, MN | Did the safety guarantee hold on the test set? | **Yes** |
| **Deferred share** at 95% and 99% | How many tests are saved | Yes |
| Missed cases per 1,000 at prevalence 5%, 10%, 20% | `1000 x p x (1 - sens)` | derived |
| Multiclass log-loss, Brier score | Probability quality | optional |
| Calibration curve | Honest probabilities? | plot |
| Budget table: saving at FX = 30, 50, 60 | Cost view | derived |
| Confusion matrix (arg-max class) | Which classes get confused | plot |
| Per-sub-type deferral rate (error analysis) | Which diseases get missed | plot |

**Prevalence-dependent formulas** (use the test `sens` and `spec`, assume they do not change with prevalence, which is a strong assumption, write it down):

```python
def at_prevalence(sens, spec, p):
    deferred = spec * (1 - p) + (1 - sens) * p
    missed_per_1000 = 1000 * p * (1 - sens)
    npv = spec * (1 - p) / (spec * (1 - p) + (1 - sens) * p)
    return {"deferred_share": deferred, "missed_per_1000": missed_per_1000, "NPV": npv}
```

### M.3 Build the master comparison table

```python
rows = []
for exp in ["E1", "E2", "E3"]:
    for name in ["lr", "lgbm", "mlp"]:
        P = np.load(f"results/predictions/{exp}_{name}_P_test.npy")
        info = json.load(open(f"results/predictions/{exp}_{name}_info.json"))
        y = np.load("results/predictions/y_test.npy", allow_pickle=True)
        s = 1 - P[:, 2]; yb = (y != "NEG").astype(int)
        row = {"exp": exp, "model": name, "AUROC": roc_auc_score(yb, s),
               "spec@95sens": spec_at_sens(yb, s, .95), "spec@99sens": spec_at_sens(yb, s, .99),
               "logloss": log_loss(y, P, labels=LABELS)}
        for key in ["95", "99"]:
            t, t_cml = info["thr"][key]["t"], info["thr"][key]["t_cml"]
            e = eval_deferral(P, y, t, t_cml)
            row.update({f"{key}_deferred": e["deferred_share"], f"{key}_sensAll": e["sens_overall"],
                        f"{key}_sensCML": e["sens_CML"], f"{key}_sensMN": e["sens_MN"]})
        rows.append(row)
master = pd.DataFrame(rows); master.to_csv("results/tables/comparison_master.csv", index=False)
```

Add CIs afterwards for the headline columns. Make the 3 x 3 summary for the slide (rows = models, columns = E1, E2, E3) for **one** headline number, for example "deferred share at the 95% guarantee".

### M.4 Who "wins"? Use a fixed decision rule (write it **before** you look)

1. **Primary:** highest deferred share at the 95% guarantee in **E1**, **provided** the achieved sensitivity CI includes 0.95 or is above it.
2. **Safety check:** CML sensitivity not clearly below the target (report the CI; it will be wide).
3. **Probability quality:** log-loss and calibration curve.
4. **Tie-breaker:** simpler model.

**Test whether differences are real** with a paired bootstrap (same resampled patients for both models):

```python
def paired_diff(y, fnA, fnB, B=1000, seed=SEED):
    rng = np.random.default_rng(seed)
    idx_by_class = {c: np.where(y == c)[0] for c in np.unique(y)}
    d = []
    for _ in range(B):
        idx = np.concatenate([rng.choice(v, len(v), replace=True) for v in idx_by_class.values()])
        d.append(fnA(idx) - fnB(idx))
    return np.percentile(d, [2.5, 97.5])      # if the interval contains 0: no clear difference
```

**If the CI contains 0, say "no clear difference".** That is a valid scientific result.

### M.5 Baselines (to beat)

```python
# 1) NGS for everyone: deferred share = 0, missed = 0 (the reference)
# 2) Random deferral at the same share as the model
rng = np.random.default_rng(SEED)
k = int(round(share * len(y)))      # share = the model's deferred share
rand_defer = np.zeros(len(y), bool); rand_defer[rng.choice(len(y), k, replace=False)] = True
# 3) Clinician-style rule (ASSUMPTION: adult normal ranges, justify them with a reference)
normal = (test_df.WBC.between(4, 11)) & (test_df.PLT.between(150, 450)) & \
         (test_df.Hgb >= np.where(test_df.Gender == 1, 13.0, 12.0))
rule_defer = normal.values
# 4) Simple CML rule (ASSUMPTION): WBC > 20 and EOSINO% > 3  -> "PCR first"
cml_rule = ((test_df.WBC > 20) & (test_df["EOSINO%"] > 3)).values
```

**Fair comparison for the deferral claim:** compute the rule's sensitivity and specificity, then read the model's specificity **at the same sensitivity** with `spec_at_sens(yb, s, rule_sens)`. If the model cannot beat the simple rule, there is no contribution, and that is the honest result. For the CML rule compare precision and recall with the model's `p_CML > C_pcr / C_ngs`.

### M.6 Explainability

For each model, use **permutation importance** on the calibration set (it works for any model, so it is fair):

```python
from sklearn.inspection import permutation_importance
r = permutation_importance(model, Xcal[FS], ycal, scoring="neg_log_loss",
                           n_repeats=10, random_state=SEED, n_jobs=-1)
imp = pd.Series(r.importances_mean, index=FS).sort_values(ascending=False)
```

Plus model-specific views:
- **Logistic Regression:** the scaled coefficients per class (`pipeline.named_steps["clf"].coef_`, shape 3 x features). Positive coefficient = pushes toward that class.
- **LightGBM:** SHAP on the **uncalibrated** best model.

```python
import shap
lgb = search.best_estimator_.named_steps["clf"]
sample = Xcal[FS].sample(800, random_state=SEED)
sv = shap.TreeExplainer(lgb).shap_values(sample)
sv_NEG = sv[2] if isinstance(sv, list) else sv[:, :, 2]     # class order CML, MN, NEG
shap.summary_plot(sv_NEG, sample, show=False)
```

- **MLP:** permutation importance only.

Compare: do the three models rely on the same features? (For example `LYMPH%`, `NEUTRO%`, `RDW%`, `WBC`.) Agreement makes the story strong.

### M.7 Error analysis by disease sub-type

```python
d = test_df[test_df.label != "NEG"].copy()
defer = can_defer(P_test, t, t_cml)[(y_test != "NEG")]
d["deferred"] = defer
tab = d.groupby("subcat")["deferred"].agg(["mean", "sum", "count"]).rename(
    columns={"mean": "deferral_rate", "sum": "n_missed", "count": "n"})
display(tab.sort_values("deferral_rate", ascending=False))
```

*Expect:* Clonal Hematopoiesis and some MDS cases to be deferred more. Small groups (about 39 Clonal Hematopoiesis patients in the test set) have very wide uncertainty: say so. Also look at **which features** the missed patients have (median WBC, Hgb) compared with the caught ones. This is your "why do we miss them?" slide.

### M.8 Figures to produce (all saved to `results/figures/`)

1. ROC curves of the 3 models (E1), with the 95% and 99% sensitivity lines.
2. Calibration (reliability) curves for the 3 models.
3. Bar chart: deferred share at 95% and 99% per model, with CIs.
4. Bar chart: sensitivity per class (CML, MN) per model with CIs and a horizontal line at the target.
5. 3 x 3 heatmap (model x experiment) of deferred share.
6. Missed cases per 1,000 vs prevalence (5%, 10%, 20%) per model.
7. Saving (USD and EGP) vs FX (30 to 60) per model, drawn **next to** missed cases per 1,000.
8. Permutation importance (3 side-by-side bars) and the SHAP plot.
9. Error analysis: deferral rate per sub-type.
10. E4: deferred share of CML Follow-up per model.

**Done when:** `comparison_master.csv`, the paired differences, the baseline table and the 10 figures exist, and you wrote the decision rule's outcome.

---

# Part N. Phase 11: The Streamlit simulator (Day 5)

**Purpose:** a lab owner or your doctor can move sliders and instantly see how many tests are deferred, the saving, and the missed cases.

### N.1 Inputs and outputs

| Inputs (sidebar) | Outputs |
|---|---|
| Model (LR / LightGBM / MLP) | Pathway mix A / B / C (%) |
| Safety target (95% or 99%) | Realized test cost per 1,000 patients (USD and EGP) |
| Assumed prevalence of positives | Saving versus "NGS for everyone" |
| `C_ngs`, `C_pcr` (placeholders, labelled) | **Missed cases per 1,000** (always next to the saving) |
| `C_miss` as a multiple of `C_ngs` | Break-even `C_miss` |
| `FX` slider (30 to 60) | Chart: saving vs FX |
| Optional: CML-specific rule on/off | Achieved sensitivity (overall and CML) on the test set |

### N.2 Skeleton (`app/streamlit_app.py`)

```python
import sys, json
sys.path.insert(0, "src")
import numpy as np, pandas as pd, streamlit as st
import plotly.express as px
from router import route, budget, assumed_shares
from evaluate import eval_deferral

st.title("Cost-Safe Test Router (research simulation)")
st.warning("Research prototype. Prices are PLACEHOLDERS. Not a clinical tool: "
           "deferring a test is always a doctor's decision.")

name   = st.sidebar.selectbox("Model", ["lr", "lgbm", "mlp"])
target = st.sidebar.radio("Safety target (sensitivity)", ["95", "99"])
p_pos  = st.sidebar.slider("Assumed share of positives", 0.02, 0.50, 0.10, 0.01)
C_ngs  = st.sidebar.number_input("NGS price, USD (placeholder)", 100, 10000, 1000)
C_pcr  = st.sidebar.number_input("PCR price, USD (placeholder)", 10, 2000, 100)
mult   = st.sidebar.select_slider("C_miss as multiple of NGS price", [5, 20, 50, 100], value=20)
fx     = st.sidebar.slider("EGP per USD", 30, 60, 50)
use_cml = st.sidebar.checkbox("Add CML-specific rule", value=True)

P    = np.load(f"results/predictions/E1_{name}_P_test.npy")
y    = np.load("results/predictions/y_test.npy", allow_pickle=True)
info = json.load(open(f"results/predictions/E1_{name}_info.json"))
t, t_cml = info["thr"][target]["t"], info["thr"][target]["t_cml"]
if not use_cml:
    t_cml = None

pi_train, pi_new = np.array(info["pi_train"]), assumed_shares(p_pos)
path = route(P, t, t_cml, C_ngs, C_pcr, mult * C_ngs, pi_train, pi_new)
b = budget(y, path, pi_new, C_ngs, C_pcr)

c1, c2, c3 = st.columns(3)
c1.metric("Deferred share", f"{b['share_C']:.1%}")
c2.metric("Saving per 1,000 (EGP)", f"{b['saving_per_1000'] * fx:,.0f}")
c3.metric("Missed cases per 1,000", f"{b['missed_per_1000']:.1f}")
st.write({"NGS (A)": f"{b['share_A']:.1%}", "PCR first (B)": f"{b['share_B']:.1%}",
          "Defer (C)": f"{b['share_C']:.1%}"})

e = eval_deferral(P, y, t, t_cml)
st.write(f"Achieved sensitivity on the test set: overall {e['sens_overall']:.3f}, "
         f"CML {e['sens_CML']:.3f} (CML has only about 48 test patients: wide uncertainty).")

fx_range = np.arange(30, 61, 5)
fig = px.line(x=fx_range, y=b["saving_per_1000"] * fx_range,
              labels={"x": "EGP per USD", "y": "Saving per 1,000 patients (EGP)"})
st.plotly_chart(fig)
```

Run it with `streamlit run app/streamlit_app.py`. If `t` is `None` (not enough calibration positives) the app must show "no deferral allowed" instead of crashing: test it with the 99% target and the CML rule.

**Done when:** the app runs on a laptop, every slider changes the numbers, and missed cases are visible next to the saving.

---

# Part O. Report and presentation (Day 5)

### O.1 Report structure

| Section | Content | Length |
|---|---|---|
| Title + abstract | Question, data, 3 models, safety rule, headline result, main limitation | 150 to 200 words |
| 1. Introduction | The cost of molecular tests, why a router, the research question | 1 page |
| 2. Dataset | The 4 sheets, the label design, what was excluded and why (Part C), the limitations (no patient ID, noisy NEG, no dates) | 1 to 2 pages |
| 3. Data analysis | EDA highlights, the "too good to be true" audit (Part G) | 2 pages |
| 4. Methods | Split, features, the 3 models, calibration, conformal threshold, router, the cost rule, experiments E1 to E4 | 2 to 3 pages |
| 5. Results | Master table, 3 x 3 table, figures 1 to 10, baselines, per-class sensitivity, error analysis, E4 | 3 to 4 pages |
| 6. Discussion | Which model wins and why, what synthetic data did, what the audit means, cost view with FX | 1 page |
| 7. Limitations | See O.3 | 1 page |
| 8. Conclusion | 5 sentences | short |
| References | See O.5 | |

### O.2 Sentences you can adapt (fill in your own numbers)

**Problem:**
> "Molecular tests for blood cancers are costly. For the patients in our dataset (10,794 real reports), the molecular studies were performed in the USA and Europe, and 55% were negative. We do not know how many patients nationwide are tested abroad or what each test costs in Egypt, so we build a simulator that estimates the cost and missed-case trade-off under stated assumptions."

**Result:**
> "At a guaranteed sensitivity of 95%, model X deferred Y% of tests (95% CI ...) with Z missed cases per 1,000 patients at an assumed prevalence of 10%. The achieved sensitivity on the test set was ... overall and ... for CML (n = ...). The difference to the second-best model was / was not clear (paired bootstrap CI ...)."

**Honesty:**
> "Because the classes were unusually separable using blood counts alone (AUROC about ...), our results are probably more optimistic than in a real hospital."

### O.3 Limitations (copy and keep all of them)

1. All patients were already referred for testing. No claim for routine screening.
2. No patient ID: split by row; duplicates cannot be fully excluded.
3. No dates or turnaround time: time savings cannot be measured.
4. NGS-negative includes inconclusive cases ("negative" does not prove "no disease"). Benign and inconclusive cannot be separated.
5. The positive share (about 45%) is far above a real queue; we re-evaluated at 5%, 10%, 20%, assuming sensitivity and specificity stay the same.
6. The classes are unusually separable. The cause cannot be established with this dataset.
7. CML has only 243 real cases (about 48 in the test set): wide confidence intervals; a 99% CML-specific guarantee is impossible.
8. The conformal guarantee is an average guarantee that assumes new patients look like the calibration patients. It is untested on another hospital.
9. Synthetic data are simulated; E2 to E4 are experiments on them and not evidence about real patients.
10. Prices, `C_miss`, the stress exchange rate and the CML share are assumptions.
11. Research prototype, not a medical device.

### O.4 Slides (about 12 slides, 10 to 12 minutes)

| # | Slide | Message |
|---|---|---|
| 1 | Title | Question + team |
| 2 | The problem | Costly tests, devaluation, 55% negatives in the dataset |
| 3 | The idea | The router: A / B / C pathways, what it does and does not do |
| 4 | The data | 4 sheets, what we used, what we excluded and why |
| 5 | EDA highlights | 2 or 3 figures |
| 6 | The audit | "Too good to be true": AUROC story |
| 7 | Method | Pipeline diagram: split, features, models, calibration, conformal |
| 8 | The safety rule | How the threshold works, in one picture |
| 9 | Results: the 3 models | Master table, deferred share and missed cases with CIs |
| 10 | Experiments E2 to E4 | Synthetic data: helped, hurt, or neither |
| 11 | Cost view and the app | Saving vs FX next to missed cases; a 20-second demo |
| 12 | Limitations and next steps | Honest list; what real data we would need (volumes, prices, a pilot) |

### O.5 References

- Elsafty A, et al. "14,441 Genomics-Based Validated Automated Comprehensive Clinicopathologic Correlations for Myeloid Neoplasms." *Scientific Data* 2025. https://doi.org/10.1038/s41597-025-06284-y
- Angelopoulos AN, Bates S. "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification." https://arxiv.org/abs/2107.07511 (**read before implementing the threshold**)
- Angelopoulos AN, et al. "Conformal Risk Control." https://arxiv.org/abs/2208.02814
- Ke G, et al. "LightGBM: A Highly Efficient Gradient Boosting Decision Tree." NeurIPS 2017.
- Lundberg SM, Lee S-I. "A Unified Approach to Interpreting Model Predictions." NeurIPS 2017 (SHAP).
- Pedregosa F, et al. "Scikit-learn: Machine Learning in Python." JMLR 2011.
- For the context and sources on devaluation and out-of-pocket spending, use the sources in your project brief (revision 3.1, Section 11), and **open each link and read it before citing**.

### O.6 Questions your doctor may ask, and honest answers

| Question | Answer |
|---|---|
| "Which model is best?" | Quote your decision rule (M.4) and the paired CI. If there is no clear difference, say so. |
| "Why not just use accuracy?" | The cost of a missed cancer is far larger than the cost of an extra test. We measure missed cases per 1,000 and sensitivity under a guarantee. |
| "Is a 99% sensitivity real?" | It is a statistical guarantee that holds on average if new patients look like our calibration patients. We verified it on the test set with a CI. |
| "Why is AUROC so high?" | We investigated (Part G). It may reflect differences between sheets or referral streams. We cannot prove the cause, so results are probably optimistic. |
| "Did synthetic data help?" | Quote E2 versus E1, with CIs. |
| "Would this save money in Egypt?" | We do not know: no real prices or volumes. We only show how the saving scales with price and exchange rate, under assumptions. |
| "Can a lab use it?" | No. It is a research simulation. A pilot with a real lab, real prices, and ethical approval would be required. |

---

# Part P. Team plan and the 5-day schedule

### P.1 Roles

| Person | Owns | Also responsible for |
|---|---|---|
| **A** | Data pipeline (Parts D, E), EDA steps 1 to 5 and 12, **Logistic Regression** | Report sections 1 to 3 |
| **B** | EDA steps 6 to 11, audit (Part G), feature engineering (Part H), **LightGBM**, explainability (M.6, M.7) | Report section 5 |
| **C** | EDA steps 13 to 15, **MLP**, conformal + router + budget code (Part K), Streamlit app (Part N) | Report section 4, slides layout |

Everyone: same `config.py`, same `split.json`, same folder structure. Commit often. Do a **15-minute meeting at the start of each day** and a **30-minute checkpoint at the end**.

### P.2 Day by day

**Day 1: Data and understanding**
- A: build the clean tables (Part D), make and share the split (Part E) **before noon**.
- All: set up the folder and environment (Part B). Read Parts A and C.
- After the split: EDA split by steps (Part F). B also runs the audit G1 to G3.
- *End-of-day checkpoint:* both CSVs and `split.json` committed; the EDA findings page (F.12) filled; audit numbers collected.

**Day 2: Features and pipelines**
- B: feature engineering and the feature-set decision (Part H).
- A: `make_pipeline` and tuning code (Part J) tested on the LR pipeline.
- C: write `conformal.py`, `router.py` and test them on **fake** scores (for example random numbers) to check that `k`, `t`, `route` and `budget` behave.
- *End-of-day checkpoint:* one feature set chosen and written down; each person can fit their own model in a notebook cell without errors.

**Day 3: Train and tune (E1, then E2, E3)**
- Each person: tune their model (J.1 to J.3), calibrate (K.1), run **E1**.
- Then run E2 and E3 for their model (Part L).
- *End-of-day checkpoint:* `E1_*_P_test.npy` and `_info.json` exist for all three models. E2 and E3 exist or are in progress.

**Day 4: Evaluation**
- C: thresholds, `eval_deferral`, master table (M.1 to M.3), budget tables for FX and prevalence.
- B: permutation importance, SHAP, error analysis (M.6, M.7), baselines (M.5).
- A: figures 1 to 6, E4 (L.5), paired bootstrap (M.4).
- *End-of-day checkpoint:* `comparison_master.csv` complete; all 10 figures drafted; the winner decided **by the pre-written rule**.

**Day 5: Product and writing**
- C: Streamlit app (Part N).
- A + B: report (Part O), using the saved tables and figures.
- All: slides, then a full rehearsal with a timer.
- *Final checks:* Part Q checklist; the app starts from a clean clone; no test-set number was produced before Day 4.

### P.3 If you fall behind: what to cut (in this order)

| Priority | Keep or cut |
|---|---|
| Must keep | E1 with all three models, calibration, conformal threshold (overall), master table with CIs, baselines, report limitations |
| Should keep | EDA complete, audit G1 and G2, per-class sensitivity, prevalence stress test, FX view, the app |
| Nice to have (cut first) | E3, E4, the CML-specific rule, SHAP, split-stability check, text features (G4), the Age/Gender ablation |
| Cut next | E2, the engineered-feature ablation (use raw features) |

---

# Part Q. Mistakes, checklists and troubleshooting

### Q.1 The 20 most common mistakes (read before you code)

1. Using the raw CPC text or any gene column as input (the answer is inside).
2. Using `Dysplasia`, flow-cytometry, `BASO%`, `Myelo%`, `Meta%` or `nRBCs` columns.
3. Filling the missing values with the median of the **whole** dataset (leakage).
4. Adding a "was missing" flag for `EOSINO%` (it reveals the class).
5. Fitting the scaler before the split.
6. Choosing hyperparameters by looking at the test score.
7. Computing the conformal threshold on the training set or on the test set.
8. Putting synthetic rows into calibration or test.
9. Mixing the unadjusted score `s` (safety check) with the adjusted score `s'` (cost check).
10. Reporting a saving without missed cases per 1,000.
11. Reporting accuracy as the headline.
12. Reading the `predict_proba` columns in the wrong order (always `CML, MN, NEG`).
13. Forgetting that the data are 45% positive and presenting NPV or deferred share as if real.
14. Treating the conformal guarantee as per patient, per class, or valid anywhere.
15. Deleting outliers like WBC = 300 (those are real leukemias).
16. Comparing models with different features, splits, or CV folds.
17. Claiming the model "diagnoses" or that skipping tests is "safe".
18. Calling the synthetic data "real" or using E2 to E4 as evidence for real patients.
19. Changing the split because the first one gave bad numbers.
20. Not saving seeds, split file and library versions, so nobody can reproduce your numbers.

### Q.2 Leakage checklist (tick before you open the test set)

- [ ] Model inputs contain only CBC11 columns (and the engineered features made from them).
- [ ] No text, no gene, no sub-category, no flow column in the inputs.
- [ ] Imputer, scaler, model and calibrator were fitted on training data only.
- [ ] The conformal threshold used only real calibration positives.
- [ ] Synthetic rows appear only in training (E2, E3) or in E4.
- [ ] The test set was not used to choose features, hyperparameters, calibration method or thresholds.
- [ ] The three models share the same split, features and CV folds.

### Q.3 Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `ValueError: Input contains NaN` (LR or MLP) | The imputer is missing from the pipeline. Add `SimpleImputer`. |
| `inf` or huge values in `NLR` or `WBC_PLT_ratio` | A denominator is 0. Use `.clip(lower=...)` and check `PLT`. |
| MLP `ConvergenceWarning` | Increase `max_iter`, lower `learning_rate_init`, make sure the data are scaled. |
| `CalibratedClassifierCV` error about too few samples per class | CML has few samples. Lower `cv` to 3 or use `method="sigmoid"`. |
| `t` is `None` | Not enough calibration positives for that `alpha` (`k < 1`). This is expected for the CML-specific 99% rule. The router must not defer. |
| LightGBM will not install | Use `HistGradientBoostingClassifier`; use permutation importance instead of SHAP. |
| Very high AUROC (above 0.99) | Expected in this dataset. Do not celebrate; explain it (Part G). |
| Test sensitivity below the target (for example 0.93 at 95%) | Check the bootstrap CI; if the CI includes 0.95 it is within sampling noise. Report it as is. Do not re-tune. |
| Deferred share is about 0 at 99% | A valid negative finding. Report it. |
| Results differ between teammates | Different split file, seed, library version, or feature set. Compare `split.json` and `pip freeze`. |
| SHAP output has an unexpected shape | Newer versions return an array `(n, features, classes)`; older return a list. Use the `isinstance` check in M.6. |
| Streamlit app cannot import `router` | Add `sys.path.insert(0, "src")` at the top and run from the project root. |

### Q.4 Final deliverables checklist

- [ ] `real_clean.csv`, `synthetic_clean.csv`, `split.json`
- [ ] Notebooks 01 to 08 run from top to bottom without errors
- [ ] `results/tables/`: EDA summary, feature separation, audit, feature ablation, master comparison, baselines, E4
- [ ] `results/figures/`: all 10 comparison figures + the EDA figures
- [ ] The trained models (`results/models/*.joblib`) and prediction files
- [ ] The Streamlit app, working
- [ ] The report with the full limitations section
- [ ] The slides, rehearsed
- [ ] `requirements.txt` with versions and a README ("how to reproduce")

### Q.5 Your 60-second summary for the doctor

> "We asked which model lets a lab safely skip the most molecular tests for patients who were already suspected of a myeloid neoplasm. Using only routine blood counts, we trained three models from scratch (a linear model, gradient boosting and a neural network) and judged them with the same safety rule: a test may be deferred only if a statistical guarantee keeps at least 95% (or 99%) of true cases in testing. We compare tests saved against missed cases, show how the saving changes with the exchange rate, and we audited why the data were so easy to separate. Everything is an offline simulation under stated assumptions; it is not a clinical tool."

---

# Appendix 1. Glossary

| Term | Meaning |
|---|---|
| **CBC** | Complete blood count: routine blood test |
| **CML** | Chronic myeloid leukemia (BCR-ABL1 fusion) |
| **MN** | Our label for non-CML myeloid neoplasm (MDS, MPN, MDS/MPN, acute leukemia, clonal hematopoiesis) |
| **NEG** | NGS-negative: no driver found by the 66-gene panel (includes inconclusive cases) |
| **PCR (BCR-ABL1)** | Cheap targeted test for CML |
| **NGS panel** | Expensive test reading many genes |
| **Send-out** | Sample shipped to another lab for testing |
| **Referred patient** | A patient a doctor already sent for molecular testing |
| **Sensitivity** | Share of truly positive patients that are NOT deferred |
| **Specificity** | Share of truly negative patients that ARE deferred |
| **AUROC** | 0.5 = chance, 1.0 = perfect ranking |
| **Calibration** | Making "30% risk" mean about 30 in 100 patients |
| **Log-loss** | A score that punishes confident wrong probabilities (lower is better) |
| **Conformal threshold** | A cutoff set on held-out positives so at most `alpha` of true cases fall below it |
| **Prior shift** | Re-weighting probabilities for a different disease prevalence |
| **Prevalence** | Share of positives in a group |
| **Leakage** | The model gets information it would not have in real use |
| **Stratified split** | Keeps class proportions the same in each part |
| **Bootstrap CI** | A confidence interval from re-sampling the data many times |
| **TSTR / E3** | Train on synthetic, test on real (here: synthetic positives + real negatives) |
| **FX** | EGP per USD |

# Appendix 2. Seven-line summary of the whole pipeline

```
1. Load 4 sheets -> real_clean, synthetic_clean (CBC11 only as inputs)          [Part D]
2. Lock one split of the REAL data: 60 / 20 / 20, stratified                    [Part E]
3. EDA on training part, audit "too good to be true"                            [Parts F, G]
4. Features -> pipeline -> tune LR / LightGBM / MLP (CV, log-loss) -> calibrate [Parts H to K]
5. Conformal threshold on REAL calibration positives (95% and 99%)              [Part K]
6. Run E1 (real), E2 (+synthetic), E3 (synthetic positives), E4 (CML follow-up) [Part L]
7. Open the test set ONCE: compare models, baselines, per-class safety, cost    [Part M] -> app, report [N, O]
```
