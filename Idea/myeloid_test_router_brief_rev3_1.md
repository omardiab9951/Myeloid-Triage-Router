# Cost-Safe Molecular Test Router for Referred Patients with Suspected Myeloid Neoplasms: Choosing the Cheapest Safe Test Pathway from Blood Counts and Smear Findings (Egyptian Real-World Data)

**Status:** Draft for team and supervisor discussion (revision 3.1: three design fixes, listed below).
**Prepared:** 3 December 2026 | **Revised:** 15 December 2026 (revision 3)
**Rule for this document:** Every number below comes from a source listed in Section 11, or it is marked as an *assumption*, an *illustration*, or *to be measured*. Nothing here is a confirmed result.

**What changed in revision 3:**

1. The project is no longer "score patients and rank them". It is now a **decision tool (a router)**: for each already-referred patient it recommends a **test pathway** (local PCR first, full NGS panel, or defer) together with the **expected cost**, and it defers a test only when a **statistical safety guarantee** holds. Otherwise it defaults to testing.
2. Section 3 is rebuilt around **sourced evidence with links**, including an honest answer to "how many patients are tested abroad?" (Section 3.3).
3. A **currency stress test** was added: savings are shown at several EGP/USD exchange rates.
4. A **simulator app** and an optional **mini-panel** (smallest gene set) module were added.
5. The three classes of the dataset (CML, non-CML myeloid neoplasm, NGS-negative) are now used as a **three-class model**.
6. New risks, new baselines, and a new claim ladder (what we can and cannot claim).

**Fixes in revision 3.1:**

1. **Two score scales are now kept apart.** The safety check always uses the original (unadjusted) score `s`, because the conformal threshold `t` was computed on that scale. The cost checks use the prevalence-adjusted score `s'` (Sections 4.3 and 4.5).
2. **Defer is now compared with the cheaper of Pathway A and B**, not only with the full panel (Section 4.3, Rule 2).
3. **The safety guarantee is overall, not per class.** CML may be deferred more often than the target. Sensitivity is now reported per class (Sections 4.4 and 6.2).

**Earlier revisions (still in force):** (1) the scope is "patients already referred for molecular testing", not routine screening; (2) metrics are split into prevalence-independent (headline) and prevalence-dependent (reported at assumed prevalences); (3) the negative class is treated as noisy and tested two ways (Experiments A and B); (4) only one Figshare version is used; (5) one locked split is shared by all experiments.

---

## 1. The idea in one sentence

For a patient who has **already been referred for molecular testing**, the system reads the routine blood count (CBC) and blood smear findings and recommends a **test pathway with its expected cost in EGP**: (1) a cheaper local **BCR-ABL1 PCR first** when the profile looks like chronic myeloid leukemia (CML), (2) the **full NGS panel** when it looks like another myeloid neoplasm or when the system is unsure, or (3) **defer** the molecular test only when the patient is very likely negative **and** a statistical safety guarantee holds. This is tested in an offline research simulation only.

The system **recommends a pathway. It does not diagnose cancer.** Only molecular testing and the specialist's review confirm a diagnosis, and the decision always stays with the doctor.

### 1.1 Scope (important)

- This project is **test-pathway selection among already-suspected patients**. It is **not** screening of the general population or of everyone who gets a routine checkup.
- Every real patient in the dataset had NGS testing, so a doctor already suspected a problem. The model can only learn to separate suspected cases that are truly positive from suspected cases that are negative.
- We make **no claim** that the model works on healthy people coming for a normal blood count.
- We make **no claim** that the model diagnoses cancer.
- The "defer" pathway is a **research simulation**, not a clinical recommendation. Deciding to defer or skip any test is always a doctor's decision.

---

## 2. Simple explanation (for a beginner)

- **CBC** is a cheap, routine blood test. It counts white cells, red cells, and platelets.
- **Smear review** is a doctor looking at the blood cells under a microscope.
- **Molecular tests** look at the genes inside the cells. Two kinds matter here:
  - **PCR for BCR-ABL1** looks for one specific change that defines CML. It is a targeted, cheaper test.
  - **NGS panel** reads many genes at once (66 genes in our dataset). It is broader, more expensive, and slower. For the Egyptian cases in our dataset, the molecular studies were done in the USA and Europe.
- **Our router** is like a careful desk clerk in a hospital lab who must choose for each already-suspected patient: *quick cheap test first, full expensive test, or wait.* The clerk follows one safety rule: **never choose "wait" unless the data show that, on average, at most a small share (for example 5 in 100) of truly sick patients would be put in "wait".** When unsure, the clerk orders the full test.

**Why the exchange rate matters.** A test that is priced in dollars costs more pounds when the pound weakens. So the same avoided test is worth more pounds today than before the devaluation. The simulator shows this directly.

---

## 3. The problem and the evidence

### 3.1 The problem in plain words

Molecular tests for blood cancers are costly. For the patients in our Egyptian dataset they were performed abroad, and services priced in foreign currency became much more expensive in pounds after the 2022-2024 devaluations. Patients in Egypt pay a large share of health costs out of pocket. So the question is: *can a system choose, for each already-referred patient, the cheapest pathway that is still safe, and can it show how much that is worth in pounds under different exchange rates?*

**Important honesty:** the **size** of this problem in Egypt is **not measured**. We found no national count of patients tested abroad, no Egyptian price for a myeloid NGS panel or BCR-ABL1 PCR, and no turnaround time (Section 3.4). The project therefore *quantifies the problem under stated assumptions*; it does not claim to have proven a national saving.

### 3.2 What the sources support

