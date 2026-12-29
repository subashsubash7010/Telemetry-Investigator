import { Link } from "react-router-dom";
import { useApp } from "../context/AppContext";
import EmptyState from "./EmptyState";
import Loading from "./Loading";

/** Renders children only when a dataset (and optionally an analysis) is selected; shows helpful empty states otherwise. */
export default function Guard({ need = "analysis", children }) {
  const { initialising, dataset, analysis } = useApp();
  if (initialising) return <Loading label="Connecting to the backend…" />;
  if (!dataset) {
    return (
      <EmptyState title="No telemetry dataset yet" message="Generate simulated telemetry or upload a CSV file to get started.">
        <Link className="btn primary" to="/telemetry">
          Go to Telemetry Data
        </Link>
      </EmptyState>
    );
  }
  if (need === "analysis" && !analysis) {
    return (
      <EmptyState title="No analysis for this dataset" message={`Run anomaly detection on “${dataset.name}” to see results here.`}>
        <Link className="btn primary" to="/detection">
          Go to Anomaly Detection
        </Link>
      </EmptyState>
    );
  }
  return children;
}
