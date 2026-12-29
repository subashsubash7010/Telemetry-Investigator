// Field definitions mirror the backend validation limits (backend/app/schemas/config.py).
export const DETECTION_FIELDS = [
  { key: "contamination", label: "Contamination", min: 0.001, max: 0.3, step: 0.001, help: "Expected fraction of anomalous records (0.001 – 0.3)" },
  { key: "n_estimators", label: "Number of trees", min: 10, max: 1000, step: 10, int: true, help: "Isolation Forest estimators (10 – 1000)" },
  { key: "window_size", label: "Rolling window (samples)", min: 2, max: 100, step: 1, int: true, help: "Window for temporal features (2 – 100)" },
  { key: "train_fraction", label: "Training fraction", min: 0.1, max: 1, step: 0.05, help: "Leading share of data used to fit the model (0.1 – 1.0)" },
  { key: "random_state", label: "Random seed", min: 0, max: 1000000, step: 1, int: true, help: "For reproducible results" },
  { key: "merge_gap", label: "Merge gap (samples)", min: 0, max: 100, step: 1, int: true, help: "Merge flagged records closer than this" },
  { key: "min_interval_length", label: "Minimum interval length", min: 1, max: 1000, step: 1, int: true, help: "Discard shorter intervals" },
];

export const SIMULATION_FIELDS = [
  { key: "n_records", label: "Records", min: 100, max: 50000, step: 100, int: true, help: "100 – 50,000" },
  { key: "interval_seconds", label: "Sampling interval (s)", min: 1, max: 3600, step: 1, int: true, help: "1 – 3600" },
  { key: "seed", label: "Random seed", min: 0, max: 1000000, step: 1, int: true, help: "Same seed → same data" },
  { key: "anomaly_count", label: "Injected anomalies", min: 0, max: 20, step: 1, int: true, help: "0 – 20" },
  { key: "noise_level", label: "Noise level", min: 0.1, max: 5, step: 0.1, help: "0.1 – 5.0" },
];

export function validateFields(fields, values) {
  const errors = {};
  fields.forEach((f) => {
    const raw = values[f.key];
    if (raw === "" || raw === null || raw === undefined) {
      errors[f.key] = "Required";
      return;
    }
    const n = Number(raw);
    if (!Number.isFinite(n)) errors[f.key] = "Must be a number";
    else if (f.int && !Number.isInteger(n)) errors[f.key] = "Must be a whole number";
    else if (n < f.min || n > f.max) errors[f.key] = `Must be between ${f.min} and ${f.max}`;
  });
  return errors;
}

export function toNumbers(fields, values) {
  const out = {};
  fields.forEach((f) => {
    out[f.key] = Number(values[f.key]);
  });
  return out;
}

export function toFormValues(fields, source) {
  const out = {};
  fields.forEach((f) => {
    out[f.key] = source && source[f.key] !== undefined ? String(source[f.key]) : "";
  });
  return out;
}

export function validateName(name) {
  const t = (name || "").trim();
  if (!t) return "Name is required";
  if (t.length > 200) return "Name must be at most 200 characters";
  return "";
}
