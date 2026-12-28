# Myeloid Triage Router

A research prototype that reads **11 routine blood count (CBC) values** and suggests a molecular test pathway for patients **already referred** for suspected myeloid disease.

> ⚠️ **Not a diagnosis and not for clinical use.** Do not use it for CML follow-up patients. The doctor makes the final decision.

## How it works

```mermaid
flowchart LR
    A[11 CBC values] --> B[Model<br/>CML · MN · NEG] --> C[Router]
    C --> D[Full NGS]
    C --> E[PCR first]
    C --> F[Defer]
```

| Class | Meaning |
|---|---|
| **CML** | Chronic myeloid leukemia |
| **MN** | Other myeloid neoplasm |
| **NEG** | NGS-negative, including inconclusive cases. It does not mean "healthy". |

| Pathway | Meaning |
|---|---|
| **Full NGS** | The default, including when deferral is not allowed |
| **PCR first** | The profile suggests CML |
| **Defer** | Very likely negative and passes a safety threshold |

## Quick start

Requires **Python 3.14.4**. Commands are for Windows PowerShell.

```powershell
git clone https://github.com/omardiab9951/Myeloid-Triage-Router.git
cd Myeloid-Triage-Router
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000
```

- Web app: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Stop the server with `Ctrl+C`.

## API

| Endpoint | Purpose |
|---|---|
| `GET /health` | Status and loaded models |
| `POST /predict` | Class probabilities and suggested pathway |

Run this in a second PowerShell window:

```powershell
$body = '{"Hgb":12.4,"Hct":37.2,"MCV":86,"MCH":28.7,"RDW%":13,"PLT":250,"WBC":7.5,"NEUTRO%":60,"LYMPH%":30,"MONO%":7}'
Invoke-RestMethod -Uri http://127.0.0.1:8000/predict -Method Post -ContentType 'application/json' -Body $body
```

`EOSINO%` is optional. `model` can be `lgbm` (default), `lr` or `mlp`. Invalid values are rejected.

## Dataset

[Elsafty Reports of Myeloid Neoplasms 2024](https://figshare.com/articles/dataset/Elsafty_Reports_of_Myeloid_Neoplasms_2024/27307665) (DOI `10.6084/m9.figshare.27307665.v1`).

**License:** the Figshare record does not specify one, so do not assume permission to reuse the data.

The 10,794 real reports are split **60% training, 20% calibration (safety thresholds), 20% test**. Synthetic records are used only in side experiments.

## Models

All three use the same inputs, 11 extra features built from them, tuning with nested cross-validation and sigmoid calibration.

| Model | CV log-loss (lower is better) | Test AUROC | Sensitivity at 95% target | Deferred at 95% target |
|---|---:|---:|---:|---:|
| **LightGBM (selected)** | **0.071** | **0.996** | 94.7% | 57.0% |
| MLP | 0.143 | 0.992 | 94.1% | 56.2% |
| Logistic Regression | 0.322 | 0.946 | 93.6% | 45.3% |

- The winner was chosen on training data only.
- **AUROC** is for positive (CML or MN) against NEG.
- **Sensitivity** is the share of positive patients who are not deferred. Sensitivity and deferral are for the safety check only, before the cost rule.
- No model reached the 95% target exactly. LightGBM reached 99.0% at the 99% target.

## Limitations

- The test was **not blind**: team members had seen earlier test results.
- One data source, with no external validation and no patient ID.
- The classes are unusually easy to separate, so results may be optimistic.
- Only 243 real CML cases.
- **CML follow-up:** in a simulated stress test, LightGBM would defer 48% of these patients.
- The router uses **illustrative assumptions**, not local data: NGS USD 400, PCR USD 50, missed-case loss 10 × NGS.

## Project structure

| Folder | Contents |
|---|---|
| `app/` | FastAPI backend and HTML, CSS, JavaScript frontend |
| `data/` | Raw, cleaned and split data |
| `models/` | The three saved models |
| `notebooks/` | Data analysis, training and evaluation |
| `results/` | Tables and predictions |
| `scripts/` | Model training script |
| `src/` | Shared code |
| `docs/` | System explanation |

Full results are in `notebooks/08_comparison_and_figures.ipynb` and `results/tables/`.
