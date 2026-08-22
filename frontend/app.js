const API = ""; // same-origin, FastAPI serves this file too

let token = localStorage.getItem("sdli_token") || "";
let role = localStorage.getItem("sdli_role") || "";
let username = localStorage.getItem("sdli_username") || "";

// ---------- helpers ----------
function authHeaders(extra = {}) {
  return token ? { Authorization: `Bearer ${token}`, ...extra } : extra;
}

function showToast(msg, isError = false) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.toggle("error", isError);
  t.classList.remove("hidden");
  setTimeout(() => t.classList.add("hidden"), 3500);
}

function riskBadge(score) {
  let cls = "badge-low", label = "Low";
  if (score >= 0.7) { cls = "badge-high"; label = "High"; }
  else if (score >= 0.4) { cls = "badge-med"; label = "Medium"; }
  return `<span class="badge ${cls}">${label} (${score.toFixed(2)})</span>`;
}

async function api(path, options = {}) {
  const res = await fetch(API + path, options);
  if (res.status === 401) {
    logout();
    throw new Error("Session expired, please log in again.");
  }
  return res;
}

// ---------- auth screen wiring ----------
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(btn.dataset.tab).classList.add("active");
  });
});

document.getElementById("login-tab").addEventListener("submit", async (e) => {
  e.preventDefault();
  const u = document.getElementById("login-username").value;
  const p = document.getElementById("login-password").value;
  const errEl = document.getElementById("login-error");
  errEl.textContent = "";

  try {
    const body = new URLSearchParams({ username: u, password: p });
    const res = await fetch(API + "/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Login failed");
    }
    const data = await res.json();
    token = data.access_token;
    role = data.role;
    username = data.username;
    localStorage.setItem("sdli_token", token);
    localStorage.setItem("sdli_role", role);
    localStorage.setItem("sdli_username", username);
    enterApp();
  } catch (err) {
    errEl.textContent = err.message;
  }
});

document.getElementById("register-tab").addEventListener("submit", async (e) => {
  e.preventDefault();
  const u = document.getElementById("reg-username").value;
  const p = document.getElementById("reg-password").value;
  const r = document.getElementById("reg-role").value;
  const errEl = document.getElementById("register-error");
  const okEl = document.getElementById("register-success");
  errEl.textContent = ""; okEl.textContent = "";

  try {
    const res = await fetch(API + "/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: u, password: p, role: r }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Registration failed");
    }
    okEl.textContent = "Account created. Switch to Login to continue.";
    e.target.reset();
  } catch (err) {
    errEl.textContent = err.message;
  }
});

function logout() {
  token = ""; role = ""; username = "";
  localStorage.clear();
  document.getElementById("app-view").classList.add("hidden");
  document.getElementById("login-view").classList.remove("hidden");
}
document.getElementById("logout-btn").addEventListener("click", logout);

// ---------- nav ----------
document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".view").forEach((v) => v.classList.add("hidden"));
    btn.classList.add("active");
    document.getElementById("view-" + btn.dataset.view).classList.remove("hidden");
    if (btn.dataset.view === "dashboard") loadDashboard();
    if (btn.dataset.view === "documents") loadDocuments();
    if (btn.dataset.view === "audit") loadAudit();
  });
});

function enterApp() {
  document.getElementById("login-view").classList.add("hidden");
  document.getElementById("app-view").classList.remove("hidden");
  document.getElementById("user-name").textContent = username;
  document.getElementById("user-role").textContent = role.replace("_", " ");
  loadDashboard();
}

// ---------- dashboard ----------
async function loadDashboard() {
  try {
    const res = await api("/dashboard/stats", { headers: authHeaders() });
    const s = await res.json();
    document.getElementById("stat-grid").innerHTML = `
      <div class="stat-card"><div class="num">${s.total_documents}</div><div class="label">Total Documents</div></div>
      <div class="stat-card"><div class="num">${s.total_users}</div><div class="label">Users</div></div>
      <div class="stat-card"><div class="num">${s.total_audit_records}</div><div class="label">Audit Records</div></div>
      <div class="stat-card ${s.high_risk_documents > 0 ? "warn" : ""}"><div class="num">${s.high_risk_documents}</div><div class="label">High-Risk Documents</div></div>
      <div class="stat-card ${s.tampered_documents > 0 ? "warn" : ""}"><div class="num">${s.tampered_documents}</div><div class="label">Tampered Documents</div></div>
    `;
    const cats = s.documents_by_category || {};
    const max = Math.max(1, ...Object.values(cats));
    const rows = Object.entries(cats).map(([cat, count]) => `
      <div class="bar-row">
        <div class="bar-label">${cat || "Uncategorized"}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${(count / max) * 100}%"></div></div>
        <div class="bar-count">${count}</div>
      </div>`).join("");
    document.getElementById("category-bars").innerHTML = rows || "<p>No documents uploaded yet.</p>";
  } catch (err) {
    showToast(err.message, true);
  }
}

// ---------- upload ----------
document.getElementById("upload-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fileInput = document.getElementById("upload-file");
  const caseId = document.getElementById("upload-case-id").value;
  const resultEl = document.getElementById("upload-result");
  resultEl.innerHTML = "Uploading, encrypting, and analyzing...";

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  formData.append("case_id", caseId);

  try {
    const res = await api("/documents/upload", {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Upload failed");
    }
    const doc = await res.json();
    const entities = JSON.parse(doc.sensitive_entities || "{}");
    const entityCount = Object.values(entities).reduce((a, v) => a + v.length, 0);
    resultEl.innerHTML = `
      <div class="panel" style="background:#f8fafc; margin-top:12px;">
        <p><b>Uploaded:</b> ${doc.filename}</p>
        <p><b>SHA-256:</b> <span class="mono">${doc.sha256_hash}</span></p>
        <p><b>AI Category:</b> ${doc.category} (${(doc.category_confidence * 100).toFixed(1)}% confidence)</p>
        <p><b>Sensitive entities detected:</b> ${entityCount}</p>
        <p><b>Risk score:</b> ${riskBadge(doc.risk_score)}</p>
      </div>`;
    e.target.reset();
  } catch (err) {
    resultEl.innerHTML = `<p class="error-text">${err.message}</p>`;
  }
});

