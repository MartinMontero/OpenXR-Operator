"use strict";

function statusFingerprint(value) {
  return JSON.stringify({
    error: value.error || "",
    pending: value.pending || [],
    state: value.state || "",
    summary: value.summary || "",
    task: value.task || "",
  });
}

// The server-rendered state is the baseline. Without this baseline, a pending
// approval would reload after every poll because each reload reset lastStatus.
const statusRoot = document.querySelector("main[data-operator-status]");
if (statusRoot) {
  let lastStatus = statusFingerprint({
    state: statusRoot.dataset.state,
    task: statusRoot.dataset.task,
    summary: statusRoot.dataset.summary,
    error: statusRoot.dataset.error,
    pending: JSON.parse(statusRoot.dataset.pending || "[]"),
  });
  const token = new URLSearchParams(window.location.search).get("token") || "";

  setInterval(async () => {
    try {
      const response = await fetch(`/status?token=${encodeURIComponent(token)}`);
      if (!response.ok) return;
      const current = await response.json();
      const serialized = statusFingerprint(current);
      if (serialized === lastStatus) return;
      lastStatus = serialized;
      if (
        current.pending.length > 0 ||
        current.state === "done" ||
        current.state === "error"
      ) {
        window.location.reload();
      }
    } catch (_error) {
      // A transient local-server failure leaves the current page and focus intact.
    }
  }, 3000);
}
