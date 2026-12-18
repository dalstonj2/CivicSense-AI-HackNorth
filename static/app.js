let currentAnalysis = null;
let currentText = "";
let currentDuplicateOf = null;

const themeToggle = document.querySelector("#theme-toggle");
if (themeToggle) {
  const setTheme = (theme) => {
    const isDark = theme === "dark";
    document.documentElement.dataset.theme = theme;
    themeToggle.setAttribute("aria-pressed", String(isDark));
    themeToggle.setAttribute("aria-label", `Switch to ${isDark ? "light" : "dark"} theme`);
    themeToggle.querySelector(".theme-toggle-icon").textContent = isDark ? "☀" : "☾";
    themeToggle.querySelector("[data-theme-label]").textContent = `${isDark ? "Light" : "Dark"} theme`;
    try {
      localStorage.setItem("civicsense-theme", theme);
    } catch (error) {
      console.warn("Could not save the CivicSense theme preference", error);
    }
  };

  setTheme(document.documentElement.dataset.theme === "dark" ? "dark" : "light");
  themeToggle.addEventListener("click", () => {
    setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  });
}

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

/* Floating Assistant */
const assistantToggle = document.querySelector("#assistant-toggle");
if (assistantToggle) {
  const assistant = document.querySelector(".assistant");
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
    assistant.classList.toggle("is-open", open);
    assistant.classList.toggle("is-dismissed", !open);
    assistantToggle.setAttribute("aria-expanded", String(open));
    if (open) assistantInput.focus();
  };

  const sendAssistantMessage = async (message) => {
    const trimmed = message.trim();
    if (!trimmed) return;
    appendMessage(trimmed, "assistant-user");
    assistantInput.value = "";
    assistantForm.querySelector("button").disabled = true;
    assistantMode.textContent = "Thinking…";
    try {
      const result = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message: trimmed, history: history.slice(-6) }),
      });
      appendMessage(result.answer, "assistant-response");
      history.push({ role: "user", content: trimmed }, { role: "assistant", content: result.answer });
      assistantMode.textContent = result.mode === "ai"
        ? `AI response · ${result.model || "configured provider"}`
        : "Local data answer · grounded in SQLite register";
    } catch (error) {
      appendMessage("I couldn't reach the assistant service. Please try again.", "assistant-response");
      assistantMode.textContent = "Assistant request failed";
      console.error("CivicSense assistant request failed", error);
    } finally {
      assistantForm.querySelector("button").disabled = false;
      assistantInput.focus();
    }
  };

  assistant.addEventListener("mouseenter", () => {
    assistant.classList.remove("is-dismissed");
    assistantToggle.setAttribute("aria-expanded", "true");
  });
  assistant.addEventListener("focusin", () => {
    assistant.classList.remove("is-dismissed");
    assistantToggle.setAttribute("aria-expanded", "true");
  });
  assistant.addEventListener("mouseleave", () => {
    if (!assistant.classList.contains("is-open")) {
      assistantToggle.setAttribute("aria-expanded", "false");
    }
  });
  assistant.addEventListener("focusout", () => {
    window.setTimeout(() => {
      if (!assistant.matches(":focus-within") && !assistant.matches(":hover") && !assistant.classList.contains("is-open")) {
        assistantToggle.setAttribute("aria-expanded", "false");
        assistant.classList.add("is-dismissed");
      }
    }, 0);
  });
  assistantToggle.addEventListener("click", () => setOpen(!assistant.classList.contains("is-open")));
  document.querySelector("#assistant-close").addEventListener("click", () => setOpen(false));
  document.querySelectorAll(".assistant-chip").forEach((chip) => {
    chip.addEventListener("click", () => sendAssistantMessage(chip.dataset.ask || ""));
  });
  assistantForm.addEventListener("submit", (event) => {
    event.preventDefault();
    sendAssistantMessage(assistantInput.value);
  });
}