| # | Claim | Source (link in Section 11) | Strength and caveat |
|---|---|---|---|
| 1 | The dataset has 10,794 real reports from cases served in Egypt, with molecular studies performed in the **USA and Europe**: 243 CML, 4,567 non-CML myeloid neoplasm, 5,984 benign/inconclusive (NGS-negative across 66 genes). | Dataset paper [R1]; EMJ summary [R9] | Strong, but only for this dataset. It is not a random sample of Egypt. |
| 2 | About **55%** of those real reports (5,984 of 10,794) were NGS-negative. | [R1] plus our arithmetic (5,984 / 10,794 = 55.4%) | Strong as a fact about the dataset. "Negative" includes inconclusive cases. |
| 3 | Egypt devalued the pound **four times** between March 2022 and the end of March 2024. | Cairo governorate news page [R10] | Official-style source. Direct evidence of currency pressure. |
| 4 | After the March 2024 float, the rate moved from about **LE30 to about LE50 per dollar**. | Ahram Online [R11] | News source. Gives our two main exchange-rate scenarios. |
| 5 | If a send-out's **dollar price stayed the same**, its pound cost rose by about **67%** (50 / 30 = 1.67). | Arithmetic from [R11] | The dollar price itself is an **assumption** (not found). |
| 6 | Out-of-pocket payments are persistently **above 50%** of Egypt's total health spending (a systematic review reports more than 60%). | [R12]; [R23] | Strong, but about health spending in general, not blood-cancer tests. |
| 7 | Egypt relies heavily on **imported** medical equipment, including laboratory items. | US trade.gov country guide [R14] | Supports exposure to the exchange rate. General, not test-specific. |
| 8 | Egyptian patients with **rare genetic diseases** report sending samples abroad (for example to Germany) with cost and delay problems. | Zawia3 report [R13] | Weak for us: it is about rare genetic diseases, not blood cancer. |
| 9 | In low- and middle-income countries, **PCR monitoring access** is one of the most widespread barriers in CML, and early programs relied on **shipping blood to outside centers**, described as costly, slow, and hard to scale. | Peer-reviewed 60-country analysis [R7] | Peer-reviewed, **not Egypt-specific**. |
| 10 | Reliable CML epidemiology in Egypt is scarce, and under-monitoring and poorly timed treatment decisions are named as problem areas. | Ain Shams University MD thesis [R6] | Academic thesis, not an official statistic. |
| 11 | A 2018 review of laboratory hematology in Egypt lists **high cost of complete test panels** and **limited comprehensive genetic testing** among its challenges. | Rizk 2018, Int J Lab Hematol [R18] | Medium. The part we could see was about hereditary disorders, so it does not prove the blood-cancer case. |
| 12 | Egypt had about 150,578 new cancer cases and 95,275 cancer deaths in 2022; about 5,231 new leukemia cases in 2020. | GLOBOCAN fact sheet [R4]; Springer chapter [R5] | **Carried over from revision 2; not re-opened in revision 3.** Cancer in general, not molecular testing. |

### 3.2b Evidence that points the other way (must be shown, not hidden)

| # | Finding | Source | What it means for us |
|---|---|---|---|
| A | An Egyptian laboratory's online catalogue lists a **myeloid NGS panel**, an **MPN panel (myeloid NGS + BCR/ABL FISH + karyotype)**, and an **ALL PCR panel including BCR/ABL**. The page does not say where the tests are run. | [R15] | Myeloid molecular testing appears to be offered by Egyptian labs. We must **not** claim "tests are unavailable in Egypt". |
| B | A study of 24 Egyptian AML patients from Alexandria University hospitals profiled them with a **myeloid NGS research panel on an Ion S5 sequencer**. | [R16] | Academic NGS capacity for myeloid profiling exists in Egypt. |
| C | Egypt is one of five countries holding about **71% of the NGS platforms in Africa**. | [R17] | A local alternative is plausible. |

**Conclusion of 3.2 and 3.2b:** the evidence supports **cost and exchange-rate pressure** on molecular testing and the fact that **the patients in this dataset were tested abroad**. It does **not** support a claim that molecular testing is unavailable in Egypt or that a specific number of patients nationwide are tested abroad.

### 3.3 How many patients are tested outside Egypt? (direct answer)

| Level | What we know | Source | Status |
|---|---|---|---|
| This dataset | **All 10,794 real reports** had molecular studies performed in the USA and Europe. | [R1] | Sourced |
| National (Egypt) | **No figure found.** We found no Ministry of Health, WHO Egypt, national cancer registry, or laboratory-association statistic on how many blood-cancer patients are tested abroad. | Searches in revisions 2 and 3 | **To be measured** |
| Price of the test in Egypt | **No figure found** for a myeloid NGS panel or a BCR-ABL1 PCR. | Searches in revisions 2 and 3 | **To be measured** |
| Price reference (not Egypt) | One US hospital lists a 50-gene myeloid NGS panel at **USD 2,870** with a **14-21 day** turnaround. | [R19] | **US list price. Shows scale only. Not an Egyptian price.** |

**Do not** extrapolate the 10,794 to the whole country: the reports come from the service of two hematopathologists, so they show what happened for this referral stream.

**How to measure it (team task, 1-2 weeks):** ask 3-5 private labs or hospital hematology units (including a university unit and, if possible, the National Cancer Institute) for the following, and record the answers with date and source:

| Question | Answer | Who / date |
|---|---|---|
| Monthly number of myeloid NGS send-outs | *to be measured* | |
| Monthly number of BCR-ABL1 PCR tests (local) | *to be measured* | |
| Price to the patient of an NGS panel (EGP, and USD if quoted in USD) | *to be measured* | |
| Price to the patient of a BCR-ABL1 PCR | *to be measured* | |
| Where NGS is run (in Egypt or abroad) | *to be measured* | |
| Turnaround time for each | *to be measured* | |
| Who decides which test to order | *to be measured* | |

### 3.4 What we could NOT find (must be stated honestly)

- No national count of patients tested abroad.
- No Egyptian price or turnaround time for myeloid NGS or BCR-ABL1 PCR.
- No Egyptian source that states how many patients wait too long.
- No evidence on who would pay for a router (lab, hospital, or insurer). This is a hypothesis to test by interview (Section 9.4).

### 3.5 What we can and cannot claim (claim ladder)

| Level | Claim | Allowed? |
|---|---|---|
| 1 | "In our dataset, 10,794 real reports had molecular testing abroad, and 55% were NGS-negative." | **Yes** (sourced) |
| 2 | "The pound lost value against the dollar, so the pound cost of any dollar-priced send-out rose; under assumed prices the router's saving in pounds scales with the rate." | **Yes** (sourced currency data plus stated assumptions) |
| 3 | "In an offline simulation on this dataset, the router defers X% of tests at a guaranteed sensitivity of at least 95% (or 99%), with Y missed cases per 1,000 referred patients, under these assumed prices." | **Yes, as a simulation result** |
| 4 | "Tests are unavailable in Egypt." | **No** (evidence in 3.2b points the other way) |
| 5 | "Egypt wastes N molecular tests per year." | **No** (not measured) |
| 6 | "The router saves X EGP per year in Egyptian hospitals." | **No** (needs real prices, volumes, and a pilot) |
| 7 | "It is safe to skip tests." | **No** (only a doctor decides; research only) |

