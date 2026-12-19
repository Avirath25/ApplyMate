// ApplyMate Content Script: Detects standard HTML forms & Google Forms, never auto-submits.
(() => {
  const filledElements = new Map(); // field_id -> { el, previousValue }

  function isVisible(el) {
    if (!el) return false;
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function isGoogleForm() {
    return window.location.hostname.includes("docs.google.com") && window.location.pathname.includes("/forms");
  }

  function getLabelText(el) {
    if (el.id) {
      const lbl = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
      if (lbl && lbl.innerText.trim()) return lbl.innerText.trim();
    }
    const parentLabel = el.closest("label");
    if (parentLabel && parentLabel.innerText.trim()) return parentLabel.innerText.trim();
    if (el.getAttribute("aria-label")) return el.getAttribute("aria-label").trim();
    const labelledBy = el.getAttribute("aria-labelledby");
    if (labelledBy) {
      const ref = document.getElementById(labelledBy);
      if (ref && ref.innerText.trim()) return ref.innerText.trim();
    }
    // Check nearby container text
    const container = el.closest(".form-group, .field, .question, div");
    if (container) {
      const heading = container.querySelector("label, legend, h3, h4, span");
      if (heading && heading.innerText && heading.innerText.trim().length < 120) {
        return heading.innerText.trim();
      }
    }
    return "";
  }

  function scanGoogleForm() {
    const fields = [];
    const items = document.querySelectorAll('div[role="listitem"]');
    items.forEach((item, idx) => {
      const heading = item.querySelector('[role="heading"]');
      const label = heading ? heading.innerText.replace(/\*/g, "").trim() : `Question ${idx + 1}`;
      const textInput = item.querySelector('input[type="text"], input[type="email"], input[type="number"], input[type="url"], input[type="tel"], input[type="date"], textarea');
      if (textInput && isVisible(textInput)) {
        const fid = `gf_${idx}`;
        textInput.dataset.applymateId = fid;
        fields.push({
          field_id: fid,
          label,
          placeholder: textInput.placeholder || "",
          name: textInput.name || "",
          aria_label: textInput.getAttribute("aria-label") || label,
          input_type: textInput.type || "text",
        });
        return;
      }
      const radios = item.querySelectorAll('div[role="radio"]');
      if (radios.length > 0) {
        const fid = `gf_radio_${idx}`;
        item.dataset.applymateId = fid;
        const options = Array.from(radios).map((r) => r.getAttribute("data-value") || r.innerText.trim()).filter(Boolean);
        fields.push({
          field_id: fid,
          label,
          input_type: "radio",
          options,
        });
        return;
      }

      const listbox = item.querySelector('div[role="listbox"]');
      if (listbox && isVisible(listbox)) {
        const fid = `gf_select_${idx}`;
        listbox.dataset.applymateId = fid;
        const options = Array.from(listbox.querySelectorAll('div[role="option"]'))
          .map((o) => (o.getAttribute("data-value") || o.innerText || "").trim())
          .filter((t) => t && t.toLowerCase() !== "choose");
        fields.push({
          field_id: fid,
          label,
          input_type: "select",
          options,
        });
        return;
      }

      const checkboxes = item.querySelectorAll('div[role="checkbox"]');
      if (checkboxes.length > 0) {
        const fid = `gf_check_${idx}`;
        item.dataset.applymateId = fid;
        const options = Array.from(checkboxes)
          .map((c) => (c.getAttribute("data-answer-value") || c.getAttribute("aria-label") || c.innerText || "").trim())
          .filter(Boolean);
        fields.push({
          field_id: fid,
          label,
          input_type: "checkbox",
          options,
        });
      }
    });
    return fields;
  }

  function scanStandardForm() {
    const fields = [];
    const elements = document.querySelectorAll("input, textarea, select");
    let idx = 0;
    elements.forEach((el) => {
      const type = (el.type || el.tagName).toLowerCase();
      if (["hidden", "submit", "button", "reset", "image"].includes(type)) return;
      if (!isVisible(el) || el.disabled || el.readOnly) return;

      const fid = `am_${idx++}`;
      el.dataset.applymateId = fid;
      const options = el.tagName.toLowerCase() === "select"
        ? Array.from(el.options).map((o) => o.text.trim()).filter(Boolean)
        : [];

      fields.push({
        field_id: fid,
        label: getLabelText(el),
        placeholder: el.placeholder || "",
        name: el.name || el.id || "",
        aria_label: el.getAttribute("aria-label") || "",
        input_type: type,
        options,
      });
    });
    return fields;
  }

  function setNativeValue(el, value) {
    const proto = el.tagName.toLowerCase() === "textarea"
      ? window.HTMLTextAreaElement.prototype
      : window.HTMLInputElement.prototype;
    const setter = Object.getOwnPropertyDescriptor(proto, "value")?.set;
    if (setter) setter.call(el, value);
    else el.value = value;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    el.dispatchEvent(new Event("blur", { bubbles: true }));
  }

  function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  function simulateClick(target) {
    if (!target) return;
    try {
      target.focus?.();
      const opts = { bubbles: true, cancelable: true, view: window };
      target.dispatchEvent(new PointerEvent("pointerdown", opts));
      target.dispatchEvent(new MouseEvent("mousedown", opts));
      target.dispatchEvent(new PointerEvent("pointerup", opts));
      target.dispatchEvent(new MouseEvent("mouseup", opts));
      target.dispatchEvent(new MouseEvent("click", opts));
    } catch {
      target.click?.();
    }
  }

  function normalizeOptionText(str) {
    return String(str || "")
      .toLowerCase()
      .replace(/\./g, "")
      .trim();
  }

  function matchOptionElement(elements, value, getLabel) {
    const targetNorm = normalizeOptionText(value);
    if (!targetNorm) return null;
    // Exact normalized match first
    let found = Array.from(elements).find((el) => normalizeOptionText(getLabel(el)) === targetNorm);
    if (found) return found;
    // Substring match fallback (e.g. "Computer Science and Engineering" vs "Computer Science")
    return Array.from(elements).find((el) => {
      const optNorm = normalizeOptionText(getLabel(el));
      return optNorm && optNorm !== "choose" && (optNorm.includes(targetNorm) || targetNorm.includes(optNorm));
    });
  }

  async function applyAutofill(mappings) {
    let filledCount = 0;
    const skipped = [];

    for (const item of mappings) {
      if (!item.value) continue;
      const el = document.querySelector(`[data-applymate-id="${CSS.escape(item.field_id)}"]`);
      if (!el) continue;

      const type = (el.type || el.tagName).toLowerCase();
      if (type === "file") {
        skipped.push({ label: item.label, reason: `Manual upload required (${item.value})` });
        continue;
      }

      if (el.tagName.toLowerCase() === "select") {
        const matchOpt = matchOptionElement(el.options, item.value, (o) => o.text || o.value);
        if (matchOpt) {
          filledElements.set(item.field_id, { el, previousValue: el.value });
          el.value = matchOpt.value;
          el.dispatchEvent(new Event("change", { bubbles: true }));
          el.style.outline = "2px solid #4f46e5";
          filledCount++;
        }
        continue;
      }

      // Google Forms dropdown (role="listbox")
      if (item.field_id.startsWith("gf_select_") || el.getAttribute("role") === "listbox") {
        el.scrollIntoView({ block: "center", behavior: "instant" });
        const trigger = el.querySelector('.ry3kXd, [role="presentation"], [role="option"]') || el;
        simulateClick(el);
        if (trigger !== el) simulateClick(trigger);

        let visibleOptions = [];
        for (let attempt = 0; attempt < 8; attempt++) {
          await sleep(100);
          const allOptions = document.querySelectorAll('div[role="option"]');
          visibleOptions = Array.from(allOptions).filter((o) => {
            const txt = (o.getAttribute("data-value") || o.innerText || "").trim();
            return txt && txt.toLowerCase() !== "choose" && isVisible(o);
          });
          if (visibleOptions.length > 0) break;
        }

        const target = matchOptionElement(
          visibleOptions,
          item.value,
          (o) => o.getAttribute("data-value") || o.innerText
        );
        if (target) {
          target.scrollIntoView({ block: "nearest", behavior: "instant" });
          simulateClick(target);
          el.style.outline = "2px solid #4f46e5";
          filledCount++;
          await sleep(200);
        } else {
          simulateClick(document.body);
          await sleep(80);
        }
        continue;
      }

      // Google Forms checkboxes (role="checkbox")
      if (item.field_id.startsWith("gf_check_")) {
        const checkboxes = el.querySelectorAll('div[role="checkbox"]');
        const values = item.value.split(",").map((v) => v.trim()).filter(Boolean);
        let anyChecked = false;
        for (const val of values) {
          const target = matchOptionElement(
            checkboxes,
            val,
            (c) => c.getAttribute("data-answer-value") || c.getAttribute("aria-label") || c.innerText
          );
          if (target && target.getAttribute("aria-checked") !== "true") {
            target.click();
            anyChecked = true;
          }
        }
        if (anyChecked) {
          el.style.outline = "2px solid #4f46e5";
          filledCount++;
        }
        continue;
      }

      // Google Forms radio group
      if (el.getAttribute("role") === "listitem" || item.field_id.startsWith("gf_radio_")) {
        const radios = el.querySelectorAll('div[role="radio"]');
        const target = matchOptionElement(
          radios,
          item.value,
          (r) => r.getAttribute("data-value") || r.innerText
        );
        if (target) {
          target.click();
          el.style.outline = "2px solid #4f46e5";
          filledCount++;
        }
        continue;
      }

      filledElements.set(item.field_id, { el, previousValue: el.value });
      setNativeValue(el, item.value);
      el.style.outline = "2px solid #4f46e5";
      filledCount++;
    }

    return { filledCount, skipped };
  }

  function clearAutofilled() {
    let cleared = 0;
    filledElements.forEach(({ el, previousValue }) => {
      if (el.tagName.toLowerCase() === "select") {
        el.value = previousValue;
        el.dispatchEvent(new Event("change", { bubbles: true }));
      } else {
        setNativeValue(el, previousValue);
      }
      el.style.outline = "";
      cleared++;
    });
    filledElements.clear();
    return cleared;
  }

  chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    if (msg.type === "SCAN_PAGE") {
      const googleForm = isGoogleForm();
      const fields = googleForm ? scanGoogleForm() : scanStandardForm();
      sendResponse({
        page_url: window.location.href,
        page_title: document.title,
        form_type: googleForm ? "google_form" : "standard",
        fields,
      });
      return true;
    }

    if (msg.type === "APPLY_AUTOFILL") {
      applyAutofill(msg.mappings || []).then(sendResponse);
      return true;
    }

    if (msg.type === "CLEAR_AUTOFILL") {
      const cleared = clearAutofilled();
      sendResponse({ cleared });
      return true;
    }
  });
})();
