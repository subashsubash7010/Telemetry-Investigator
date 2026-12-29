import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "../services/api";

function mockFetch(response) {
  const fn = vi.fn().mockResolvedValue(response);
  globalThis.fetch = fn;
  return fn;
}
const jsonResponse = (body, status = 200) => ({
  ok: status >= 200 && status < 300,
  status,
  statusText: status === 200 ? "OK" : "Error",
  headers: new Headers(),
  json: async () => body,
  blob: async () => new Blob(["x"]),
});

describe("api service", () => {
  const original = globalThis.fetch;
  beforeEach(() => vi.restoreAllMocks());
  afterEach(() => {
    globalThis.fetch = original;
  });

  it("calls the health endpoint under /api", async () => {
    const f = mockFetch(jsonResponse({ status: "ok" }));
    expect(await api.health()).toEqual({ status: "ok" });
    expect(f.mock.calls[0][0]).toBe("/api/health");
  });

  it("serialises query parameters and skips empty ones", async () => {
    const f = mockFetch(jsonResponse({}));
    await api.getSeries(3, { start: "2025-01-01T00:00", end: "", max_points: 500, extra: undefined });
    expect(f.mock.calls[0][0]).toBe("/api/analyses/3/series?start=2025-01-01T00%3A00&max_points=500");
  });

  it("sends JSON bodies with POST", async () => {
    const f = mockFetch(jsonResponse({ id: 1 }, 201));
    await api.runAnalysis({ dataset_id: 1, config: { contamination: 0.02 } });
    const [url, init] = f.mock.calls[0];
    expect(url).toBe("/api/analyses");
    expect(init.method).toBe("POST");
    expect(init.headers["Content-Type"]).toBe("application/json");
    expect(JSON.parse(init.body)).toEqual({ dataset_id: 1, config: { contamination: 0.02 } });
  });

  it("uploads files as multipart form data without a manual content type", async () => {
    const f = mockFetch(jsonResponse({ id: 2 }, 201));
    const file = new File(["timestamp,a\n"], "x.csv", { type: "text/csv" });
    await api.uploadDataset(file, "My data");
    const init = f.mock.calls[0][1];
    expect(init.body).toBeInstanceOf(FormData);
    expect(init.body.get("name")).toBe("My data");
    expect(init.headers["Content-Type"]).toBeUndefined();
  });

  it("returns null for 204 responses", async () => {
    mockFetch({ ok: true, status: 204, headers: new Headers() });
    expect(await api.deleteDataset(1)).toBeNull();
  });

  it("throws ApiError with the backend message", async () => {
    mockFetch(jsonResponse({ error: "validation_failed", message: "No timestamp column found.", details: null }, 422));
    await expect(api.uploadDataset(new File(["x"], "a.csv"))).rejects.toMatchObject({ name: "ApiError", status: 422, message: "No timestamp column found." });
  });

  it("formats request validation errors from FastAPI", async () => {
    mockFetch(jsonResponse({ error: "validation_error", message: "bad", details: [{ loc: ["body", "contamination"], msg: "Input should be less than or equal to 0.3" }] }, 422));
    await expect(api.runAnalysis({})).rejects.toThrow("contamination: Input should be less than or equal to 0.3");
  });

  it("reports an unreachable backend clearly", async () => {
    globalThis.fetch = vi.fn().mockRejectedValue(new TypeError("Failed to fetch"));
    const err = await api.health().catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(0);
    expect(err.message).toMatch(/Cannot reach the backend/);
  });

  it("extracts the filename from Content-Disposition for downloads", async () => {
    mockFetch({ ...jsonResponse({}), headers: new Headers({ "Content-Disposition": 'attachment; filename="report_1.pdf"' }) });
    const { filename, blob } = await api.downloadReport(1, "pdf");
    expect(filename).toBe("report_1.pdf");
    expect(blob).toBeInstanceOf(Blob);
  });
});
