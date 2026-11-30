/* Scania APS Live Workshop Triage client logic (strict CSP, zero inline HTML injection) */

const state = {
  presets: [],
  baselines: [],
  selectedTruckId: null,
  currentLogId: null,
  blindMode: false,
  lastBatchResult: null,
};

const el = (id) => document.getElementById(id);

function announce(msg) {
  el("live-status").textContent = msg;
}

function getThresholdsAndCosts() {
  const pct = parseFloat(el("threshold-input").value || "13.5");
  const fp = parseInt(el("fp-cost-input").value || "10", 10);
  const fn = parseInt(el("fn-cost-input").value || "500", 10);
  return {
    threshold: Math.min(0.99, Math.max(0.01, pct / 100.0)),
    fp_cost: Number.isFinite(fp) && fp > 0 ? fp : 10,
    fn_cost: Number.isFinite(fn) && fn > 0 ? fn : 500,
  };
}

function renderKpis(kpis) {
  el("kpi-scored").textContent = String(kpis.total_scored ?? 0);
  el("kpi-flagged").textContent = String(kpis.flagged_count ?? 0);
  el("kpi-decisions").textContent = String(kpis.decisions_logged ?? 0);
  el("kpi-savings").textContent = `${Number(kpis.projected_savings ?? 0).toLocaleString()} units`;
}

function makeBadge(text, variantClass) {
  const span = document.createElement("span");
  span.className = `pill ${variantClass}`;
  span.textContent = text;
  return span;
}

function renderFleetQueue() {
  const list = el("fleet-list");
  list.replaceChildren();

  for (const truck of state.presets) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `fleet-item ${state.selectedTruckId === truck.truck_id ? "is-selected" : ""}`;
    btn.addEventListener("click", () => runPresetTriage(truck.truck_id));

    const left = document.createElement("div");
    const title = document.createElement("span");
    title.className = "fleet-id";
    title.textContent = truck.truck_id;
    const meta = document.createElement("span");
    meta.className = "fleet-meta";
    meta.textContent = `Test row #${truck.test_row_id} · ${truck.missing_sensors} missing sensors`;
    left.append(title, meta);

    btn.appendChild(left);
    if (!state.blindMode) {
      const isPos = truck.actual_label === "APS Failure";
      btn.appendChild(makeBadge(isPos ? "Actual Failure" : "Actual Healthy", isPos ? "pill-danger" : "pill-ok"));
    } else {
      btn.appendChild(makeBadge("Score Live", "pill-warn"));
    }

    list.appendChild(btn);
  }
}

function renderManualInputs() {
  const wrap = el("manual-sensor-fields");
  wrap.replaceChildren();

  for (const item of state.baselines.slice(0, 4)) {
    const box = document.createElement("div");
    box.className = "field";
    const lbl = document.createElement("label");
    lbl.setAttribute("for", `manual-${item.sensor}`);
    lbl.textContent = `${item.sensor} (med: ${item.median})`;
    const inp = document.createElement("input");
    inp.type = "number";
    inp.step = "any";
    inp.id = `manual-${item.sensor}`;
    inp.name = item.sensor;
    inp.value = String(item.median ?? 0);
    box.append(lbl, inp);
    wrap.appendChild(box);
  }
}

function renderActiveResult(item, latencyMs) {
  state.selectedTruckId = item.truck_id;
  state.currentLogId = item.log_id;
  renderFleetQueue();

  const card = el("verdict-card");
  const isInspect = item.recommended_action === "INSPECT APS";
  card.classList.remove("is-neutral", "is-inspect", "is-clear");
  card.classList.add(isInspect ? "is-inspect" : "is-clear");

  el("dossier-heading").textContent = `${item.truck_id} — Diagnostic Assessment`;
  el("latency-badge").textContent = `Live RF Inference: ${latencyMs} ms`;
  el("verdict-action").textContent = isInspect
    ? "INSPECT APS — Schedule Workshop Check"
    : "IGNORE / NORMAL SERVICE";
  el("verdict-prob").textContent = `${item.risk_pct.toFixed(2)}%`;

  const prog = el("risk-progress");
  prog.value = Math.min(100, Math.max(0, item.risk_pct));
  prog.textContent = `${item.risk_pct.toFixed(2)}%`;

  el("threshold-caption").textContent = `Operating Threshold: ${item.threshold_pct.toFixed(1)}%`;
  el("savings-caption").textContent = `Expected net savings vs. unscreened failure exposure: ${item.estimated_savings} cost units`;

  const truthBanner = el("ground-truth-banner");
  if (item.actual_label && !state.blindMode) {
    truthBanner.hidden = false;
    el("truth-text").textContent = item.actual_label;
  } else {
    truthBanner.hidden = true;
  }

  el("approve-inspect-btn").disabled = false;
  el("clear-service-btn").disabled = false;
  el("hitl-status-text").textContent = `Recorded in SQLite ledger as Log #${item.log_id} (Status: ${item.operator_decision}).`;

  const tbody = el("drivers-tbody");
  tbody.replaceChildren();
  for (const drv of item.drivers || []) {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = drv.sensor;

    const tdVal = document.createElement("td");
    tdVal.textContent = drv.value === null ? "Missing (na)" : Number(drv.value).toLocaleString();

    const tdMed = document.createElement("td");
    tdMed.textContent = Number(drv.baseline_median).toLocaleString();

    const tdRatio = document.createElement("td");
    tdRatio.textContent = drv.ratio_text;

    tr.append(th, tdVal, tdMed, tdRatio);
    tbody.appendChild(tr);
  }

  announce(`${item.truck_id} scored ${item.risk_pct.toFixed(2)}%. Recommendation: ${item.recommended_action}.`);
}

