export default function StatCard({ label, value, hint, accent }) {
  return (
    <div className="card stat" style={accent ? { "--stat-accent": accent } : undefined} data-testid="stat-card">
      <div className="label">{label}</div>
      <div className="value">{value}</div>
      {hint ? <div className="hint">{hint}</div> : null}
    </div>
  );
}
