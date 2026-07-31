const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `${response.status} ${response.statusText}`);
  }
  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  listDecisions: (limit = 50) => request(`/decisions?limit=${limit}`),
  createDecision: (resume) =>
    request("/decisions", { method: "POST", body: JSON.stringify(resume) }),
  getDecision: (id) => request(`/decisions/${id}`),
  getAudit: (id) => request(`/audit/${id}`),
  createAppeal: (payload) =>
    request("/appeal", { method: "POST", body: JSON.stringify(payload) }),
  getAppealMetrics: () => request("/appeal/metrics"),
  resolveAppeal: (appealId, payload) =>
    request(`/appeal/${appealId}/resolve`, { method: "PATCH", body: JSON.stringify(payload) }),
  getCaapMetrics: () => request("/metrics/caap"),
};

export { API_BASE };