function renderLedger(rows) {
  const tbody = el("ledger-tbody");
  tbody.replaceChildren();

  if (!rows || rows.length === 0) {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.colSpan = 6;
    th.className = "empty-cell";
    th.textContent = "No evaluations logged yet.";
    tr.appendChild(th);
    tbody.appendChild(tr);
    return;
  }

  for (const row of rows) {
    const tr = document.createElement("tr");
    const thId = document.createElement("th");
    thId.scope = "row";
    thId.textContent = `#${row.id}`;

    const tdTruck = document.createElement("td");
    tdTruck.textContent = row.truck_id;

    const tdRisk = document.createElement("td");
    tdRisk.textContent = `${(Number(row.failure_prob) * 100).toFixed(2)}%`;

    const tdRec = document.createElement("td");
    const isInspect = row.recommended_action === "INSPECT APS";
    tdRec.appendChild(makeBadge(row.recommended_action, isInspect ? "pill-danger" : "pill-ok"));

    const tdOp = document.createElement("td");
    const opVariant = row.operator_decision === "APPROVED_INSPECTION"
      ? "pill-warn"
      : row.operator_decision === "CLEARED_SERVICE"
        ? "pill-ok"
        : "badge-muted";
    const opBadge = document.createElement("span");
    opBadge.className = opVariant.startsWith("pill") ? `pill ${opVariant}` : opVariant;
    opBadge.textContent = row.operator_decision;
    tdOp.appendChild(opBadge);

    const tdDriver = document.createElement("td");
    tdDriver.textContent = row.top_driver_summary;

    tr.append(thId, tdTruck, tdRisk, tdRec, tdOp, tdDriver);
    tbody.appendChild(tr);
  }
}

function renderBatchTable(results) {
  const tbody = el("batch-tbody");
  tbody.replaceChildren();

  if (!results || results.length === 0) {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.colSpan = 5;
    th.className = "empty-cell";
    th.textContent = "No batch scored yet.";
    tr.appendChild(th);
    tbody.appendChild(tr);
    return;
  }

  for (const row of results) {
    const tr = document.createElement("tr");
    const thTruck = document.createElement("th");
    thTruck.scope = "row";
    thTruck.textContent = row.truck_id;

    const tdProb = document.createElement("td");
    tdProb.textContent = `${row.risk_pct.toFixed(2)}%`;

    const tdAct = document.createElement("td");
    tdAct.appendChild(makeBadge(row.recommended_action, row.recommended_action === "INSPECT APS" ? "pill-danger" : "pill-ok"));

    const tdTruth = document.createElement("td");
    tdTruth.textContent = row.actual_label && !state.blindMode ? row.actual_label : "Unlabeled / Blind";

    const tdSave = document.createElement("td");
    tdSave.textContent = `${row.estimated_savings} units`;

    tr.append(thTruck, tdProb, tdAct, tdTruth, tdSave);
    tbody.appendChild(tr);
  }
}

async function apiPost(url, payload) {
  const resp = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.error || `HTTP ${resp.status}`);
  }
  return data;
}

async function runPresetTriage(truckId) {
  const cfg = getThresholdsAndCosts();
  const data = await apiPost("/api/predict/preset", { truck_id: truckId, ...cfg });
  renderKpis(data.kpis);
  renderLedger(data.ledger);
  if (data.results.length > 0) {
    renderActiveResult(data.results[0], data.latency_ms);
  }
}

async function submitDecision(decision) {
  if (!state.currentLogId) return;
  el("approve-inspect-btn").disabled = true;
  el("clear-service-btn").disabled = true;
  const data = await apiPost("/api/decisions", { log_id: state.currentLogId, decision });
  renderKpis(data.kpis);
  renderLedger(data.ledger);
  el("hitl-status-text").textContent = `Signed off SQLite Log #${data.log_id} -> ${decision}.`;
  el("approve-inspect-btn").disabled = false;
  el("clear-service-btn").disabled = false;
  announce(`Operator decision saved: ${decision}`);
}