const logoutButton = document.querySelector("#logout-button");
if (logoutButton) {
  logoutButton.addEventListener("click", async () => {
    try {
      const response = await fetch("/api/auth/logout", { method: "POST" });
      if (!response.ok) throw new Error(await response.text());
      window.location.assign("/login");
    } catch (error) {
      console.error("CivicSense logout failed", error);
      alert("Could not sign out. Please try again.");
    }
  });
}

const authForm = document.querySelector("#auth-form");
if (authForm) {
  const roleSelect = document.querySelector("#auth-role");
  const adminKeyField = document.querySelector("#admin-key-field");
  const adminKeyInput = document.querySelector("#auth-admin-key");
  const feedback = document.querySelector("#auth-feedback");
  const submitButton = authForm.querySelector('button[type="submit"]');

  const updateAdminKeyField = () => {
    if (!roleSelect || !adminKeyField || !adminKeyInput) return;
    const needsKey = roleSelect.value === "admin";
    adminKeyField.hidden = !needsKey;
    adminKeyInput.required = needsKey;
  };

  roleSelect?.addEventListener("change", updateAdminKeyField);
  updateAdminKeyField();

  authForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    feedback.textContent = "";
    submitButton.disabled = true;
    const mode = authForm.dataset.mode;
    const payload = {
      email: authForm.elements.namedItem("email").value,
      password: authForm.elements.namedItem("password").value,
    };
    if (mode === "register") {
      payload.name = authForm.elements.namedItem("name").value;
      payload.role = roleSelect.value;
      payload.admin_key = adminKeyInput.value || null;
    }
    try {
      const response = await fetch(`/api/auth/${mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Authentication failed.");
      window.location.assign("/");
    } catch (error) {
      feedback.textContent = error.message || "Authentication failed. Please try again.";
    } finally {
      submitButton.disabled = false;
    }
  });
}

/* Triage Page */
const analyzeButton = document.querySelector("#analyze-button");
if (analyzeButton) {
  const petitionInput = document.querySelector("#petition-text");
  const charCount = document.querySelector("#char-count");
  const statusPill = document.querySelector("#status");

  const setStatus = (label, state) => {
    statusPill.textContent = label;
    statusPill.dataset.state = state;
  };

  const updateCharCount = () => {
    charCount.textContent = `${petitionInput.value.trim().length} chars`;
  };
  petitionInput.addEventListener("input", updateCharCount);

  document.querySelectorAll(".preset-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      petitionInput.value = chip.dataset.sample || "";
      if (chip.dataset.ward) {
        const wardSelect = document.querySelector("#ward");
        if (Array.from(wardSelect.options).some((option) => option.value === chip.dataset.ward)) {
          wardSelect.value = chip.dataset.ward;
        }
      }
      updateCharCount();
      petitionInput.focus();
    });
  });

  analyzeButton.addEventListener("click", async () => {
    currentText = petitionInput.value.trim();
    if (currentText.length < 12) {
      setStatus("Min 12 chars", "error");
      return;
    }
    analyzeButton.disabled = true;
    const routeButton = document.querySelector("#route-button");
    routeButton.textContent = "Route to Register";
    setStatus("Analyzing…", "analyzing");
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
      const pct = Math.round(currentAnalysis.department_confidence * 100);
      document.querySelector("#confidence").textContent = `${pct}%`;
      const confidenceBar = document.querySelector("#confidence-bar");
      if (confidenceBar) confidenceBar.style.width = `${pct}%`;
      document.querySelector("#engine-source").textContent =
        `${currentAnalysis.classifier_source} · summary: ${currentAnalysis.summary_source}`;
      setStatus("Complete", "complete");
      document.querySelector("#duplicates").innerHTML = payload.duplicates?.length
        ? `<p class="eyebrow">Similar Complaints Radar</p>` + payload.duplicates.map((item) =>
            `<div class="duplicate-item"><b>${escapeHtml(item.id)}</b> · ${escapeHtml(item.department)} · <strong>${Math.round(item.score * 100)}% match</strong><br>${escapeHtml(item.summary)}</div>`
          ).join("")
        : `<p class="eyebrow">No duplicate matches above threshold</p>`;
    } catch (error) {
      setStatus("Failed", "error");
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
      setStatus(`Routed · ${result.record.reference}`, "routed");
      button.textContent = `Routed (${result.record.reference})`;
    } catch (error) {
      setStatus("Route failed", "error");
      alert(error.message);
    } finally {
      button.disabled = false;
    }
  });
}

/* Register Page */
const petitionRows = document.querySelector("#petition-rows");
if (petitionRows) {
  let departmentChart = null;
  let currentPage = 0;
  const pageSize = 10;
  let totalMatches = 0;

  const loadDashboard = async () => {
    try {
      const dashboard = await api("/api/dashboard");
      document.querySelector("#dashboard-metrics").innerHTML =
        `<div class="metric"><strong>${dashboard.total}</strong><span>Total</span></div>` +
        `<div class="metric"><strong>${dashboard.pending}</strong><span>Pending</span></div>` +
        `<div class="metric"><strong>${dashboard.in_progress}</strong><span>In Progress</span></div>` +
        `<div class="metric"><strong>${dashboard.resolved}</strong><span>Resolved</span></div>` +
        `<div class="metric"><strong>${dashboard.high_priority}</strong><span>High Priority</span></div>`;
      if (window.Chart) {
        if (departmentChart) departmentChart.destroy();
        departmentChart = new Chart(document.querySelector("#department-chart"), {
          type: "bar",
          data: {
            labels: Object.keys(dashboard.department_counts),
            datasets: [{
              label: "Petitions",
              data: Object.values(dashboard.department_counts),
              backgroundColor: "#0a3d2d",
              borderRadius: 5,
            }],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
              x: { grid: { display: false }, ticks: { font: { size: 10 } } },
              y: { beginAtZero: true, ticks: { precision: 0, font: { size: 10 } } },
            },
          },
        });
      }
    } catch (error) {
      console.error("Failed to load dashboard metrics", error);
    }
  };

  const loadRegister = async () => {
    const search = document.querySelector("#register-search").value.trim();
    const department = document.querySelector("#register-department").value;
    const status = document.querySelector("#register-status")?.value || "all";
    const params = new URLSearchParams({
      limit: String(pageSize),
      offset: String(currentPage * pageSize),
    });
    if (department && department !== "all") params.set("department", department);
    if (status && status !== "all") params.set("status", status);
    if (search) params.set("q", search);

    const payload = await api(`/api/petitions?${params.toString()}`);
    totalMatches = payload.total ?? payload.petitions.length;
    const totalPages = Math.max(1, Math.ceil(totalMatches / pageSize));
    if (currentPage >= totalPages) {
      currentPage = totalPages - 1;
    }

    petitionRows.innerHTML = payload.petitions.length
      ? payload.petitions.map((row) => `
        <tr>
          <td><button class="detail-link" data-detail-id="${Number(row.id)}" type="button">${escapeHtml(row.reference)}</button></td>
          <td>${escapeHtml(row.summary || row.text)}</td>
          <td><span class="badge">${escapeHtml(row.department)}</span></td>
          <td><span class="badge badge-${escapeHtml(row.urgency)}">${escapeHtml(row.urgency)}</span></td>
          <td><select data-petition-id="${Number(row.id)}">
            ${["Pending", "In Progress", "Resolved"].map((itemStatus) =>
              `<option value="${itemStatus}" ${row.status === itemStatus ? "selected" : ""}>${itemStatus}</option>`
            ).join("")}
          </select></td>
        </tr>`).join("")
      : `<tr><td colspan="5" style="text-align:center;padding:24px;color:var(--muted)">No petitions match the current filters.</td></tr>`;

    const startRow = totalMatches ? currentPage * pageSize + 1 : 0;
    const endRow = Math.min(totalMatches, (currentPage + 1) * pageSize);
    document.querySelector("#register-count").textContent =
      `Showing ${startRow}–${endRow} of ${totalMatches} petitions`;
    document.querySelector("#page-indicator").textContent = `Page ${currentPage + 1} / ${totalPages}`;
    document.querySelector("#prev-page").disabled = currentPage <= 0;
    document.querySelector("#next-page").disabled = currentPage + 1 >= totalPages;
  };

  const resetAndLoad = () => {
    currentPage = 0;
    loadRegister();
  };

  document.querySelector("#register-search").addEventListener("input", resetAndLoad);
  document.querySelector("#register-department").addEventListener("change", resetAndLoad);
  document.querySelector("#register-status")?.addEventListener("change", resetAndLoad);
  document.querySelector("#prev-page").addEventListener("click", () => {
    if (currentPage > 0) {
      currentPage -= 1;
      loadRegister();
    }
  });
  document.querySelector("#next-page").addEventListener("click", () => {
    if ((currentPage + 1) * pageSize < totalMatches) {
      currentPage += 1;
      loadRegister();
    }
  });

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
        <div><dt>Duplicate Of</dt><dd>${escapeHtml(petition.duplicate_of || "None")}</dd></div>
        <div style="grid-column:1/-1"><dt>Petition</dt><dd>${escapeHtml(petition.text)}</dd></div>
        <div style="grid-column:1/-1"><dt>AI Summary</dt><dd>${escapeHtml(petition.summary || "")}</dd></div>
      </dl>`;
    document.querySelector("#petition-detail").showModal();
  });

  document.querySelector("#detail-close").addEventListener("click", () =>
    document.querySelector("#petition-detail").close()
  );

  loadDashboard();
  loadRegister();
}

