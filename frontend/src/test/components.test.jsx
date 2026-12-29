import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import StatCard from "../components/StatCard";
import SeverityBadge from "../components/SeverityBadge";
import CorrelationHeatmap, { heatColor } from "../components/CorrelationHeatmap";
import ConfirmDialog from "../components/ConfirmDialog";
import DataTable from "../components/DataTable";
import Sidebar, { NAV_ITEMS } from "../components/Sidebar";
import TelemetryChart from "../components/TelemetryChart";
import FieldGrid from "../components/FieldGrid";
import ErrorBanner from "../components/ErrorBanner";
import { DETECTION_FIELDS, toFormValues, validateFields } from "../utils/forms";
import { nearestIndex, visibleBands } from "../utils/chartData";

describe("components", () => {
  it("StatCard shows label, value and hint", () => {
    render(<StatCard label="Total" value="1,500" hint="entire dataset" />);
    expect(screen.getByText("Total")).toBeInTheDocument();
    expect(screen.getByText("1,500")).toBeInTheDocument();
    expect(screen.getByText("entire dataset")).toBeInTheDocument();
  });

  it("SeverityBadge renders the severity text", () => {
    render(<SeverityBadge severity="Critical" />);
    expect(screen.getByText("Critical")).toBeInTheDocument();
  });

  it("CorrelationHeatmap renders n×n cells and handles missing data", () => {
    const { unmount } = render(<CorrelationHeatmap data={{ channels: ["a", "b"], matrix: [[1, 0.5], [0.5, 1]] }} />);
    expect(screen.getAllByTestId("heat-cell")).toHaveLength(4);
    expect(screen.getAllByText("0.50")).toHaveLength(2);
    unmount();
    render(<CorrelationHeatmap data={null} />);
    expect(screen.getByText(/Not enough records/)).toBeInTheDocument();
  });

  it("heatColor distinguishes positive and negative correlation", () => {
    expect(heatColor(0.9)).toContain("34, 211, 238");
    expect(heatColor(-0.9)).toContain("244, 63, 94");
    expect(heatColor(null)).toBe("transparent");
  });

  it("ConfirmDialog calls the right callbacks and closes on Escape", () => {
    const onConfirm = vi.fn();
    const onCancel = vi.fn();
    const { rerender } = render(<ConfirmDialog open title="Delete?" message="Sure?" confirmLabel="Delete" onConfirm={onConfirm} onCancel={onCancel} />);
    fireEvent.click(screen.getByRole("button", { name: "Delete" }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onCancel).toHaveBeenCalledTimes(1);
    rerender(<ConfirmDialog open={false} title="Delete?" message="Sure?" onConfirm={onConfirm} onCancel={onCancel} />);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("DataTable shows rows, empty message and handles row clicks", () => {
    const onRowClick = vi.fn();
    const columns = [{ key: "id", label: "ID" }, { key: "name", label: "Name" }];
    const { rerender } = render(<DataTable columns={columns} rows={[{ id: 1, name: "alpha" }]} onRowClick={onRowClick} />);
    fireEvent.click(screen.getByText("alpha"));
    expect(onRowClick).toHaveBeenCalledWith({ id: 1, name: "alpha" });
    rerender(<DataTable columns={columns} rows={[]} emptyMessage="Nothing here" />);
    expect(screen.getByText("Nothing here")).toBeInTheDocument();
  });

  it("Sidebar links to all seven pages", () => {
    render(<MemoryRouter><Sidebar open onNavigate={() => {}} /></MemoryRouter>);
    expect(NAV_ITEMS).toHaveLength(7);
    const hrefs = screen.getAllByRole("link").map((a) => a.getAttribute("href"));
    expect(hrefs).toEqual(["/", "/telemetry", "/detection", "/root-cause", "/analytics", "/reports", "/settings"]);
  });

  it("TelemetryChart shows its title and an empty state without data", () => {
    render(<TelemetryChart channel="temperature" series={null} />);
    expect(screen.getByText("Temperature")).toBeInTheDocument();
    expect(screen.getByText(/No data in the selected range/)).toBeInTheDocument();
  });

  it("ErrorBanner shows the message and a retry button", () => {
    const retry = vi.fn();
    render(<ErrorBanner error={new Error("boom")} onRetry={retry} />);
    expect(screen.getByRole("alert")).toHaveTextContent("boom");
    fireEvent.click(screen.getByText("Retry"));
    expect(retry).toHaveBeenCalled();
  });

  it("FieldGrid shows validation errors from validateFields", () => {
    const values = { ...toFormValues(DETECTION_FIELDS, { contamination: 0.9, n_estimators: 200, window_size: 5, train_fraction: 1, random_state: 1, merge_gap: 6, min_interval_length: 3 }) };
    const errors = validateFields(DETECTION_FIELDS, values);
    render(<FieldGrid fields={DETECTION_FIELDS} values={values} errors={errors} onChange={() => {}} />);
    expect(screen.getByText("Must be between 0.001 and 0.3")).toBeInTheDocument();
    expect(Object.keys(errors)).toEqual(["contamination"]);
  });
});

describe("form validation", () => {
  const base = { contamination: 0.02, n_estimators: 200, window_size: 5, train_fraction: 1, random_state: 42, merge_gap: 6, min_interval_length: 3 };
  it("accepts valid values", () => {
    expect(validateFields(DETECTION_FIELDS, toFormValues(DETECTION_FIELDS, base))).toEqual({});
  });
  it("rejects empty, non-numeric, fractional-integer and out-of-range values", () => {
    const v = toFormValues(DETECTION_FIELDS, base);
    expect(validateFields(DETECTION_FIELDS, { ...v, contamination: "" }).contamination).toBe("Required");
    expect(validateFields(DETECTION_FIELDS, { ...v, contamination: "abc" }).contamination).toBe("Must be a number");
    expect(validateFields(DETECTION_FIELDS, { ...v, n_estimators: "10.5" }).n_estimators).toBe("Must be a whole number");
    expect(validateFields(DETECTION_FIELDS, { ...v, window_size: "1" }).window_size).toMatch(/between 2 and 100/);
    expect(validateFields(DETECTION_FIELDS, { ...v, train_fraction: "0.05" }).train_fraction).toMatch(/between 0.1 and 1/);
  });
});

describe("chart helpers", () => {
  it("nearestIndex finds the closest value in a sorted array", () => {
    expect(nearestIndex([0, 10, 20, 30], 12)).toBe(1);
    expect(nearestIndex([0, 10, 20, 30], 28)).toBe(3);
    expect(nearestIndex([], 5)).toBe(-1);
  });
  it("visibleBands clamps and filters anomaly intervals", () => {
    const bands = visibleBands([{ id: 1, start_index: 5, end_index: 25 }, { id: 2, start_index: 100, end_index: 110 }], [10, 20, 30]);
    expect(bands).toHaveLength(1);
    expect(bands[0]).toMatchObject({ x1: 10, x2: 25 });
  });
});
