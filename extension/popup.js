const authSection = document.getElementById("authSection");
const mainSection = document.getElementById("mainSection");
const logoutBtn = document.getElementById("logoutBtn");
const loginForm = document.getElementById("loginForm");
const authError = document.getElementById("authError");
const userLabel = document.getElementById("userLabel");
const scanBtn = document.getElementById("scanBtn");
const statusBox = document.getElementById("statusBox");
const fieldsList = document.getElementById("fieldsList");
const actionsBar = document.getElementById("actionsBar");
const fillBtn = document.getElementById("fillBtn");
const clearBtn = document.getElementById("clearBtn");

let currentScan = null;
let currentMappings = [];

async function init() {
  const { accessToken, userName, userEmail } = await chrome.storage.local.get([
    "accessToken",
    "userName",
    "userEmail",
  ]);
  if (accessToken) {
    authSection.classList.add("hidden");
    mainSection.classList.remove("hidden");
    logoutBtn.classList.remove("hidden");
    userLabel.textContent = userName || userEmail || "Connected";
  } else {
    authSection.classList.remove("hidden");
    mainSection.classList.add("hidden");
    logoutBtn.classList.add("hidden");
  }
}

loginForm.addEventListener("submit", (e) => {
  e.preventDefault();
  authError.classList.add("hidden");
  const email = document.getElementById("emailInput").value.trim();
  const password = document.getElementById("passwordInput").value;

  chrome.runtime.sendMessage({ type: "LOGIN", email, password }, (res) => {
    if (res && res.ok) {
      init();
    } else {
      authError.textContent = res?.error || "Connection failed";
      authError.classList.remove("hidden");
    }
  });
});

logoutBtn.addEventListener("click", () => {
  chrome.runtime.sendMessage({ type: "LOGOUT" }, () => init());
});

scanBtn.addEventListener("click", async () => {
  statusBox.textContent = "Scanning page form fields...";
  fieldsList.classList.add("hidden");
  actionsBar.classList.add("hidden");

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return;

  chrome.tabs.sendMessage(tab.id, { type: "SCAN_PAGE" }, (scanRes) => {
    if (chrome.runtime.lastError || !scanRes) {
      statusBox.textContent = "Cannot access this page. Open a regular web page or Google Form.";
      return;
    }
    if (!scanRes.fields || scanRes.fields.length === 0) {
      statusBox.textContent = "No visible form fields detected on this page.";
      return;
    }

    currentScan = scanRes;
    chrome.runtime.sendMessage(
      {
        type: "ANALYZE_FIELDS",
        payload: {
          page_url: scanRes.page_url,
          page_title: scanRes.page_title,
          fields: scanRes.fields,
        },
      },
      (analyzeRes) => {
        if (!analyzeRes || !analyzeRes.ok) {
          if (analyzeRes?.sessionExpired) {
            init();
            authError.textContent = analyzeRes.error || "Session expired. Please sign in again.";
            authError.classList.remove("hidden");
            return;
          }
          statusBox.textContent = analyzeRes?.error || "Failed to match fields.";
          return;
        }
        currentMappings = analyzeRes.data.mappings || [];
        renderMappings(analyzeRes.data);
      }
    );
  });
});

function renderMappings(data) {
  fieldsList.innerHTML = "";
  statusBox.textContent = `Detected ${data.total_fields} fields • Matched ${data.matched_count} • Missing in profile: ${data.missing_in_profile_count}`;

  currentMappings.forEach((m, idx) => {
    const row = document.createElement("div");
    row.className = "field-item";
    const canFill = m.status === "matched" && m.value;

    row.innerHTML = `
      <input type="checkbox" data-idx="${idx}" ${canFill ? "checked" : "disabled"} />
      <div class="field-meta">
        <div class="field-label">${escapeHtml(m.label || "Field")}</div>
        ${
          canFill
            ? `<div class="field-val">${escapeHtml(m.value)} (${m.confidence})</div>`
            : `<div class="field-missing">${m.status === "missing_in_profile" ? `Missing '${m.matched_profile_key}' in profile` : "Unrecognized field"}</div>`
        }
      </div>
    `;
    fieldsList.appendChild(row);
  });

  fieldsList.classList.remove("hidden");
  actionsBar.classList.remove("hidden");
}

fillBtn.addEventListener("click", async () => {
  const checkboxes = fieldsList.querySelectorAll('input[type="checkbox"]:checked');
  const selected = Array.from(checkboxes).map((cb) => currentMappings[Number(cb.dataset.idx)]);

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return;

  chrome.tabs.sendMessage(tab.id, { type: "APPLY_AUTOFILL", mappings: selected }, (res) => {
    const filled = res?.filledCount || 0;
    statusBox.textContent = `Autofilled ${filled} field(s). Please review carefully before submitting!`;
    chrome.runtime.sendMessage({
      type: "RECORD_HISTORY",
      payload: {
        page_url: currentScan?.page_url || "",
        page_title: currentScan?.page_title || "",
        fields_detected: currentMappings.length,
        fields_filled: filled,
        form_type: currentScan?.form_type || "standard",
      },
    });
  });
});

clearBtn.addEventListener("click", async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return;
  chrome.tabs.sendMessage(tab.id, { type: "CLEAR_AUTOFILL" }, (res) => {
    statusBox.textContent = `Cleared ${res?.cleared || 0} autofilled field(s).`;
  });
});

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

init();