/* Ward Settings */
const wardForm = document.querySelector("#ward-form");
if (wardForm) {
  const wardList = document.querySelector("#wards-list");
  const feedback = document.querySelector("#ward-feedback");
  const errorMessage = (error) => {
    try {
      return JSON.parse(error.message).detail || error.message;
    } catch {
      return error.message;
    }
  };

  const loadWards = async () => {
    try {
      const { wards } = await api("/api/wards");
      wardList.innerHTML = wards.map((ward) => {
        const petitionCount = Number(ward.petition_count);
        const disabled = petitionCount > 0 || wards.length <= 1;
        const reason = petitionCount > 0
          ? `${petitionCount} petition${petitionCount === 1 ? "" : "s"} use this ward`
          : wards.length <= 1 ? "At least one ward must remain" : "Remove ward";
        return `
          <div class="ward-settings-row">
            <div>
              <strong>${escapeHtml(ward.name)}</strong>
              <span>${escapeHtml(ward.code)} · ${Number(ward.lat).toFixed(4)}, ${Number(ward.lng).toFixed(4)}</span>
            </div>
            <div class="ward-settings-actions">
              <small>${petitionCount} petition${petitionCount === 1 ? "" : "s"}</small>
              <button class="secondary-btn" type="button" data-remove-ward="${escapeHtml(ward.code)}" title="${escapeHtml(reason)}" ${disabled ? "disabled" : ""}>Remove</button>
            </div>
          </div>`;
      }).join("");
    } catch (error) {
      feedback.textContent = errorMessage(error);
      console.error("Could not load ward settings", error);
    }
  };

  wardForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(wardForm);
    const submitButton = wardForm.querySelector('button[type="submit"]');
    submitButton.disabled = true;
    feedback.textContent = "";
    try {
      await api("/api/wards", {
        method: "POST",
        body: JSON.stringify({
          code: formData.get("code"),
          name: formData.get("name"),
          lat: Number(formData.get("lat")),
          lng: Number(formData.get("lng")),
        }),
      });
      wardForm.reset();
      feedback.textContent = "Ward added.";
      await loadWards();
    } catch (error) {
      feedback.textContent = errorMessage(error);
    } finally {
      submitButton.disabled = false;
    }
  });

  wardList.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-remove-ward]");
    if (!button || button.disabled) return;
    const code = button.dataset.removeWard;
    if (!window.confirm(`Remove ward ${code}?`)) return;
    button.disabled = true;
    feedback.textContent = "";
    try {
      await api(`/api/wards/${encodeURIComponent(code)}`, { method: "DELETE" });
      feedback.textContent = `Ward ${code} removed.`;
      await loadWards();
    } catch (error) {
      feedback.textContent = errorMessage(error);
      button.disabled = false;
    }
  });

  loadWards();
}

