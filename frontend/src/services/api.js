// Centralised API client. All backend calls go through request().
const BASE = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status = 0, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

function buildQuery(params) {
  if (!params) return "";
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") qs.append(k, String(v));
  });
  const s = qs.toString();
  return s ? `?${s}` : "";
}

function describeValidation(details) {
  if (!Array.isArray(details) || details.length === 0) return null;
  return details
    .map((d) => `${(d.loc || []).filter((p) => p !== "body" && p !== "query").join(".")}: ${d.msg}`)
    .join("; ");
}

async function request(path, { method = "GET", params, body, form, as = "json" } = {}) {
  const init = { method, headers: {} };
  if (form) {
    init.body = form;
  } else if (body !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(`${BASE}${path}${buildQuery(params)}`, init);
  } catch {
    throw new ApiError("Cannot reach the backend API. Check that the server is running (uvicorn on port 8000).", 0);
  }
  if (!res.ok) {
    let data = null;
    try {
      data = await res.json();
    } catch {
      /* non-JSON error body */
    }
    const message =
      (data && data.error === "validation_error" && describeValidation(data.details)) ||
      (data && (data.message || data.detail)) ||
      `Request failed (${res.status} ${res.statusText || ""})`.trim();
    throw new ApiError(typeof message === "string" ? message : "Request failed", res.status, data && data.details);
  }
  if (res.status === 204) return null;
  if (as === "blob") {
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = /filename="?([^";]+)"?/i.exec(disposition);
    return { blob: await res.blob(), filename: match ? match[1] : "download" };
  }
  return res.json();
}

export const api = {
  health: () => request("/health"),

  listDatasets: () => request("/datasets"),
  getDataset: (id) => request(`/datasets/${id}`),
  simulateDataset: (body) => request("/datasets/simulate", { method: "POST", body }),
  uploadDataset: (file, name) => {
    const form = new FormData();
    form.append("file", file);
    if (name) form.append("name", name);
    return request("/datasets/upload", { method: "POST", form });
  },
  datasetData: (id, params) => request(`/datasets/${id}/data`, { params }),
  preprocessDataset: (id) => request(`/datasets/${id}/preprocess`, { method: "POST" }),
  deleteDataset: (id) => request(`/datasets/${id}`, { method: "DELETE" }),

  runAnalysis: (body) => request("/analyses", { method: "POST", body }),
  listAnalyses: (params) => request("/analyses", { params }),
  getAnalysis: (id) => request(`/analyses/${id}`),
  deleteAnalysis: (id) => request(`/analyses/${id}`, { method: "DELETE" }),
  getAnomalies: (id, params) => request(`/analyses/${id}/anomalies`, { params }),
  getSeries: (id, params) => request(`/analyses/${id}/series`, { params }),
  getStats: (id, params) => request(`/analyses/${id}/stats`, { params }),
  getInvestigation: (id, params) => request(`/analyses/${id}/investigation`, { params }),
  getAnalytics: (id) => request(`/analyses/${id}/analytics`),
  getEvaluation: (id) => request(`/analyses/${id}/evaluation`),

  reportSummary: (id) => request(`/reports/${id}/summary`),
  downloadReport: (id, kind) => request(`/reports/${id}/${kind}`, { as: "blob" }),

  getSettings: () => request("/settings"),
  saveSettings: (body) => request("/settings", { method: "PUT", body }),
  resetData: (scope) => request("/reset", { method: "POST", body: { scope, confirm: true } }),
};
const BASE = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");
// ...
health: () => request("/health"),
