const DEFAULTS = {
  Hgb: "12.0", Hct: "36.0", MCV: "80.0", MCH: "28.0", "RDW%": "13.0",
  PLT: "250", WBC: "7.0", "NEUTRO%": "60.0", "LYMPH%": "30.0",
  "MONO%": "7.0", "EOSINO%": "2.0",
};

const EXAMPLES = {
  cml: {
    Hgb: 13.0, Hct: 37.9, MCV: 89.8, MCH: 30.8, "RDW%": 17.4,
    PLT: 272.0, WBC: 20.1, "NEUTRO%": 65.0, "LYMPH%": 10.2,
    "MONO%": 4.6, "EOSINO%": 4.1,
  },
  mn: {
    Hgb: 12.3, Hct: 33.7, MCV: 88.9, MCH: 32.4, "RDW%": 13.5,
    PLT: 272.0, WBC: 8.4, "NEUTRO%": 76.7, "LYMPH%": 16.2,
    "MONO%": 5.5, "EOSINO%": 1.6,
  },
  neg: {
    Hgb: 14.4, Hct: 41.3, MCV: 82.6, MCH: 28.8, "RDW%": 15.2,
    PLT: 430.0, WBC: 15.1, "NEUTRO%": 51.8, "LYMPH%": 36.4,
    "MONO%": 7.7, "EOSINO%": 4.1,
  },
};

const POSITIVE_FIELDS = ["Hgb", "Hct", "MCV", "MCH", "PLT", "WBC"];
const PERCENT_FIELDS = ["RDW%", "NEUTRO%", "LYMPH%", "MONO%", "EOSINO%"];
const DIFFERENTIAL_FIELDS = ["NEUTRO%", "LYMPH%", "MONO%", "EOSINO%"];
const LABELS = ["CML", "MN", "NEG"];

const form = document.querySelector("#cbc-form");
const resultContent = document.querySelector("#result-content");
const resultStatus = document.querySelector("#result-status");
const formMessage = document.querySelector("#form-message");
const predictButton = document.querySelector("#predict-button");

function inputFor(field) {
  return document.querySelector(`[name="${CSS.escape(field)}"]`);
}

function errorElementFor(field) {
  const id = field === "RDW%" ? "error-RDW" : `error-${field.replace("%", "")}`;
  return document.getElementById(id);
}

function clearErrors() {
  document.querySelectorAll(".field-error").forEach((element) => { element.textContent = ""; });
  form.querySelectorAll("[aria-invalid='true']").forEach((input) => input.removeAttribute("aria-invalid"));
  formMessage.textContent = "";
}

function setFieldError(field, message) {
  const input = inputFor(field);
  const error = errorElementFor(field);
  if (input) input.setAttribute("aria-invalid", "true");
  if (error) error.textContent = message;
}

function clearResult() {
  resultStatus.textContent = "Awaiting CBC";
  resultStatus.className = "status-chip";
  resultContent.innerHTML = `<div class="empty-state">
    <div class="empty-icon" aria-hidden="true">—</div>
    <h3>No prediction yet</h3>
    <p>Enter CBC measurements and select <strong>Predict pathway</strong> to view the model result.</p>
  </div>`;
}

function validate() {
  clearErrors();
  let firstInvalid = null;
  const values = {};

  for (const input of form.querySelectorAll("input[type='number']")) {
    const field = input.name;
    const raw = input.value.trim();
    if (!raw && field === "EOSINO%") continue;
    if (!raw) {
      setFieldError(field, "This field is required.");
      firstInvalid ??= input;
      continue;
    }
    const value = Number(raw);
    values[field] = value;
    if (!Number.isFinite(value) || value < 0) {
      setFieldError(field, "Enter a finite value of 0 or more.");
      firstInvalid ??= input;
    } else if (POSITIVE_FIELDS.includes(field) && value === 0) {
      setFieldError(field, "Must be greater than 0.");
      firstInvalid ??= input;
    } else if (PERCENT_FIELDS.includes(field) && value > 100) {
      setFieldError(field, "Must be 100% or less.");
      firstInvalid ??= input;
    }
  }

  if (DIFFERENTIAL_FIELDS.every((field) => Object.hasOwn(values, field)) &&
      DIFFERENTIAL_FIELDS.reduce((total, field) => total + values[field], 0) > 100.5) {
    for (const field of DIFFERENTIAL_FIELDS) {
      setFieldError(field, "Differential percentages must sum to 100.5% or less.");
    }
    firstInvalid ??= inputFor("NEUTRO%");
  }

  if (firstInvalid) {
    firstInvalid.focus();
    return null;
  }
  return values;
}

