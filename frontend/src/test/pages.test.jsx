import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("../services/api", () => {
  class ApiError extends Error {}
  return { ApiError, api: new Proxy({}, { get: (t, k) => (t[k] ??= vi.fn()) }) };
});

import { api } from "../services/api";
import { AppProvider } from "../context/AppContext";
import Dashboard from "../pages/Dashboard";
import AnomalyDetection from "../pages/AnomalyDetection";
import TelemetryData from "../pages/TelemetryData";
import Settings from "../pages/Settings";

const dataset = {
  id: 1, name: "Sim", source: "simulated", n_records: 1500, channels: ["temperature", "voltage"], has_ground_truth: true,
  time_start: "2025-01-01T00:00:00", time_end: "2025-01-02T01:00:00", validation_report: { rows_read: 1500, rows_kept: 1500, warnings: [] },
  preprocess_report: null, created_at: "2025-01-01T00:00:00",
};
const analysis = {
  id: 7, dataset_id: 1, status: "completed", created_at: "2025-01-01T00:00:00", config: {},
  summary: { n_records: 1500, n_train: 300, n_anomalous_records: 90, n_normal_records: 1410, anomaly_percentage: 6, n_intervals: 3, severity_counts: { Low: 1, Medium: 1, High: 1, Critical: 0 }, threshold: 0.5, duration_seconds: 0.4, channels: ["temperature", "voltage"] },
};
const settings = {
  detection: { contamination: 0.02, n_estimators: 200, window_size: 5, train_fraction: 1, random_state: 42, merge_gap: 6, min_interval_length: 3, channels: null },
  simulation: { name: "Simulated telemetry", n_records: 2000, interval_seconds: 60, seed: 42, anomaly_count: 4, noise_level: 1 },
  max_gap_samples: 5,
};

function setup(ui, { datasets = [], analyses = [] } = {}) {
  api.health.mockResolvedValue({ status: "ok", version: "1.0.0", database: "ok", datasets: datasets.length, analyses: analyses.length, time: "2025-01-01T00:00:00" });
  api.listDatasets.mockResolvedValue(datasets);
  api.listAnalyses.mockResolvedValue(analyses);
  api.getSettings.mockResolvedValue(settings);
  return render(
    <MemoryRouter>
      <AppProvider>{ui}</AppProvider>
    </MemoryRouter>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("pages", () => {
  it("Dashboard shows an empty state when there is no dataset", async () => {
    setup(<Dashboard />);
    expect(await screen.findByText("No telemetry dataset yet")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Go to Telemetry Data/ })).toHaveAttribute("href", "/telemetry");
  });

  it("Dashboard asks for an analysis when the dataset has none", async () => {
    setup(<Dashboard />, { datasets: [dataset] });
    expect(await screen.findByText("No analysis for this dataset")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Go to Anomaly Detection/ })).toHaveAttribute("href", "/detection");
  });

  it("Dashboard KPI cards display values returned by the backend", async () => {
    api.getStats.mockResolvedValue({ total_records: 1500, normal_records: 1410, anomalous_records: 90, anomaly_percentage: 6, anomaly_intervals: 3, severity_counts: { Low: 1, Medium: 1, High: 1, Critical: 0 } });
    api.getSeries.mockResolvedValue({ indices: [0, 1], timestamps: ["2025-01-01T00:00:00", "2025-01-01T00:01:00"], channels: { temperature: [20, 21], voltage: [28, 28] }, scores: [0.4, 0.4], is_anomaly: [0, 0], threshold: 0.5 });
    api.getAnomalies.mockResolvedValue([]);
    api.getAnalytics.mockResolvedValue({ correlation_all: { channels: ["temperature", "voltage"], matrix: [[1, 0.2], [0.2, 1]] } });
    setup(<Dashboard />, { datasets: [dataset], analyses: [analysis] });
    expect(await screen.findByText("1,500")).toBeInTheDocument();
    expect(screen.getByText("1,410")).toBeInTheDocument();
    expect(screen.getByText("90")).toBeInTheDocument();
    expect(screen.getByText("6.00%")).toBeInTheDocument();
    expect((await screen.findAllByText("No anomaly intervals in the selected range.")).length).toBeGreaterThan(0);
    expect(api.getStats).toHaveBeenCalledWith(7, { start: undefined, end: undefined });
  });

  it("Anomaly Detection validates the form and does not call the API with invalid values", async () => {
    setup(<AnomalyDetection />, { datasets: [dataset] });
    const field = await screen.findByLabelText("Contamination");
    fireEvent.change(field, { target: { value: "0.9" } });
    await userEvent.click(screen.getByRole("button", { name: /Run anomaly detection/ }));
    expect(await screen.findByText("Must be between 0.001 and 0.3")).toBeInTheDocument();
    expect(api.runAnalysis).not.toHaveBeenCalled();
  });

  it("Anomaly Detection sends the configured values for a valid form", async () => {
    api.runAnalysis.mockResolvedValue({ ...analysis, id: 9 });
    setup(<AnomalyDetection />, { datasets: [dataset] });
    await screen.findByLabelText("Contamination");
    fireEvent.change(screen.getByLabelText("Training fraction"), { target: { value: "0.2" } });
    await userEvent.click(screen.getByRole("button", { name: /Run anomaly detection/ }));
    await waitFor(() => expect(api.runAnalysis).toHaveBeenCalledTimes(1));
    const body = api.runAnalysis.mock.calls[0][0];
    expect(body.dataset_id).toBe(1);
    expect(body.config).toMatchObject({ contamination: 0.02, train_fraction: 0.2, n_estimators: 200, channels: null });
  });

  it("Telemetry Data rejects a non-CSV upload before calling the API", async () => {
    setup(<TelemetryData />, { datasets: [dataset] });
    api.datasetData.mockResolvedValue({ source_file: "raw", total: 0, offset: 0, limit: 20, columns: [], rows: [] });
    const input = await screen.findByLabelText("CSV file");
    const bad = new File(["abc"], "notes.txt", { type: "text/plain" });
    fireEvent.change(input, { target: { files: [bad] } });
    await userEvent.click(screen.getByRole("button", { name: /Upload and validate/ }));
    expect(await screen.findByText("Only .csv files are supported.")).toBeInTheDocument();
    expect(api.uploadDataset).not.toHaveBeenCalled();
  });

  it("Settings page shows API status from the health endpoint", async () => {
    setup(<Settings />, { datasets: [dataset] });
    expect(await screen.findByText("Status: ok")).toBeInTheDocument();
    expect(await screen.findByLabelText("Contamination")).toHaveValue(0.02);
  });
});
