// Pearson correlation matrix drawn as a CSS grid. `diverging` colours negative values differently.
export function heatColor(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return "transparent";
  const a = Math.min(1, Math.abs(value));
  return value >= 0 ? `rgba(34, 211, 238, ${0.08 + a * 0.75})` : `rgba(244, 63, 94, ${0.08 + a * 0.75})`;
}

export default function CorrelationHeatmap({ data, label }) {
  if (!data || !data.channels || !data.matrix) {
    return <div className="muted small">Not enough records to compute this matrix.</div>;
  }
  const { channels, matrix } = data;
  const n = channels.length;
  return (
    <div className="heat" role="table" aria-label={label || "Correlation matrix"} style={{ gridTemplateColumns: `90px repeat(${n}, minmax(0, 1fr))` }}>
      <div />
      {channels.map((c) => (
        <div className="heat-head" key={`h-${c}`}>
          {c}
        </div>
      ))}
      {matrix.map((row, i) => (
        <RowCells key={channels[i]} name={channels[i]} row={row} />
      ))}
    </div>
  );
}

function RowCells({ name, row }) {
  return (
    <>
      <div className="heat-head" style={{ justifyContent: "end", textAlign: "right" }}>
        {name}
      </div>
      {row.map((v, j) => (
        <div key={j} className="heat-cell" data-testid="heat-cell" style={{ background: heatColor(v) }} title={`${name}: ${Number(v).toFixed(3)}`}>
          {Number(v).toFixed(2)}
        </div>
      ))}
    </>
  );
}
