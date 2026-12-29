// @vitest-environment node
// Frontend ⇄ backend integration test. Requires the backend to be running on http://127.0.0.1:8000
// (cd backend; uvicorn app.main:app). It is skipped automatically when the backend is not reachable.
// Run with: npm run test:integration
import { beforeAll, describe, expect, it, vi } from "vitest";

const BACKEND = process.env.VITE_TEST_BACKEND || "http://127.0.0.1:8000";
let reachable = false;
let api;

beforeAll(async () => {
  try {
    const res = await fetch(`${BACKEND}/api/health`);
    reachable = res.ok;
  } catch {
    reachable = false;
  }
  if (reachable) {
    vi.stubEnv("VITE_API_URL", `${BACKEND}/api`);
    ({ api } = await import("../services/api.js"));
  }
});

describe("frontend api client against the real backend", () => {
  it("covers the complete workflow", async (ctx) => {
    if (!reachable) return ctx.skip();

    expect((await api.health()).status).toBe("ok");

    const ds = await api.simulateDataset({ name: "integration", n_records: 1200, interval_seconds: 60, seed: 11, anomaly_count: 3, noise_level: 1 });
    expect(ds.channels).toHaveLength(4);

    const page = await api.datasetData(ds.id, { offset: 0, limit: 5 });
    expect(page.rows).toHaveLength(5);

    const pre = await api.preprocessDataset(ds.id);
    expect(pre.report.rows_output).toBe(1200);

    const a = await api.runAnalysis({ dataset_id: ds.id, config: { contamination: 0.02, train_fraction: 0.2 } });
    expect(a.summary.n_records).toBe(1200);

    const stats = await api.getStats(a.id, {});
    expect(stats.normal_records + stats.anomalous_records).toBe(stats.total_records);
    const series = await api.getSeries(a.id, { max_points: 500 });
    expect(series.indices.length).toBe(series.scores.length);
    const anomalies = await api.getAnomalies(a.id);
    expect(anomalies.length).toBe(a.summary.n_intervals);
    const inv = await api.getInvestigation(a.id, { anomaly_id: anomalies[0].id });
    expect(inv.investigations[0].candidates.length).toBe(4);
    expect((await api.getAnalytics(a.id)).correlation_all.matrix).toHaveLength(4);
    expect((await api.getEvaluation(a.id)).available).toBe(true);

    const pdf = await api.downloadReport(a.id, "pdf");
    expect(pdf.filename).toMatch(/\.pdf$/);
    expect(pdf.blob.size).toBeGreaterThan(1000);
    const csv = await api.downloadReport(a.id, "anomalies.csv");
    expect(await csv.blob.text()).toContain("anomaly_id");

    const bad = new File(["a,b\n1,2\n"], "bad.csv", { type: "text/csv" });
    await expect(api.uploadDataset(bad)).rejects.toMatchObject({ status: 422 });
    await expect(api.getAnalysis(999999)).rejects.toMatchObject({ status: 404 });

    const good = new File(["timestamp,temp\n" + Array.from({ length: 80 }, (_, i) => `2025-01-01 00:${String(i % 60).padStart(2, "0")}:${i < 60 ? "00" : "30"},${20 + (i % 7)}`).join("\n")], "good.csv", { type: "text/csv" });
    const up = await api.uploadDataset(good, "uploaded");
    expect(up.channels).toEqual(["temp"]);

    await api.deleteAnalysis(a.id);
    await api.deleteDataset(ds.id);
    await api.deleteDataset(up.id);
  }, 60000);
});