// ---------- documents ----------
async function loadDocuments() {
  try {
    const res = await api("/documents", { headers: authHeaders() });
    const docs = await res.json();
    const tbody = document.querySelector("#documents-table tbody");
    tbody.innerHTML = docs.map((d) => `
      <tr>
        <td>${d.filename}</td>
        <td>${d.category || "-"}</td>
        <td>${d.case_id || "-"}</td>
        <td>${riskBadge(d.risk_score)}</td>
        <td class="mono">${d.sha256_hash.slice(0, 16)}...</td>
        <td>${d.tampered_flag ? '<span class="badge badge-tampered">Tampered</span>' : '<span class="badge badge-ok">OK</span>'}</td>
        <td>
          <button class="action-btn" onclick="downloadDoc(${d.id})">Download</button>
          <button class="action-btn" onclick="verifyDoc(${d.id})">Verify</button>
          <button class="action-btn" onclick="viewTrail(${d.id}, '${d.filename.replace(/'/g, "")}')">Audit Trail</button>
          ${role === "administrator" ? `<button class="action-btn danger" onclick="tamperDoc(${d.id})">Simulate Tamper</button>` : ""}
        </td>
      </tr>
    `).join("") || `<tr><td colspan="7">No documents yet — upload one to get started.</td></tr>`;
  } catch (err) {
    showToast(err.message, true);
  }
}

async function downloadDoc(id) {
  try {
    const res = await api(`/documents/${id}/download`, { headers: authHeaders() });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(typeof err.detail === "string" ? err.detail : err.detail.message);
    }
    const blob = await res.blob();
    const cd = res.headers.get("Content-Disposition") || "";
    const match = cd.match(/filename="(.+)"/);
    const filename = match ? match[1] : "document";
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = filename; a.click();
    URL.revokeObjectURL(url);
    showToast("Downloaded and integrity-verified successfully.");
  } catch (err) {
    showToast(err.message, true);
  }
}

async function verifyDoc(id) {
  try {
    const res = await api(`/documents/${id}/verify`, { method: "POST", headers: authHeaders() });
    const data = await res.json();
    showToast(data.message, !data.integrity_ok);
    loadDocuments();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function tamperDoc(id) {
  if (!confirm("This will corrupt the stored file to demonstrate tamper detection. Continue?")) return;
  try {
    const res = await api(`/documents/${id}/simulate-tamper`, { method: "POST", headers: authHeaders() });
    const data = await res.json();
    showToast(data.message);
  } catch (err) {
    showToast(err.message, true);
  }
}

// ---------- audit ----------
async function loadAudit() {
  try {
    const res = await api("/audit/all", { headers: authHeaders() });
    if (!res.ok) {
      document.querySelector("#audit-table tbody").innerHTML =
        `<tr><td colspan="6">Only Administrators and Auditors can view the full audit log.</td></tr>`;
      return;
    }
    const records = await res.json();
    document.querySelector("#audit-table tbody").innerHTML = records.map((r) => `
      <tr>
        <td>${new Date(r.timestamp).toLocaleString()}</td>
        <td>${r.username || "-"}</td>
        <td>${r.action}</td>
        <td>${r.document_id ?? "-"}</td>
        <td>${r.details || "-"}</td>
        <td class="mono">${r.record_hash.slice(0, 12)}...</td>
      </tr>
    `).join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

document.getElementById("verify-chain-btn").addEventListener("click", async () => {
  const resultEl = document.getElementById("chain-result");
  resultEl.innerHTML = "Verifying...";
  try {
    const res = await api("/audit/verify-chain", { headers: authHeaders() });
    if (!res.ok) {
      resultEl.innerHTML = `<p class="error-text">Only Administrators and Auditors can verify the chain.</p>`;
      return;
    }
    const data = await res.json();
    resultEl.innerHTML = `
      <p style="margin-top:12px;">
        ${data.chain_intact ? '<span class="badge badge-ok">Chain Intact</span>' : '<span class="badge badge-tampered">Chain Broken</span>'}
        &nbsp; ${data.message} (${data.total_records} records checked${data.broken_at_record_id ? `, broke at record #${data.broken_at_record_id}` : ""})
      </p>`;
  } catch (err) {
    resultEl.innerHTML = `<p class="error-text">${err.message}</p>`;
  }
});

async function viewTrail(docId, filename) {
  try {
    const res = await api(`/audit/document/${docId}`, { headers: authHeaders() });
    const records = await res.json();
    document.getElementById("modal-title").textContent = `Chain of Custody — ${filename}`;
    document.querySelector("#modal-table tbody").innerHTML = records.map((r) => `
      <tr>
        <td>${new Date(r.timestamp).toLocaleString()}</td>
        <td>${r.username || "-"}</td>
        <td>${r.action}</td>
        <td>${r.details || "-"}</td>
      </tr>
    `).join("") || `<tr><td colspan="4">No records.</td></tr>`;
    document.getElementById("doc-modal").classList.remove("hidden");
  } catch (err) {
    showToast(err.message, true);
  }
}
document.getElementById("modal-close-btn").addEventListener("click", () => {
  document.getElementById("doc-modal").classList.add("hidden");
});

// ---------- boot ----------
if (token) {
  enterApp();
}