**Suggested wording for the problem statement in the final report:**

> "Molecular tests for blood cancers are costly. For the patients in our Egyptian dataset (10,794 real reports), the molecular studies were performed in the USA and Europe, and 55% were negative. After the pound's devaluations (about 30 to about 50 per dollar after the March 2024 float), any service priced in dollars costs more pounds. We do not know how many patients nationwide are tested abroad or what each test costs in Egypt. We therefore build a simulator that estimates, under stated assumptions, the cost and missed-case trade-off of a test-pathway router that defers a test only under a statistical safety guarantee, and we show how the result changes with the exchange rate."

---

## 4. The proposed solution: the Cost-Safe Test Router

### 4.1 Workflow

1. The patient has already been referred for molecular testing and has a CBC and a smear review.
2. The model reads **only** the CBC and smear inputs and outputs three probabilities: `p_CML`, `p_MN` (non-CML myeloid neoplasm), and `p_NEG` (NGS-negative). The combined risk of any neoplasm is `s = p_CML + p_MN`.
3. A **safety threshold** `t` (Section 4.4) decides who is *allowed* to be deferred, using the **unadjusted** score `s`. A **cost rule** (Section 4.3) decides the pathway, using the **prevalence-adjusted** probabilities `p'` and `s'` (Section 4.5; if no prevalence adjustment is made, `p' = p` and `s' = s`).
4. The router outputs a recommended pathway and its expected cost. The doctor decides.

### 4.2 The three pathways

| Pathway | When the router recommends it | What happens | Main assumption |
|---|---|---|---|
| **A. Full NGS panel** | Default. Also used when the system is unsure. | The sample goes for the full panel (in the dataset: abroad). | Cost `C_ngs` (to be measured) |
| **B. PCR first** | The profile looks like CML (`p_CML` is high enough, rule in 4.3). | A local BCR-ABL1 PCR is done first. If it is negative, the patient continues to the full NGS panel (reflex). | A local BCR-ABL1 PCR exists and is cheaper (`C_pcr`, to be measured). The Ain Shams thesis [R6] and the Egyptian lab catalogue [R15] suggest PCR testing exists in Egypt, but prices are unknown. |
| **C. Defer** | The patient is very likely negative **and** is below the safety threshold `t` **and** the expected loss from deferring is lower than the cost of the cheaper test pathway (A or B) for that patient. | The molecular test is postponed. The patient stays under the doctor's care. | Research simulation only. No claim that it is safe to skip a test. |

### 4.3 The cost rule (decision-focused, not score-focused)

**Parameters (all are assumptions or to be measured, never taken from the dataset):**

| Symbol | Meaning | Source |
|---|---|---|
| `C_ngs` | Cost of one full NGS panel send-out (including shipping) | *To be measured* (lab quote). US reference only: [R19] |
| `C_pcr` | Cost of one local BCR-ABL1 PCR | *To be measured* (lab quote) |
| `C_miss` | Loss assigned to a truly positive patient who is deferred (delay harm). It is a **parameter we vary**, not a price on a life. | *Assumption* |
| `FX` | EGP per USD | 30 and 50 from [R11]; a stress value (for example 60) is an *assumption* |
| `p` or `π` | Assumed prevalence of positives in a real queue | *Assumption* (dataset has about 45%) |

**Expected cost of each pathway for one patient** (using the prevalence-adjusted probabilities `p'` and `s' = p'_CML + p'_MN` from Section 4.5; without adjustment, `p' = p`):

- Full NGS: `C_ngs`
- PCR first (with reflex NGS if PCR is negative): `C_pcr + (1 − p'_CML) × C_ngs`
- Defer: `s' × C_miss` (the expected loss from a missed case)

**Rule 1 (PCR first).** PCR first is cheaper than full NGS when `C_pcr + (1 − p'_CML) × C_ngs < C_ngs`, which simplifies to:

> `p'_CML > C_pcr / C_ngs`

(If a delay cost `C_delay` is added for non-CML patients who pass through PCR first, the cutoff becomes `(C_pcr + C_delay) / (C_ngs + C_delay)`. We start with `C_delay = 0`.)

**Rule 2 (Defer).** Defer only if **both** hold:

1. **Safety:** `s < t`, where `s` is the **unadjusted** score and `t` is the conformal threshold from Section 4.4 (same scale, never adjusted).
2. **Cost:** `s' × C_miss < C_best`, where `s'` is the **prevalence-adjusted** score and `C_best = min(C_ngs, C_pcr + (1 − p'_CML) × C_ngs)` is the cost of the cheaper of Pathway A and B for this patient.

Everyone else gets Pathway A or B according to Rule 1.

**Why two scales.** The conformal guarantee is only valid on the scale where `t` was computed, so the safety check never uses `s'`. The cost check is about expected loss at the assumed real-queue prevalence, so it uses `s'`. A patient is deferred only if both checks pass. When no prevalence adjustment is made, `s' = s`.

**Illustration only (made-up numbers, not a result):** if `C_ngs = 100` units and `C_pcr = 10` units, PCR first is recommended when `p'_CML > 0.10`. If `C_miss = 2,000` units, the cost check allows deferral only when `s' < 0.05` (for such a patient `p'_CML ≤ s' < 0.05`, so Pathway A is the cheaper option and `C_best = C_ngs`).

**Budget view per 1,000 referred patients** (class rates `r_k|c` are measured on the test set; `π_c` are assumed class prevalences):

- Pathway share `k` = Σ over classes `c` of `π_c × r_k|c`
- Realized test cost = `1000 × Σ_c π_c × [ r_A|c × C_ngs + r_B|c × (C_pcr + 1[c ≠ CML] × C_ngs) ]`
- Missed cases per 1,000 = `1000 × (π_CML × r_C|CML + π_MN × r_C|MN)`
- Saving versus "NGS for everyone" = `1000 × C_ngs − realized test cost`
- **Break-even `C_miss*`** = saving ÷ missed cases (the loss per missed case at which the saving is cancelled). Conservative version: missed cases ≤ `1000 × π_pos × α` (the guarantee in 4.4).

