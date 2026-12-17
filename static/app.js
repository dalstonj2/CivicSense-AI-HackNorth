let currentAnalysis = null;
let currentText = "";
let currentDuplicateOf = null;

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

const assistantToggle = document.querySelector("#assistant-toggle");
if (assistantToggle) {
  const assistantPanel = document.querySelector("#assistant-panel");
  const assistantMessages = document.querySelector("#assistant-messages");
  const assistantInput = document.querySelector("#assistant-input");
  const assistantForm = document.querySelector("#assistant-form");
  const assistantMode = document.querySelector("#assistant-mode");
  const history = [];

  const appendMessage = (content, className) => {
    const message = document.createElement("p");
    message.className = `assistant-message ${className}`;
    message.textContent = content;
    assistantMessages.append(message);
    assistantMessages.scrollTop = assistantMessages.scrollHeight;
  };

  const setOpen = (open) => {
    assistantPanel.hidden = !open;
    assistantToggle.setAttribute("aria-expanded", String(open));
    if (open) assistantInput.focus();
  };

  assistantToggle.addEventListener("click", () => setOpen(assistantPanel.hidden));
  document.querySelector("#assistant-close").addEventListener("click", () => setOpen(false));
  assistantForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = assistantInput.value.trim();
    if (!message) return;

    appendMessage(message, "assistant-user");
    assistantInput.value = "";
    assistantForm.querySelector("button").disabled = true;
    assistantMode.textContent = "Thinking…";
    try {
      const result = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message, history: history.slice(-6) }),
      });
      appendMessage(result.answer, "assistant-response");
      history.push({ role: "user", content: message }, { role: "assistant", content: result.answer });
      assistantMode.textContent = result.mode === "ai"
        ? `AI response · ${result.model || "configured provider"}`
        : "Local data answer · AI provider unavailable or not configured";
    } catch (error) {
      appendMessage("I couldn't reach the assistant service. Please try again.", "assistant-response");
      assistantMode.textContent = "Assistant request failed";
      console.error("CivicSense assistant request failed", error);
    } finally {
      assistantForm.querySelector("button").disabled = false;
      assistantInput.focus();
    }
  });
}

const analyzeButton = document.querySelector("#analyze-button");
if (analyzeButton) {
  analyzeButton.addEventListener("click", async () => {
    currentText = document.querySelector("#petition-text").value.trim();
    if (currentText.length < 12) {
      document.querySelector("#status").textContent = "Text required";
      return;
    }
    analyzeButton.disabled = true;
    const routeButton = document.querySelector("#route-button");
    routeButton.textContent = "Route to register";
    document.querySelector("#status").textContent = "Analyzing";
    try {
      const payload = await api("/api/triage", {
        method: "POST",
        body: JSON.stringify({ text: currentText, ward: document.querySelector("#ward").value }),
      });
      currentAnalysis = payload.analysis;
      currentDuplicateOf = payload.duplicates?.[0]?.id || null;
      document.querySelector("#result-empty").hidden = true;
      document.querySelector("#result").hidden = false;
      document.querySelector("#department").value = currentAnalysis.department;
      document.querySelector("#urgency").value = currentAnalysis.urgency;
      document.querySelector("#summary").textContent = currentAnalysis.summary;
      document.querySelector("#reason").textContent = currentAnalysis.urgency_reason;
      document.querySelector("#language").textContent = currentAnalysis.detected_language;
      document.querySelector("#confidence").textContent = `${Math.round(currentAnalysis.department_confidence * 100)}%`;
      document.querySelector("#engine-source").textContent =
        `${currentAnalysis.classifier_source} · summary: ${currentAnalysis.summary_source}`;
      document.querySelector("#status").textContent = "Complete";
      document.querySelector("#duplicates").innerHTML = payload.duplicates?.length
        ? `<p class="eyebrow">Similar complaints</p>` + payload.duplicates.map((item) =>
            `<div class="duplicate-item"><b>${escapeHtml(item.id)}</b> · ${escapeHtml(item.department)} · ${Math.round(item.score * 100)}%<br>${escapeHtml(item.summary)}</div>`
          ).join("")
        : `<p class="eyebrow">No duplicate matches above threshold</p>`;
    } catch (error) {
      document.querySelector("#status").textContent = "Could not analyze";
      alert(error.message);
    } finally {
      analyzeButton.disabled = false;
    }
  });

  document.querySelector("#route-button").addEventListener("click", async () => {
    if (!currentAnalysis) return;
    const button = document.querySelector("#route-button");
    button.disabled = true;
    try {
      const result = await api("/api/petitions", {
        method: "POST",
        body: JSON.stringify({
          text: currentText,
          summary: currentAnalysis.summary,
          department: document.querySelector("#department").value,
          urgency: document.querySelector("#urgency").value,
          urgency_reason: currentAnalysis.urgency_reason,
          detected_language: currentAnalysis.detected_language,
          ward: document.querySelector("#ward").value,
          source: "text",
          classifier_source: currentAnalysis.classifier_source,
          duplicate_of: currentDuplicateOf,
        }),
      });
      document.querySelector("#status").textContent = `Routed (${result.record.reference})`;
      button.textContent = "Routed to register";
    } catch (error) {
      document.querySelector("#status").textContent = "Could not route";
      alert(error.message);
    } finally {
      button.disabled = false;
    }
  });
}

