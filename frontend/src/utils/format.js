export const fmtNumber = (v, digits = 2) =>
  v === null || v === undefined || Number.isNaN(v) ? "–" : Number(v).toLocaleString(undefined, { maximumFractionDigits: digits });

export const fmtPercent = (v, digits = 2) =>
  v === null || v === undefined || Number.isNaN(v) ? "–" : `${Number(v).toFixed(digits)}%`;

export const fmtDateTime = (iso) => {
  if (!iso) return "–";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString(undefined, { year: "numeric", month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit" });
};

// value for <input type="datetime-local"> from an ISO string (no timezone conversion: data are timezone-naive)
export const toInputValue = (iso) => (iso ? String(iso).slice(0, 16) : "");

export const SEVERITY_COLORS = {
  Low: "#38bdf8",
  Medium: "#facc15",
  High: "#fb923c",
  Critical: "#f43f5e",
};

export const CHANNEL_META = {
  temperature: { label: "Temperature", unit: "°C", color: "#fb923c" },
  voltage: { label: "Voltage", unit: "V", color: "#22d3ee" },
  current: { label: "Current", unit: "A", color: "#a78bfa" },
  sensor_reading: { label: "Sensor reading", unit: "", color: "#4ade80" },
};

export const channelMeta = (name) => CHANNEL_META[name] || { label: name, unit: "", color: "#60a5fa" };

export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
