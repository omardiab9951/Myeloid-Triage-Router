import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import streamlit as st

API_URL = "http://127.0.0.1:8000/predict"
MODEL_OPTIONS = {
    "LightGBM": "lgbm",
    "Logistic Regression": "lr",
    "MLP": "mlp",
}
DEFAULTS = {
    "Hgb": 12.0, "Hct": 36.0, "MCV": 80.0, "MCH": 28.0, "RDW%": 13.0,
    "PLT": 250.0, "WBC": 7.0, "NEUTRO%": 60.0, "LYMPH%": 30.0,
    "MONO%": 7.0, "EOSINO%": 2.0,
}
EXAMPLES = {
    "CML example (train row 4634)": {
        "label": "CML",
        "values": {"Hgb": 13.0, "Hct": 37.9, "MCV": 89.8, "MCH": 30.8, "RDW%": 17.4,
                   "PLT": 272.0, "WBC": 20.1, "NEUTRO%": 65.0, "LYMPH%": 10.2,
                   "MONO%": 4.6, "EOSINO%": 4.1},
    },
    "MN example (train row 1738)": {
        "label": "MN",
        "values": {"Hgb": 12.3, "Hct": 33.7, "MCV": 88.9, "MCH": 32.4, "RDW%": 13.5,
                   "PLT": 272.0, "WBC": 8.4, "NEUTRO%": 76.7, "LYMPH%": 16.2,
                   "MONO%": 5.5, "EOSINO%": 1.6},
    },
    "NEG example (train row 4810)": {
        "label": "NEG",
        "values": {"Hgb": 14.4, "Hct": 41.3, "MCV": 82.6, "MCH": 28.8, "RDW%": 15.2,
                   "PLT": 430.0, "WBC": 15.1, "NEUTRO%": 51.8, "LYMPH%": 36.4,
                   "MONO%": 7.7, "EOSINO%": 4.1},
    },
}
PERCENT_FIELDS = ("RDW%", "NEUTRO%", "LYMPH%", "MONO%", "EOSINO%")


def request_prediction(payload):
    request = Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=8) as response:
        return json.load(response)


st.set_page_config(page_title="Myeloid Triage Router", page_icon="🩸", layout="centered")
st.title("CBC11 Myeloid Triage Router")
st.warning(
    "Research prototype — not a diagnosis and not for CML follow-up patients. "
    "Use clinical judgment and confirm findings through the appropriate care pathway."
)
st.caption("The app sends CBC values to the local FastAPI backend at http://127.0.0.1:8000.")
for field, value in DEFAULTS.items():
    st.session_state.setdefault(f"cbc_{field}", value)
st.session_state.setdefault("cbc_eosino_missing", False)

example_name = st.selectbox("Demo example from train.csv", ["Manual entry", *EXAMPLES], key="demo_choice")
if st.button("Load selected example", disabled=example_name == "Manual entry"):
    for field, value in EXAMPLES[example_name]["values"].items():
        st.session_state[f"cbc_{field}"] = value
    st.session_state["cbc_eosino_missing"] = False
    st.rerun()
if example_name != "Manual entry":
    st.caption(f"Training example label: {EXAMPLES[example_name]['label']}; row ID is shown in the selector.")

with st.form("cbc_prediction"):
    model_label = st.selectbox("Model", list(MODEL_OPTIONS), index=0)
    st.subheader("CBC values")
    st.caption("Enter values in the units shown. Percent fields use 0–100.")
    columns = st.columns(2)
    field_specs = (
        ("Hgb", "Hemoglobin (Hgb) — g/dL", 1),
        ("Hct", "Hematocrit (Hct) — %", 1),
        ("MCV", "MCV — fL", 1),
        ("MCH", "MCH — pg", 1),
        ("RDW%", "RDW — %", 1),
        ("PLT", "Platelets (PLT) — ×10⁹/L", 0),
        ("WBC", "White blood cells (WBC) — ×10⁹/L", 1),
        ("NEUTRO%", "Neutrophils — %", 1),
        ("LYMPH%", "Lymphocytes — %", 1),
        ("MONO%", "Monocytes — %", 1),
    )
    values = {}
    for index, (field, label, decimals) in enumerate(field_specs):
        with columns[index % 2]:
            values[field] = st.number_input(
                label,
                step=1.0 if decimals == 0 else 0.1,
                format="%.0f" if decimals == 0 else "%.1f",
                key=f"cbc_{field}",
            )
    eosino_missing = st.checkbox("Leave EOSINO% missing", key="cbc_eosino_missing")
    if eosino_missing:
        st.caption("EOSINO% will be omitted; the fitted pipeline will impute it.")
    else:
        values["EOSINO%"] = st.number_input(
            "Eosinophils (EOSINO) — %",
            step=0.1,
            format="%.1f",
            key="cbc_EOSINO%",
        )
    submitted = st.form_submit_button("Predict")

if submitted:
    errors = []
    zero_fields = [field for field in ("Hgb", "Hct", "MCV", "MCH", "PLT", "WBC") if values[field] == 0]
    if zero_fields:
        errors.append(f"{', '.join(zero_fields)} must be greater than 0.")
    if any(value < 0 for value in values.values()):
        errors.append("Measurements and percentages cannot be negative.")
    if any(values[field] > 100 for field in PERCENT_FIELDS if field in values):
        errors.append("Percentage values cannot exceed 100.")
    differential = ("NEUTRO%", "LYMPH%", "MONO%", "EOSINO%")
    if all(field in values for field in differential) and sum(values[field] for field in differential) > 100.5:
        errors.append("NEUTRO%, LYMPH%, MONO%, and EOSINO% must sum to 100.5 or less.")
    if errors:
        st.error("Invalid CBC input: " + " ".join(errors))
    else:
        payload = {**values, "model": MODEL_OPTIONS[model_label]}
        try:
            result = request_prediction(payload)
        except HTTPError as error:
            if error.code == 422:
                st.error("The backend rejected one or more CBC values. Check the units and allowed ranges, then try again.")
            else:
                st.error(f"The backend returned HTTP {error.code}. Please try again or restart the API.")
        except (URLError, TimeoutError, OSError):
            st.error("Cannot reach the FastAPI backend. Start it with the command in the README, then try again.")
        except (ValueError, json.JSONDecodeError):
            st.error("The backend response could not be read. Please restart the API and try again.")
        else:
            st.success(f"Predicted class: {result['prediction']}")
            st.caption(f"Model: {result['model']}")
            st.subheader("Class probabilities")
            probability_columns = st.columns(3)
            for column, label in zip(probability_columns, ("CML", "MN", "NEG")):
                column.metric(label, f"{result['probabilities'][label]:.1%}")
            st.subheader(f"Recommended pathway: {result['pathway']['name']}")
            st.caption(f"Route {result['pathway']['code']} · {result['pathway']['threshold_target']} setting")
            st.metric("Assumed expected cost", f"EGP {result['pathway']['expected_cost_egp']:,.0f}")
            st.info(result["assumptions"]["label"])
            st.json(result["assumptions"])