const petitionRows = document.querySelector("#petition-rows");
if (petitionRows) {
  let departmentChart = null;
  const loadDashboard = async () => {
    try {
      const dashboard = await api("/api/dashboard");
      document.querySelector("#dashboard-metrics").innerHTML =
        `<div class="metric"><strong>${dashboard.total}</strong><span>Total petitions</span></div>` +
        `<div class="metric"><strong>${dashboard.pending}</strong><span>Pending</span></div>` +
        `<div class="metric"><strong>${dashboard.in_progress}</strong><span>In progress</span></div>` +
        `<div class="metric"><strong>${dashboard.resolved}</strong><span>Resolved</span></div>` +
        `<div class="metric"><strong>${dashboard.high_priority}</strong><span>High priority</span></div>`;
      if (window.Chart) {
        if (departmentChart) departmentChart.destroy();
        departmentChart = new Chart(document.querySelector("#department-chart"), {
          type: "bar",
          data: {
            labels: Object.keys(dashboard.department_counts),
            datasets: [{ label: "Petitions", data: Object.values(dashboard.department_counts), backgroundColor: "#0a3d2d" }],
          },
          options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
        });
      }
    } catch (error) {
      console.error("Failed to load dashboard metrics", error);
    }
  };
  loadDashboard();

  const loadRegister = async () => {
    const search = document.querySelector("#register-search").value.trim();
    const department = document.querySelector("#register-department").value;
    const params = new URLSearchParams();
    if (department && department !== "all") params.set("department", department);
    if (search) params.set("q", search);
    const payload = await api(`/api/petitions?${params.toString()}`);
    petitionRows.innerHTML = payload.petitions.map((row) => `
      <tr>
        <td><button class="detail-link" data-detail-id="${Number(row.id)}" type="button">${escapeHtml(row.reference)}</button></td><td>${escapeHtml(row.summary || row.text)}</td>
        <td>${escapeHtml(row.department)}</td><td>${escapeHtml(row.urgency)}</td>
        <td><select data-petition-id="${Number(row.id)}">
          ${["Pending", "In Progress", "Resolved"].map((status) =>
            `<option value="${status}" ${row.status === status ? "selected" : ""}>${status}</option>`
          ).join("")}
        </select></td>
      </tr>`).join("");
  };
  document.querySelector("#register-search").addEventListener("input", loadRegister);
  document.querySelector("#register-department").addEventListener("change", loadRegister);
  petitionRows.addEventListener("change", async (event) => {
    if (event.target.matches("select[data-petition-id]")) {
      try {
        await api(`/api/petitions/${event.target.dataset.petitionId}`, {
          method: "PATCH",
          body: JSON.stringify({ status: event.target.value }),
        });
        await loadDashboard();
      } catch (error) {
        alert(error.message);
      }
    }
  });
  petitionRows.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-detail-id]");
    if (!button) return;
    const { petition } = await api(`/api/petitions/${button.dataset.detailId}`);
    document.querySelector("#detail-content").innerHTML = `
      <dl class="detail-grid">
        <div><dt>Reference</dt><dd>${escapeHtml(petition.reference)}</dd></div>
        <div><dt>Status</dt><dd>${escapeHtml(petition.status)}</dd></div>
        <div><dt>Department</dt><dd>${escapeHtml(petition.department)}</dd></div>
        <div><dt>Urgency</dt><dd>${escapeHtml(petition.urgency)}</dd></div>
        <div><dt>Ward</dt><dd>${escapeHtml(petition.ward)}</dd></div>
        <div><dt>Submitted</dt><dd>${escapeHtml(petition.created_at)}</dd></div>
        <div style="grid-column:1/-1"><dt>Petition</dt><dd>${escapeHtml(petition.text)}</dd></div>
        <div style="grid-column:1/-1"><dt>AI summary</dt><dd>${escapeHtml(petition.summary || "")}</dd></div>
      </dl>`;
    document.querySelector("#petition-detail").showModal();
  });
  document.querySelector("#detail-close").addEventListener("click", () =>
    document.querySelector("#petition-detail").close()
  );
  loadRegister();
}