/* Map Page */
const wardGrid = document.querySelector("#ward-grid");
if (wardGrid) {
  Promise.all([api("/api/petitions?limit=2000"), api("/api/wards")]).then(([payload, wardPayload]) => {
    const wardStats = {};
    const wardNames = {};
    wardPayload.wards.forEach((ward) => {
      wardNames[ward.code] = ward.name;
      wardStats[ward.code] = {
        code: ward.code,
        ward: ward.name,
        lat: ward.lat,
        lng: ward.lng,
        count: 0,
        highPriority: 0,
        pending: 0,
      };
    });
    payload.petitions.forEach((row) => {
      const entry = wardStats[row.ward] || {
        code: row.ward,
        ward: wardNames[row.ward] || row.ward,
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
      const map = L.map("leaflet-map").setView([13.045, 80.235], 12);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap",
      }).addTo(map);
      Object.values(wardStats).forEach((entry) => {
        if (entry.lat && entry.lng) {
          L.circleMarker([entry.lat, entry.lng], {
            radius: Math.min(28, Math.max(10, Math.sqrt(entry.count) * 2.8)),
            color: "#0a3d2d",
            weight: 2,
            fillColor: entry.highPriority > 0 ? "#c8a44d" : "#0a3d2d",
            fillOpacity: 0.55,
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
      <div class="ward-card"><strong>${escapeHtml(entry.ward)}</strong><span>${entry.count} petitions</span></div>
    `).join("");
    const max = Math.max(...sortedWards.map((entry) => entry.count), 1);
    document.querySelector("#ward-density").innerHTML = sortedWards.map((entry) => `
      <div class="density-row"><span><b>${escapeHtml(entry.ward)}</b><b>${entry.count} (${entry.highPriority} high)</b></span>
      <div class="density-bar"><i style="width:${entry.count / max * 100}%"></i></div></div>
    `).join("");
  });
}

/* Evaluation Page */
const runEvaluation = document.querySelector("#run-evaluation");
if (runEvaluation) {
  const renderEvaluation = (run) => {
    document.querySelector("#evaluation-empty").hidden = true;
    document.querySelector("#evaluation-result").hidden = false;
    const metric = (label, value) => `<div class="metric"><strong>${value == null ? "Not tested" : `${Math.round(value * 100)}%`}</strong><span>${escapeHtml(label)}</span></div>`;
    document.querySelector("#metrics").innerHTML =
      metric("English accuracy", run.overall_accuracy) +
      metric("Urgency agreement", run.urgency_agreement) +
      metric("Multilingual raw", run.multilingual_accuracy) +
      metric("Cross-lang dup F1", run.multilingual_duplicate_f1_score) +
      metric("Duplicate F1", run.duplicate_f1_score) +
      `<div class="metric"><strong>${Number(run.processing_time_seconds || 0)}s</strong><span>Runtime</span></div>`;
    document.querySelector("#model-note").textContent = run.model_note;
    const departmentRows = JSON.parse(run.department_rows_json || "[]");
    document.querySelector("#department-accuracy").innerHTML = departmentRows.map((row) =>
      `<div class="accuracy-row"><span>${escapeHtml(row.department)}</span><div class="density-bar"><i style="width:${row.accuracy * 100}%"></i></div><b>${Math.round(row.accuracy * 100)}%</b></div>`
    ).join("");
    const failures = JSON.parse(run.failures_json || "[]");
    document.querySelector("#failure-list").innerHTML = failures.length ? failures.map((row) =>
      `<div class="failure"><b>${escapeHtml(row.id)}</b> · Expected: ${escapeHtml(row.expected_department)} / ${escapeHtml(row.expected_urgency)} → Got: ${escapeHtml(row.predicted_department)} / ${escapeHtml(row.predicted_urgency)}<br>${escapeHtml(row.reason || "")}</div>`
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
      runEvaluation.textContent = "Run Evaluation";
    }
  });
}