function activateTab(tabId, panelId) {
  const tabs = [
    ["tab-single", "panel-single"],
    ["tab-batch", "panel-batch"],
    ["tab-proof", "panel-proof"],
  ];
  for (const [tId, pId] of tabs) {
    const active = tId === tabId;
    el(tId).classList.toggle("is-active", active);
    el(tId).setAttribute("aria-selected", String(active));
    el(pId).hidden = !active;
  }
}

async function init() {
  const resp = await fetch("/api/overview");
  const overview = await resp.json();
  state.presets = overview.presets || [];
  state.baselines = overview.top_sensor_baselines || [];

  const meta = overview.metadata;
  el("model-pill").textContent = `Model Ready · ${meta.feature_count_retained}/${meta.feature_count_raw} Sensors · Test Cost ${meta.test_metrics_tuned.total_cost.toLocaleString()}`;

  renderFleetQueue();
  renderManualInputs();
  renderKpis(overview.kpis);
  renderLedger(overview.ledger);

  el("tab-single").addEventListener("click", () => activateTab("tab-single", "panel-single"));
  el("tab-batch").addEventListener("click", () => activateTab("tab-batch", "panel-batch"));
  el("tab-proof").addEventListener("click", () => activateTab("tab-proof", "panel-proof"));

  el("threshold-input").addEventListener("input", (e) => {
    el("threshold-display").textContent = `${Number(e.target.value).toFixed(1)}%`;
  });

  el("blind-mode").addEventListener("change", (e) => {
    state.blindMode = Boolean(e.target.checked);
    renderFleetQueue();
    if (state.lastBatchResult) {
      renderBatchTable(state.lastBatchResult);
    }
    const truth = el("ground-truth-banner");
    if (state.blindMode) {
      truth.hidden = true;
    }
  });

  el("approve-inspect-btn").addEventListener("click", () => submitDecision("APPROVED_INSPECTION"));
  el("clear-service-btn").addEventListener("click", () => submitDecision("CLEARED_SERVICE"));

  el("reset-btn").addEventListener("click", async () => {
    const data = await apiPost("/api/ledger/reset", {});
    renderKpis(data.kpis);
    renderLedger(data.ledger);
    state.currentLogId = null;
    el("hitl-status-text").textContent = "Ledger cleared. Score any truck to record new inspections.";
    announce("Workshop triage ledger cleared.");
  });

  el("sim-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = el("manual-submit-btn");
    btn.disabled = true;
    try {
      const cfg = getThresholdsAndCosts();
      const sensors = {};
      for (const item of state.baselines.slice(0, 4)) {
        const inp = el(`manual-${item.sensor}`);
        if (inp && inp.value !== "") {
          sensors[item.sensor] = Number(inp.value);
        }
      }
      const data = await apiPost("/api/predict/manual", { truck_id: "MANUAL-SIM", sensors, ...cfg });
      renderKpis(data.kpis);
      renderLedger(data.ledger);
      if (data.results.length > 0) {
        renderActiveResult(data.results[0], data.latency_ms);
      }
    } finally {
      btn.disabled = false;
    }
  });

  el("csv-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fileInput = el("csv-file-input");
    const errEl = el("csv-error");
    errEl.hidden = true;

    const file = fileInput.files && fileInput.files[0];
    if (!file) {
      fileInput.setCustomValidity("Please choose a CSV file or click Load Built-In 12-Truck Benchmark Batch.");
      errEl.textContent = "Please choose a CSV file first or use the built-in 12-truck benchmark batch button.";
      errEl.hidden = false;
      fileInput.focus();
      return;
    }
    fileInput.setCustomValidity("");

    const submitBtn = el("csv-submit-btn");
    submitBtn.disabled = true;
    try {
      const csvText = await file.text();
      const cfg = getThresholdsAndCosts();
      const data = await apiPost("/api/predict/csv", { csv_text: csvText, ...cfg });
      state.lastBatchResult = data.results;
      renderBatchTable(data.results);
      renderKpis(data.kpis);
      renderLedger(data.ledger);
      announce(`Scored ${data.count} rows from ${file.name} in ${data.latency_ms} ms.`);
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    } finally {
      submitBtn.disabled = false;
    }
  });

  el("csv-file-input").addEventListener("input", (e) => {
    e.target.setCustomValidity("");
    el("csv-error").hidden = true;
  });

  el("csv-sample-btn").addEventListener("click", async () => {
    const errEl = el("csv-error");
    errEl.hidden = true;
    const btn = el("csv-sample-btn");
    btn.disabled = true;
    try {
      const cfg = getThresholdsAndCosts();
      const data = await apiPost("/api/predict/preset_batch", cfg);
      state.lastBatchResult = data.results;
      renderBatchTable(data.results);
      renderKpis(data.kpis);
      renderLedger(data.ledger);
      announce(`Scored ${data.count} held-out fleet trucks in one batch (${data.latency_ms} ms).`);
    } finally {
      btn.disabled = false;
    }
  });
}

window.addEventListener("DOMContentLoaded", init);