function showLoading() {
  resultStatus.textContent = "Calculating";
  resultStatus.className = "status-chip";
  resultContent.innerHTML = `<div class="loading-state"><span class="spinner" aria-hidden="true"></span>Calculating pathway…</div>`;
}

function formatPercent(value) {
  return `${(value * 100).toFixed(1)}%`;
}

function pathwayDetails(code) {
  return {
    A: { name: "Full NGS", title: "Pathway A", className: "ngs", note: "Proceed with the full molecular panel." },
    B: { name: "PCR first", title: "Pathway B", className: "pcr", note: "Run BCR::ABL1 PCR first; continue to NGS if negative." },
    C: { name: "Defer", title: "Pathway C", className: "defer", note: "The model and stated simulation rules permit deferral." },
  }[code];
}

function renderResult(result) {
  const pathway = pathwayDetails(result.pathway.code);
  resultStatus.textContent = "Prediction ready";
  resultStatus.className = "status-chip ready";

  const probabilities = LABELS.map((label) => {
    const value = result.probabilities[label];
    return `<div class="probability">
      <div class="probability-head"><span>${label}</span><strong>${formatPercent(value)}</strong></div>
      <div class="probability-track" role="progressbar" aria-label="${label} probability" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${(value * 100).toFixed(1)}">
        <div class="probability-fill ${label.toLowerCase()}" style="width:${Math.max(0, Math.min(100, value * 100))}%"></div>
      </div>
    </div>`;
  }).join("");

  const assumptions = result.assumptions;
  resultContent.innerHTML = `<div class="pathway-box ${pathway.className}">
      <p class="pathway-label">${pathway.title}</p>
      <h3 class="pathway-name">${pathway.name}</h3>
      <p class="pathway-note">${pathway.note}</p>
    </div>
    <div class="prediction-class"><span>Predicted class</span><strong>${result.prediction}</strong></div>
    <h3 class="section-label">Class probabilities</h3>
    ${probabilities}
    <div class="cost-box">
      <p class="cost-label">Assumed expected cost</p>
      <p class="cost-value">EGP ${Number(result.pathway.expected_cost_egp).toLocaleString("en-US", { maximumFractionDigits: 0 })}</p>
      <dl class="assumption-list">
        <dt>NGS price</dt><dd>USD ${assumptions.ngs_usd.toLocaleString()}</dd>
        <dt>PCR price</dt><dd>USD ${assumptions.pcr_usd.toLocaleString()}</dd>
        <dt>Positive prevalence</dt><dd>${formatPercent(assumptions.positive_prevalence)}</dd>
        <dt>Missed-case loss</dt><dd>${assumptions.miss_loss_multiple_of_ngs}× NGS price</dd>
        <dt>Exchange rate</dt><dd>${assumptions.egp_per_usd} EGP / USD</dd>
      </dl>
      <p class="assumption-note">${assumptions.label}. These are scenario inputs, not measured local prices or prevalence.</p>
    </div>`;
}

form.addEventListener("input", () => {
  clearErrors();
  clearResult();
});
form.addEventListener("change", () => {
  clearErrors();
  clearResult();
});

document.querySelectorAll("[data-example]").forEach((button) => {
  button.addEventListener("click", () => {
    clearErrors();
    const values = EXAMPLES[button.dataset.example];
    for (const [field, value] of Object.entries(values)) inputFor(field).value = String(value);
    clearResult();
    inputFor("Hgb").focus();
  });
});

document.querySelector("#reset-button").addEventListener("click", () => {
  window.setTimeout(() => {
    clearErrors();
    clearResult();
  }, 0);
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const values = validate();
  if (!values) return;

  const payload = { ...values, model: document.querySelector("#model").value };
  predictButton.disabled = true;
  showLoading();
  try {
    const response = await fetch("/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) {
      const detail = Array.isArray(result.detail) ? result.detail.map((item) => item.msg).join(" ") : result.detail;
      throw new Error(detail || "The server rejected these CBC values.");
    }
    renderResult(result);
  } catch (error) {
    resultStatus.textContent = "Prediction unavailable";
    resultStatus.className = "status-chip";
    resultContent.innerHTML = `<div class="empty-state error-state">
      <div class="empty-icon" aria-hidden="true">!</div>
      <h3>${error instanceof TypeError ? "Backend not reachable" : "Prediction could not be completed"}</h3>
      <p>${error instanceof TypeError ? "The FastAPI backend could not be reached. Check that the server is running on this page’s port and try again." : "Please check the CBC values and try again."}</p>
      ${error instanceof TypeError ? "" : `<p class="server-error"></p>`}
    </div>`;
    if (!(error instanceof TypeError)) resultContent.querySelector(".server-error").textContent = error.message;
  } finally {
    predictButton.disabled = false;
  }
});
