const DEFAULT_API_BASE = "http://localhost:8000/api";

async function getApiBase() {
  const res = await chrome.storage.local.get(["apiBase"]);
  return res.apiBase || DEFAULT_API_BASE;
}

async function getTokens() {
  const res = await chrome.storage.local.get(["accessToken", "refreshToken"]);
  return { accessToken: res.accessToken || null, refreshToken: res.refreshToken || null };
}

async function fetchWithAuth(apiBase, path, options = {}) {
  let { accessToken, refreshToken } = await getTokens();
  if (!accessToken) {
    return { ok: false, status: 401, sessionExpired: true, error: "Not connected to ApplyMate. Please sign in." };
  }

  const doFetch = (token) =>
    fetch(`${apiBase}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
        Authorization: `Bearer ${token}`,
      },
    });

  let resp = await doFetch(accessToken);
  if (resp.status === 401 && refreshToken) {
    const refResp = await fetch(`${apiBase}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (refResp.ok) {
      const refData = await refResp.json();
      await chrome.storage.local.set({
        accessToken: refData.access_token,
        refreshToken: refData.refresh_token,
      });
      resp = await doFetch(refData.access_token);
    } else {
      await chrome.storage.local.remove(["accessToken", "refreshToken", "userEmail", "userName"]);
      return { ok: false, status: 401, sessionExpired: true, error: "Session expired. Please sign in again." };
    }
  } else if (resp.status === 401) {
    await chrome.storage.local.remove(["accessToken", "refreshToken", "userEmail", "userName"]);
    return { ok: false, status: 401, sessionExpired: true, error: "Session expired. Please sign in again." };
  }

  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    return { ok: false, status: resp.status, error: data.detail || "Request failed" };
  }
  return { ok: true, data };
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  (async () => {
    try {
      const apiBase = await getApiBase();

      if (message.type === "LOGIN") {
        const resp = await fetch(`${apiBase}/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email: message.email, password: message.password }),
        });
        const data = await resp.json();
        if (!resp.ok) {
          sendResponse({ ok: false, error: data.detail || "Login failed" });
          return;
        }
        await chrome.storage.local.set({
          accessToken: data.access_token,
          refreshToken: data.refresh_token,
          userEmail: data.user.email,
          userName: data.user.full_name,
        });
        await fetch(`${apiBase}/extension/connect`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${data.access_token}`,
          },
          body: JSON.stringify({ extension_version: "1.2.0" }),
        }).catch(() => {});
        sendResponse({ ok: true, user: data.user });
        return;
      }

      if (message.type === "LOGOUT") {
        const { accessToken } = await getTokens();
        if (accessToken) {
          await fetch(`${apiBase}/extension/disconnect`, {
            method: "POST",
            headers: { Authorization: `Bearer ${accessToken}` },
          }).catch(() => {});
        }
        await chrome.storage.local.remove(["accessToken", "refreshToken", "userEmail", "userName", "pendingCapturedText"]);
        sendResponse({ ok: true });
        return;
      }

      if (message.type === "ANALYZE_FIELDS") {
        const result = await fetchWithAuth(apiBase, "/autofill/analyze", {
          method: "POST",
          body: JSON.stringify(message.payload),
        });
        sendResponse(result);
        return;
      }

      if (message.type === "CAPTURE_PLACEMENT_MESSAGE") {
        const result = await fetchWithAuth(apiBase, "/extension/capture-message", {
          method: "POST",
          body: JSON.stringify({
            message_text: message.messageText,
            page_url: message.pageUrl || "",
            extension_version: "1.2.0",
          }),
        });
        if (result.ok) {
          await chrome.storage.local.remove(["pendingCapturedText"]);
        }
        sendResponse(result);
        return;
      }

      if (message.type === "RECORD_HISTORY") {
        const result = await fetchWithAuth(apiBase, "/autofill/history", {
          method: "POST",
          body: JSON.stringify(message.payload),
        });
        sendResponse({ ok: result.ok });
        return;
      }

      if (message.type === "SAVE_APPLICATION") {
        const result = await fetchWithAuth(apiBase, "/applications", {
          method: "POST",
          body: JSON.stringify(message.payload),
        });
        sendResponse(result);
        return;
      }
    } catch (err) {
      sendResponse({ ok: false, error: err.message || "Extension background error" });
    }
  })();
  return true;
});