The realized test cost does **not** include `C_miss`, so it must always be reported **next to the missed cases per 1,000**.

**Illustration only (made-up numbers):** per 1,000 referred patients, assume 10% positives (100 positives, 900 negatives). Suppose the safety rule keeps 95% sensitivity and defers 40% of the negatives. Deferred = `0.40 × 900 + 0.05 × 100 = 365` patients (36.5% of the queue), and missed cases = `0.05 × 100 = 5`. If every other patient gets the full panel, the saving is `365 × C_ngs`, so with `C_ngs = 100` units the saving is 36,500 units and the break-even is `36,500 / 5 = 7,300` units per missed case (73 times the price of one panel). This ratio only shows the trade-off. It is **not** a price on a life and **not** a recommendation to skip tests.

### 4.4 The safety guarantee (conformal threshold)

**Simple idea.** We do not trust the model's probability alone. We look at how the model scored the *truly positive* patients in a held-out **calibration set**, and we set the defer threshold so that only a small share of them (at most `α`, for example 5% or 1%) fall below it.

**Recipe:**

1. Train the model on the training set. Define the score `s(x) = p_CML + p_MN`.
2. On the calibration set, take the scores of the `n` truly positive patients and sort them from low to high: `s(1) ≤ s(2) ≤ ... ≤ s(n)`.
3. Choose `α` (95% target means `α = 0.05`; 99% target means `α = 0.01`). Let `k = floor(α × (n + 1))`. If `k < 1`, there are not enough calibration positives, and no deferral is allowed.
4. Set the threshold `t = s(k)`.
5. A new patient may be deferred only if `s(x) < t`.

```python
import numpy as np

def conformal_threshold(scores_of_true_positives, alpha):
    s = np.sort(scores_of_true_positives)
    n = len(s)
    k = int(np.floor(alpha * (n + 1)))
    if k < 1:
        return None          # not enough calibration positives: never defer
    return s[k - 1]          # defer only if score < this value
```

**What it guarantees.** If a new truly positive patient looks statistically like the calibration positives (exchangeable), the chance that this patient is deferred is at most `k / (n + 1)`, which is at most `α`. So at least `1 − α` of true cases are **not** deferred, on average. The threshold uses only the ranking of scores, so it does **not** depend on disease prevalence. Method background: [R22], [R24].

**What it does not guarantee (state this in the report):**

- It is an average guarantee over random calibration sets, not a promise for one patient.
- It fails if new patients differ from the dataset (another hospital, another referral pattern). We have no outside data to test that.
- It covers positives defined by the dataset's labels. "NGS-negative" does not prove "no neoplasm" (Section 5.7).
- It must be checked on the test set. The **achieved** sensitivity is reported with a bootstrap confidence interval.
- **It is an overall guarantee, not a per-class guarantee.** It holds for CML and non-CML positives pooled together. Because CML is only 243 real cases (about 2.3%), CML patients could be deferred at a higher rate than `α` while the pooled guarantee still holds. Report achieved sensitivity **separately for CML and for non-CML** on the test set, with bootstrap confidence intervals.
- **A separate CML threshold is limited by sample size.** A 20% calibration set holds only about 49 CML cases (243 × 0.2, arithmetic). For `α = 0.05`, `k = floor(0.05 × 50) = 2`, so a CML-specific threshold is possible. For `α = 0.01`, `k < 1`, so a 99% CML-specific guarantee is **not possible** with this data. If a CML-specific threshold is used, the final deferral rule is `s < min(t_overall, t_CML)` applied to patients whose `p_CML` is not negligible (to be designed with the supervisor); otherwise state the pooled-only limitation in the report.

### 4.5 Adjusting for a different prevalence

The dataset has about 45% positives (4,810 of 10,794 real reports: 243 CML + 4,567 non-CML), which is probably far higher than in a real queue. Before applying the cost rule at an assumed prevalence, adjust the probabilities (a prior-shift correction):

> `p'(c | x) = p(c | x) × (π'_c / π_c) ÷ Σ_j [ p(j | x) × (π'_j / π_j) ]`

where `π_c` are the dataset class shares and `π'_c` are the assumed real-queue shares (for example 5%, 10%, 20% positives, labeled as assumptions). The adjusted score is `s' = p'_CML + p'_MN`. The conformal threshold `t` is **not** changed by this step, and the safety check `s < t` keeps using the **unadjusted** `s`. Only the cost checks in Section 4.3 (Rule 1 and the cost part of Rule 2) use `p'` and `s'`.

### 4.6 Currency stress test

All costs are stored in the currency they are quoted in, then converted. If the send-out price is in USD:

> `Saving_EGP = Saving_USD × FX`

Scenarios: `FX = 30` and `FX = 50` (both from [R11]) and one stress value (an assumption). The number of avoided send-outs does not change with `FX`; their pound value does. If the dollar price is unchanged, each avoided send-out is worth about 67% more pounds at 50 than at 30 (arithmetic). The report shows a small table and a chart of saving versus `FX`.

### 4.7 The product: a simulator app

A small web app (for example Streamlit) where a lab owner or supervisor can try the numbers.

| Inputs | Outputs |
|---|---|
| Monthly referred volume (*to be measured*) | Pathway mix (A / B / C) in % and per month |
| Assumed prevalence of positives | Realized test cost per 1,000 patients, in USD and EGP |
| `C_ngs`, `C_pcr` (quotes) | Saving versus "NGS for everyone" |
| `FX` (slider, 30 to a stress value) | Missed cases per 1,000 (always shown next to the saving) |
| Target sensitivity (95% or 99%) | Break-even `C_miss*` and a saving-versus-`FX` chart |
| `C_miss` (slider) | The model's achieved sensitivity with its confidence interval |

The app ships with **clearly labeled placeholder prices** until real quotes are collected (Section 3.3).

### 4.8 Optional extra: the smallest useful gene panel (only if the data has gene-level columns)