const wardGrid = document.querySelector("#ward-grid");
if (wardGrid) {
  api("/api/petitions").then((payload) => {
    const wardStats = {};
    payload.petitions.forEach((row) => {
      const entry = wardStats[row.ward] || {
        ward: row.ward,
        lat: row.lat,
        lng: row.lng,
        count: 0,
        highPriority: 0,
        pending: 0,
      };
      entry.count += 1;
      if (row.urgency === "critical" || row.urgency === "high") entry.highPriority += 1;
      if (row.status === "Pending" || row.status === "routed" || row.status === "received") entry.pending += 1;
      if (!entry.lat && row.lat) { entry.lat = row.lat; entry.lng = row.lng; }
      wardStats[row.ward] = entry;
    });
    if (window.L && document.querySelector("#leaflet-map")) {
      const map = L.map("leaflet-map").setView([13.05, 80.23], 11);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap",
      }).addTo(map);
      Object.values(wardStats).forEach((entry) => {
        if (entry.lat && entry.lng) {
          L.circleMarker([entry.lat, entry.lng], {
            radius: Math.min(26, Math.max(8, Math.sqrt(entry.count) * 2.5)),
            color: "#0a3d2d",
            fillColor: entry.highPriority > 0 ? "#b39b56" : "#0a3d2d",
            fillOpacity: 0.45,
          })
            .bindPopup(
              `<b>${escapeHtml(entry.ward)}</b><br>${entry.count} petitions<br>${entry.highPriority} high priority · ${entry.pending} pending`
            )
            .addTo(map);
        }
      });
    }
    const sortedWards = Object.values(wardStats).sort((a, b) => b.count - a.count);
    wardGrid.innerHTML = sortedWards.map((entry) => `
      <div class="ward-card"><strong>${escapeHtml(entry.ward)}</strong><span>${entry.count} petition${entry.count === 1 ? "" : "s"}</span></div>
    `).join("");
    const max = Math.max(...sortedWards.map((entry) => entry.count), 1);
    document.querySelector("#ward-density").innerHTML = sortedWards.map((entry) => `
      <div class="density-row"><span><b>${escapeHtml(entry.ward)}</b><b>${entry.count}</b></span>
      <div class="density-bar"><i style="width:${entry.count / max * 100}%"></i></div></div>
    `).join("");
  });
}

const runEvaluation = document.querySelector("#run-evaluation");
if (runEvaluation) {
  const renderEvaluation = (run) => {
    document.querySelector("#evaluation-empty").hidden = true;
    document.querySelector("#evaluation-result").hidden = false;
    const metric = (label, value) => `<div class="metric"><strong>${value == null ? "Not tested" : `${Math.round(value * 100)}%`}</strong><span>${escapeHtml(label)}</span></div>`;
    document.querySelector("#metrics").innerHTML =
      metric("Overall accuracy", run.overall_accuracy) +
      metric("Urgency agreement", run.urgency_agreement) +
      metric("Raw multilingual classification", run.multilingual_accuracy) +
      metric("Cross-language duplicate F1", run.multilingual_duplicate_f1_score) +
      metric("Duplicate recall", run.duplicate_recall) +
      metric("Duplicate precision", run.duplicate_precision) +
      metric("Duplicate F1", run.duplicate_f1_score) +
      metric("Precision", run.precision || 0) +
      metric("Recall", run.recall || 0) +
      metric("F1 score", run.f1_score || 0) +
      metric("Urgency F1", run.urgency_f1_score) +
      `<div class="metric"><strong>${Number(run.processing_time_seconds || 0)}s</strong><span>Processing time</span></div>`;
    document.querySelector("#model-note").textContent = run.model_note;
    const departmentRows = JSON.parse(run.department_rows_json || "[]");
    document.querySelector("#department-accuracy").innerHTML = departmentRows.map((row) =>
      `<div class="accuracy-row"><span>${escapeHtml(row.department)}</span><div class="density-bar"><i style="width:${row.accuracy * 100}%"></i></div><b>${Math.round(row.accuracy * 100)}%</b></div>`
    ).join("");
    const failures = JSON.parse(run.failures_json || "[]");
    document.querySelector("#failure-list").innerHTML = failures.length ? failures.map((row) =>
      `<div class="failure"><b>${escapeHtml(row.id)}</b> · ${escapeHtml(row.expected_department)} / ${escapeHtml(row.expected_urgency)}<br>${escapeHtml(row.reason || "")}</div>`
    ).join("") : "<p>No failures in this run.</p>";
  };
  api("/api/evaluation/latest").then(({ evaluation }) => {
    if (evaluation) renderEvaluation(evaluation);
  }).catch(() => {});
  runEvaluation.addEventListener("click", async () => {
    runEvaluation.disabled = true;
    runEvaluation.textContent = "Running…";
    try {
      const run = await api("/api/evaluation", { method: "POST" });
      renderEvaluation(run);
    } catch (error) {
      alert(error.message);
    } finally {
      runEvaluation.disabled = false;
      runEvaluation.textContent = "Run evaluation";
    }
  });
}
