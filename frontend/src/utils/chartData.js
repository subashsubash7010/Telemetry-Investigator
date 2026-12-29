// Helpers shared by the time-series charts.
export function nearestIndex(sortedIndices, value) {
  if (!sortedIndices.length) return -1;
  let lo = 0;
  let hi = sortedIndices.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (sortedIndices[mid] < value) lo = mid + 1;
    else hi = mid;
  }
  if (lo > 0 && Math.abs(sortedIndices[lo - 1] - value) <= Math.abs(sortedIndices[lo] - value)) return lo - 1;
  return lo;
}

export function makeTimeLookup(indices, timestamps) {
  return (value) => {
    const i = nearestIndex(indices, value);
    return i < 0 ? "" : timestamps[i];
  };
}

export function shortTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString(undefined, { month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit" });
}

/** Keep only anomaly bands that overlap the visible index range and clamp them to it. */
export function visibleBands(anomalies, indices) {
  if (!indices.length) return [];
  const lo = indices[0];
  const hi = indices[indices.length - 1];
  return anomalies
    .filter((a) => a.end_index >= lo && a.start_index <= hi)
    .map((a) => ({ ...a, x1: Math.max(a.start_index, lo), x2: Math.min(a.end_index, hi) }));
}