The Figshare record lists many gene names among its keywords (for example *TET2*, *ASXL1*, *NPM1*, *FLT3*, *TP53*, *PML-RARA*) [R2], which suggests gene-level information may exist, but the columns are **not verified**. If they exist:

1. For the positive cases, find the smallest set of genes (a greedy "set cover") that covers 90% and 95% of the positive cases.
2. Plot coverage against the number of genes.
3. Report it as **exploratory**: covering a case is not the same as clinical adequacy, and the dataset is not representative of all Egyptian patients. It could suggest a cheaper local mini-panel to discuss with a molecular lab, but it is **not** a clinical recommendation.

---

## 5. Safety rules (leakage and data control)

### 5.1 Inputs

- **Allowed inputs:** CBC values and smear findings.
- **Forbidden inputs:** flow cytometry results, molecular (NGS/PCR) results, the final diagnosis, and any field generated from them.

### 5.2 Real versus synthetic rows

Train, calibrate, and test on the **real** cases. Keep the 3,647 synthetic rows out of calibration and test sets (and out of training unless tested as a separate, clearly labeled experiment).

### 5.3 One dataset version only

Use either the 2024 or the 2025 Figshare version, not both. If both are ever combined, remove duplicate patients first.

### 5.4 One locked split with three parts

- Make the split **once**, on the full real data with Experiment A labels, and lock it.
- Suggested parts: **training 60%, calibration 20%, test 20%** (*assumption*; adjust if needed).
- Split by patient. If the dataset has no patient ID (each row may be a report), split by report, state it as a limitation, and look for duplicates by other means (Section 7.3, point 8).
- **Enough calibration positives:** for `α = 0.01`, `n` must be at least 99 calibration positives. With about 4,810 real positives, a 20% calibration set holds about 960 (arithmetic), which is enough.
- Experiment B uses the **same** split with the inconclusive cases removed from each part.

### 5.5 Training and calibration order

- Cross-validation (if used) is done **inside the training set only**, with folds grouped by patient (or report).
- Probability calibration for the cost rule (for example Platt or isotonic) is fitted by cross-validation **inside the training set**.
- The conformal threshold `t` is computed **only** on the calibration set.
- Imputers and scalers are fitted on training data only.
- The **test set is opened once per experiment**, for the final numbers.

### 5.6 What is chosen on which data

| Item | Chosen on |
|---|---|
| Model and hyperparameters | Training set (cross-validation) |
| Probability calibration | Training set (cross-validation) |
| Conformal threshold `t` (95% and 99% versions) | Calibration set |
| Rule 1 cutoff (`C_pcr / C_ngs`) | Cost parameters (assumptions), not data |
| Prevalence-adjusted `p'`, `s'` (cost checks only) | Training-set probabilities plus assumed prevalences; never used for the safety check |
| All reported results | Test set, once |

### 5.7 Handling the noisy negative class

"NGS-negative across 66 genes" does **not** prove "no myeloid neoplasm". The paper calls this group "benign or inconclusive". Therefore:

1. Check whether the dataset separates truly benign cases from inconclusive ones (Section 7.3, point 6).
2. Run two experiments on the shared split and report both:
   - **Experiment A (primary):** all NGS-negative cases are labeled negative, because a real referred queue contains inconclusive cases.
   - **Experiment B (sensitivity analysis):** inconclusive cases are excluded. Its negatives are probably easier to separate, so deferral results will look **better** than reality.
3. If A and B differ a lot, say so: label noise matters.
4. Report Experiment B's prevalence (*to be measured*) and recalculate its prevalence-dependent metrics the same way.

---

## 6. Baselines and metrics

### 6.1 Baselines to beat

| Baseline | What it tests |
|---|---|
| **NGS for everyone** (today's practice in the dataset) | The reference for every saving |
| Random deferral at the same share | Is the model better than chance? |
| Simple clinician-style rule, for example "defer if no white-cell count is abnormal" | Does the model beat what a clinician can do by eye? |
| Simple CML rule, for example "high white-cell count with immature cells or basophils on the smear" (fields to be checked) | Does the model beat a hand rule for the PCR-first pathway? |
| Standard classifier at a default cutoff (0.5) | Does the safety threshold add anything? |

**For the deferral claim**, compare with the simple rule **at the same sensitivity**: read the model's specificity at the rule's sensitivity from its ROC curve. If the model cannot beat the simple rule, there is no contribution, and that is the honest result.

### 6.2 Headline metrics (do not change with prevalence, if the case mix inside each class stays the same)

- AUROC for positive (CML or non-CML) versus negative
- **Specificity at 95% and at 99% sensitivity**
- **Achieved sensitivity at the conformal threshold** (both versions) with a bootstrap confidence interval, to check the guarantee on the test set, **reported overall and separately for CML and non-CML** (the guarantee is overall only; Section 4.4)
- For the PCR-first pathway: recall and precision for CML (only 243 real CML cases, so expect wide intervals)
- Confidence intervals (bootstrap) for every main comparison
- If time allows: subgroup results by age and sex

### 6.3 Cost and budget metrics (with assumptions stated)

- Pathway shares (A / B / C)
- Realized test cost per 1,000 referred patients, in USD and in EGP at `FX = 30`, `50`, and a stress value
- Saving versus "NGS for everyone"
- **Missed cases per 1,000 referred patients** (always next to the saving)
- Break-even `C_miss*` (Section 4.3)

### 6.4 Prevalence-dependent metrics (report with a caveat)

Report on the dataset as it is, and recalculated at a few **assumed** prevalences `p` (for example 5%, 10%, 20%), clearly labeled as assumptions. Here `sens` is the share of positives that are **not** deferred, and `spec` is the share of negatives that **are** deferred, at the chosen threshold:

- `PPV = (sens × p) / (sens × p + (1 − spec) × (1 − p))`
- `NPV = (spec × (1 − p)) / (spec × (1 − p) + (1 − sens) × p)`
- `Deferred share of the queue = spec × (1 − p) + (1 − sens) × p`
- `Missed cases per 1,000 = 1000 × p × (1 − sens)`

**Caveats:**

- The recalculation assumes sensitivity and specificity stay the same when prevalence changes. This holds only if a real clinic's patients look like the dataset's patients within each class. It is a strong assumption and must be stated.
- Probabilities depend on prevalence. If scores are shown as probabilities, apply the prior-shift correction (Section 4.5) and label the result as an assumption.
- The dataset's high prevalence (about 45%) makes PPV, NPV, and the deferred share look better than in a real queue.

Accuracy alone is **not** a main metric.

---

## 7. Dataset

**Name:** Elsafty_Reports_of_Myeloid_Neoplasms (2024 and 2025 versions; we use **one**, see Section 5.3)
**Access:** Open on Figshare, no approval form.

### 7.1 Links

- **Figshare, 2024 version** (posted 25 October 2024, file size about 805 kB): https://figshare.com/articles/dataset/Elsafty_Reports_of_Myeloid_Neoplasms_2024/27307665
- **Figshare, 2025 version** (posted April 2025): https://figshare.com/articles/dataset/_b_Elsafty_Reports_of_Myeloid_Neoplasms_2025_b_/28736597

### 7.2 What the sources say it contains

- 14,441 clinicopathologic correlations (CPCs) in total [R1].
- **10,794 real-world reports** from cases served in Egypt, with molecular studies performed in the USA and Europe [R1], made of:
  - 243 CML cases
  - 4,567 non-CML myeloid neoplasm cases
  - 5,984 benign or inconclusive cases (negative NGS across 66 DNA/RNA genes)
- The abstract describes these as **newly diagnosed** cases [R1].
- 3,647 additional records that use **synthetic** genomics (simulating new and follow-up CML cases and complex or rare non-CML cases) [R1], [R9].
- Fields described: CBC, smear findings, flow-cytometry dysplasia screening, and molecular results (mutations, amino acid changes, allele frequencies) [R1], [R9].
- Format: an Excel workbook with separate sheets for real non-CML cases, real CML, real NGS-negative cases, and synthetic genomics [R9].
- **Purpose, from the Figshare record [R2]:** templates for hematopathology practice, teaching, and **automation**, supporting a web tool that automatically generates CBC and smear narrative interpretations and full clinicopathologic reports. This is why the label-circularity check (7.3, point 1) comes first.

### 7.3 Must-check list before committing

1. **How were the labels created?** The paper says an online platform generated the reports automatically from the lab results. If rules produced the labels from inputs we use, a model may simply relearn those rules. This could make the project meaningless.
2. **Which columns exist?** The 2024 file is about 805 kB. We have not opened it, so we do not know whether CBC values are stored as numbers or only as text.
3. **Which version matches the paper's 14,441 count?** Choose that one and use only it.
4. **License:** not verified. Check the dataset license before any commercial use.
5. **Is there any date or turnaround-time column?** If not, time savings cannot be measured from this dataset.
6. **Benign versus inconclusive:** is there a column that separates truly benign cases from inconclusive ones? If not, Experiment B may not be possible, and this becomes a stated limitation.
7. **Referral context:** confirm that all real cases were referred for NGS (we believe so), so that the scope in Section 1.1 is accurate.
8. **Patient ID:** is there a patient identifier, or is each row a report (CPC)? If there is no ID, "split by patient" and "remove duplicate patients" are not fully possible. State this as a limitation and look for repeated rows by other means (for example identical CBC values and dates, if available).
9. **Molecular method per case:** is there a column that says whether each case had PCR, NGS, or both? This matters for the PCR-first pathway.
10. **Gene-level columns:** are genes and fusions stored in separate columns or only as text? This decides whether the optional mini-panel module (Section 4.8) is possible.
11. **Case type:** confirm that the real sheets contain only newly diagnosed cases, and that follow-up cases appear only in the synthetic sheet.

---

## 8. Research paper

- **Paper:** Elsafty A, et al. "14,441 Genomics-Based Validated Automated Comprehensive Clinicopathologic Correlations for Myeloid Neoplasms." *Scientific Data* 2025; 12: 1819.
- **DOI link:** https://doi.org/10.1038/s41597-025-06284-y
- **PubMed Central ID PMC12630706** (PMID 41258070), confirmed by a library record: https://digitalcommons.library.tmc.edu/uthmed_docs/3887
- **Free full text:** https://pmc.ncbi.nlm.nih.gov/articles/PMC12630706/ *(this page blocked our automated access in revision 3; open it in a normal browser)*
- **Where to find the exact data location:** the paper's "Data Availability" section.

---

## 9. What the simulation can and cannot show

### 9.1 Honest status

**We have no results yet.** We found no Egyptian price, volume, or turnaround data for myeloid molecular tests (Section 3.3), and the dataset may not contain time information. Any "days saved" or "money saved" number written today would be invented. The offline simulation **can** later show: what share of tests the router defers at a guaranteed sensitivity, how many cases are missed per 1,000 patients, and how the pound value of the saving changes with the exchange rate, all under stated assumptions.

### 9.2 Where value could come from

| Possible value | How to measure | Data needed |
|---|---|---|
| **Tests deferred** (cost) | Deferred share of the queue at 95% and 99% sensitivity, with missed cases per 1,000 patients | In the dataset (simulation), plus assumed or quoted prices. See the prevalence caveat in 6.4. |
| **PCR first for CML-like profiles** (cost and time) | Saving per CML-like patient = `C_ngs − C_pcr`; share of patients routed to PCR first | Prices (to be measured). Only 243 of 10,794 real reports (about 2.3%, arithmetic) are CML, so this pathway is expected to affect a **small share** of the dataset. The real share in a referred queue is unknown. |
| **Pound value under currency movement** | `Saving_EGP = Saving_USD × FX` at 30, 50, and a stress value | Dollar prices (to be measured) |
| **Faster result for CML-like patients** (time) | Days for PCR minus days for NGS send-out | Turnaround times (not in the dataset as far as we know) |
| **Laboratory and specialist time** | Minutes saved per case | Time-and-motion measurement with a specialist |

### 9.3 Cost worksheet (fill in with real values)

| Item | Value | Source |
|---|---|---|
| Monthly referred patients | *to be measured* | Lab or hospital |
| Share of positives in that queue | *to be measured* (dataset: about 45%) | Lab or hospital |
| `C_ngs` per full panel, in the currency quoted | *to be measured* | Quote |
| `C_pcr` per local BCR-ABL1 PCR | *to be measured* | Quote |
| `FX` used | 30, 50, stress value | [R11] and assumption |
| Deferred share at 95% / 99% sensitivity | *from the simulation* | Test set |
| Missed cases per 1,000 at 95% / 99% | *from the simulation* | Test set |
| Saving per 1,000 patients (USD and EGP) | *computed with 4.3* | Simulation |
| Break-even `C_miss*` | *computed with 4.3* | Simulation |

### 9.4 Who might pay (hypotheses to confirm by interview, not findings)

- **Private laboratory networks** that collect samples and ship them abroad, and carry the foreign-currency cost.
- **Hospital hematology units** with limited test budgets.
- **Patients**, since out-of-pocket payments exceed 50% of Egypt's health spending [R12].

Questions for the interview: *Who decides which molecular test is ordered? Would a decision-support tool be used? What miss rate, if any, would be acceptable before deferring a test? Who would be responsible for a missed case?*

### 9.5 Important limits

- The router **does not replace** molecular testing for any patient who is tested. It recommends a pathway, and in the simulation identifies a group whose tests might be deferred.
- A missed case is a patient-safety risk. If the defer pathway were ever used in practice, the miss rate would have to be measured and limited first. In this project, "defer" is a research result and not a clinical recommendation.
- A claim like "saves X money" needs real prices, real volumes, and a pilot with a real lab (Section 3.5, levels 5 and 6).

---

## 10. Risks and open questions

1. **Problem size is unmeasured:** no national count of patients tested abroad and no Egyptian price (Sections 3.3 and 3.4). All savings are assumptions until quotes are collected.
2. **"Unavailable in Egypt" is not supported:** Egyptian labs appear to offer myeloid NGS and PCR panels (Section 3.2b). We must not claim a national access gap.
3. **Selection bias:** all patients were already referred for NGS, so results apply only to referred patients, not to routine screening (Section 1.1).
4. **Artificially high prevalence (about 45%):** deferred share, PPV, and NPV will look better than in a real clinic (Sections 4.5 and 6.4).
5. **Noisy negative class:** NGS-negative does not prove "no neoplasm". Experiment B is likely optimistic for deferral (Section 5.7).
6. **Circular labels** (Section 7.3, point 1) could make the project meaningless.
7. **Safety guarantee limits:** the conformal guarantee assumes new patients look like the calibration patients. It can fail in another hospital, and we cannot test that without outside data (Section 4.4). It is also an overall guarantee: CML (only 243 cases) may be deferred more often than `α`, so sensitivity is reported per class.
8. **Rule-out safety:** a patient wrongly deferred is a missed cancer. The miss rate must always be reported next to any saving, and no claim of safe skipping is made.
9. **The PCR-first pathway affects few patients:** only about 2.3% of the real reports are CML, and only 243 cases, so CML results are unstable (Section 9.2).
10. **PCR-first premise:** that a local BCR-ABL1 PCR exists and is cheaper is an assumption. Prices are unknown.
11. **Price assumptions:** the dollar price of a send-out is assumed constant when stating the 67% pound increase. The only price found is a US list price (Section 3.3).
12. **The simple rule may do as well as the model** at the same sensitivity, because doctors already suspected these patients. If so, that is the honest result (Section 6.1).
13. **Low specificity at 99% sensitivity** could mean very few tests are deferred. This is a valid negative finding and must be reported as is.
14. **Threshold drift:** a threshold chosen on calibration data may give a different sensitivity on the test set. Report the achieved value with its confidence interval.
15. **No patient ID** (Section 7.3, point 8) would limit patient-level splitting and duplicate removal.
16. **Unknown license for commercial use** (Section 7.3, point 4).
17. **Possible patient overlap** between the 2024 and 2025 versions if both are used (Section 5.3).
18. **Generalisation:** a model trained on one source of cases may not work in other hospitals.
19. **Research prototype, not a medical device.** Clinical use would need regulatory and ethical approval.
20. **Novelty:** CBC-based machine learning for leukemia is likely already published (to be confirmed in the literature search). The contribution must be stated as the **cost-safe pathway router with a safety guarantee and an exchange-rate stress test for an Egyptian referred-patient dataset**, not as a new way to detect leukemia from blood counts.
21. **Currency scenarios:** the stress value is an assumption, and exchange rates may have moved since the sources were published.
22. **Business buyer unknown:** who would pay is a hypothesis (Section 9.4).

---

## 11. References and links

**How to read this list:** unless marked otherwise, each source was checked through its search-result text in revision 3. Before citing any source in the final report, open the link and read the page. Sources marked *carried over* come from revision 2 and were not re-opened in revision 3.

**Dataset and paper**

- **[R1]** Dataset paper (Scientific Data, 2025): https://doi.org/10.1038/s41597-025-06284-y . Abstract text also on the AUC library record: https://fount.aucegypt.edu/faculty_journal_articles/6586
- **[R2]** Dataset, Figshare 2024 (page opened in revision 3): https://figshare.com/articles/dataset/Elsafty_Reports_of_Myeloid_Neoplasms_2024/27307665
- **[R3]** Dataset, Figshare 2025 *(carried over)*: https://figshare.com/articles/dataset/_b_Elsafty_Reports_of_Myeloid_Neoplasms_2025_b_/28736597
- **[R9]** News summary of the dataset (EMJ): https://www.emjreviews.com/hematology/news/comprehensive-myeloid-neoplasm-genomics-dataset-released/
- **[R20]** Library record confirming PMID 41258070 and PMC12630706: https://digitalcommons.library.tmc.edu/uthmed_docs/3887
- **[R21]** Free full text (PMC; blocked automated access, open in a browser): https://pmc.ncbi.nlm.nih.gov/articles/PMC12630706/

**Egyptian context (currency, spending, local capacity)**

- **[R10]** Cairo governorate news page on price adjustments and the four devaluations (March 2022 to end of March 2024): https://cairo.gov.eg/en/news/news-eng/2025/b4c2ad2a174a4ea6bdbf0224feca7c56
- **[R11]** Ahram Online, "Pressure on pharma pricing" (pound moved from about LE30 to about LE50 per dollar after the March 2024 float): https://english.ahram.org.eg/News/552746.aspx
- **[R12]** Egypt health financing, joinpoint trend analysis (out-of-pocket above 50% of total health expenditure): https://link.springer.com/article/10.1186/s12962-026-00766-5
- **[R23]** Healthcare financing in Egypt, systematic literature review (out-of-pocket above 60% of total health expenditure): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8741917/
- **[R14]** US trade.gov Egypt Country Commercial Guide, medical equipment and supplies (heavy reliance on imports): https://www.trade.gov/country-commercial-guides/egypt-medical-equipment-supplies
- **[R13]** Zawia3, "Genetic Diseases in Egypt: Treatment in Another Country and a Never-Ending Financial Burden" (rare genetic diseases, not blood cancer): https://zawia3.com/en/genetic-diseases/
- **[R15]** Egyptian laboratory catalogue, hematology tests (lists myeloid NGS and PCR panels; does not say where tests are run): https://gdc-egypt.com/servicetypes/hematology/
- **[R16]** The Fusion Genes and Their Relation with Genetic Variants in Egyptian AML Patients (24 patients, myeloid NGS panel on Ion S5): https://journal.waocp.org/article_89560_f1b7b2ebd250adb4a4d54c7946a57672.pdf
- **[R17]** Expanding access to molecular oncology testing in Africa and lower middle-income countries (about 71% of Africa's NGS platforms in five countries, including Egypt): https://www.scielo.org.za/pdf/ajlm/v15n1/17.pdf
- **[R18]** Rizk, Challenges to laboratory hematology practice: Egypt perspective (2018): https://onlinelibrary.wiley.com/doi/10.1111/ijlh.12834
- **[R6]** Ain Shams University MD thesis on BCR-ABL transcript types in young Egyptian CML patients: https://research.asu.edu.eg/bitstream/123456789/207952/1/BB9598.pdf

**Molecular testing access and price reference**

- **[R7]** PCR monitoring gap in 60 low- and middle-income countries (2021): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7953726/ (same paper: https://link.springer.com/doi/10.1186/s12962-021-00271-x)
- **[R19]** US hospital list price and turnaround for a 50-gene myeloid NGS panel (**US price, not Egypt; for scale only**): https://pathology.jhu.edu/test-directory/leukemia-panel-ngs-blood-2
- **[R8]** WHO-supported laboratory innovations for leukemia in Africa (2025) *(carried over)*: https://pmc.ncbi.nlm.nih.gov/articles/PMC12205951/

**Cancer statistics (carried over)**

- **[R4]** IARC / GLOBOCAN Egypt fact sheet 2022 *(carried over)*: https://gco.iarc.who.int/media/globocan/factsheets/populations/818-egypt-fact-sheet.pdf
- **[R5]** Egypt cancer overview citing GLOBOCAN 2020 (Springer) *(carried over)*: https://link.springer.com/10.1007/978-981-16-7945-2_4

**Method background (not opened in revision 3; read before using)**

- **[R22]** Angelopoulos and Bates, "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification": https://arxiv.org/abs/2107.07511
- **[R24]** Angelopoulos et al., "Conformal Risk Control": https://arxiv.org/abs/2208.02814

---

## 12. Next steps

1. **Collect real numbers first (1-2 weeks):** fill the table in Section 3.3 with answers from 3-5 labs or hospital units (volumes, prices, where NGS is run, turnaround), and interview one hematologist (Section 9.4). Record who answered and when.
2. Download **one** Figshare version (the one matching the paper's 14,441 count) and complete the checklist in Section 7.3 (including label circularity, patient ID, molecular method, and gene columns).
3. Print the sheet names and column headers, and mark each column as an allowed input, a target, or leakage.
4. Count real cases per class after removing synthetic rows, and check whether benign and inconclusive negatives can be separated.
5. Make **one** locked split (training, calibration, test) with Experiment A labels, and derive Experiment B from it (Section 5.4).
6. Build the baselines: NGS for everyone, random, the simple white-cell rule, and the simple CML rule (Section 6.1).
7. Build the three-class model with cross-validation inside the training set, and calibrate its probabilities there (Section 5.5).
8. Implement the conformal threshold on the calibration set for `α = 0.05` and `α = 0.01`, and read [R22] and [R24] first (Section 4.4).
9. Implement the cost rule and the simulator with **placeholder prices clearly labeled** until quotes arrive (Sections 4.3 and 4.7), including the exchange-rate scenarios (Section 4.6).
10. Do a focused literature search to confirm what is already published on CBC-based prediction of myeloid neoplasms and on conformal methods in diagnostics, and word the contribution so it does not overclaim novelty (Section 10, point 20).
11. Agree with the supervisor on `α` values, the stress exchange rate, the range of `C_miss`, and whether to include the optional mini-panel (Section 4.8).
12. Only then run Experiments A and B **once each** on the test set, with bootstrap confidence intervals and the prevalence recalculation (Sections 5.7 and 6.4), and write results using the claim ladder (Section 3.5).

---

## Appendix: beginner glossary

| Term | Plain meaning |
|---|---|
| **CBC** | Complete blood count: a routine test counting blood cells |
| **Smear (PBS)** | A doctor's microscope review of blood cells |
| **Myeloid neoplasm** | A family of blood cancers or pre-cancers of the myeloid (non-lymphoid) blood cells |
| **CML** | Chronic myeloid leukemia, defined by the BCR-ABL1 gene fusion |
| **PCR (BCR-ABL1)** | A targeted gene test that looks for the CML fusion |
| **NGS panel** | A broad gene test that reads many genes at once (66 in our dataset) |
| **Send-out** | A sample shipped to another laboratory (here, abroad) for testing |
| **Referred patient** | A patient a doctor has already sent for molecular testing |
| **Sensitivity** | Share of truly positive patients the rule does **not** defer |
| **Specificity** | Share of truly negative patients the rule **does** defer |
| **AUROC** | A score (0.5 = chance, 1 = perfect) for how well the model ranks positives above negatives |
| **Prevalence** | Share of positives in the group |
| **Calibration (probabilities)** | Making "30% risk" mean about 30 in 100 patients |
| **Conformal threshold** | A cutoff chosen on held-out data so that at most `α` of true cases fall below it |
| **`FX`** | Exchange rate in Egyptian pounds per US dollar |
| **Leakage** | When the model gets information it would not have in real use (for example the answer itself) |
