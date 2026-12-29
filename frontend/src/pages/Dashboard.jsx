import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { useAsync } from "../hooks/useAsync";
import Guard from "../components/Guards";
import PageHeader from "../components/PageHeader";
import StatCard from "../components/StatCard";
import TelemetryChart from "../components/TelemetryChart";
import ScoreChart from "../components/ScoreChart";
import CorrelationHeatmap from "../components/CorrelationHeatmap";
import DataTable from "../components/DataTable";
import SeverityBadge from "../components/SeverityBadge";
import DateRangeFilter from "../components/DateRangeFilter";
import ErrorBanner from "../components/ErrorBanner";
import Loading from "../components/Loading";
import { fmtDateTime, fmtNumber, fmtPercent } from "../utils/format";

function DashboardContent() {
  const { analysis, analysisId, dataset, range, setRange } = useApp();
  const invalidRange = Boolean(range.start && range.end && range.start > range.end);
  const params = useMemo(() => (invalidRange ? {} : { start: range.start || undefined, end: range.end || undefined }), [range, invalidRange]);

  const stats = useAsync(() => api.getStats(analysisId, params), [analysisId, params.start, params.end]);
  const series = useAsync(() => api.getSeries(analysisId, { ...params, max_points: 1500 }), [analysisId, params.start, params.end]);
  const anomalies = useAsync(() => api.getAnomalies(analysisId, { ...params, limit: 500 }), [analysisId, params.start, params.end]);
  const analytics = useAsync(() => api.getAnalytics(analysisId), [analysisId]);

  const [selected, setSelected] = useState(null);
  const list = anomalies.data || [];
  useEffect(() => {
    if (!list.length) setSelected(null);
    else if (!list.some((a) => a.id === selected)) setSelected([...list].sort((a, b) => b.severity_index - a.severity_index)[0].id);
  }, [list, selected]);
  const investigation = useAsync(() => api.getInvestigation(analysisId, { anomaly_id: selected }), [analysisId, selected], Boolean(selected));
  const inv = investigation.data?.investigations?.[0];

  const firstError = stats.error || series.error || anomalies.error;
  const channels = series.data ? Object.keys(series.data.channels) : [];
  const s = stats.data;
  const recent = [...list].sort((a, b) => b.start_index - a.start_index).slice(0, 8);

  return (
    <>
      <PageHeader title="Mission Dashboard" subtitle={`${dataset.name} · analysis #${analysis.id} · ${dataset.source === "simulated" ? "simulated telemetry" : "uploaded data"}`}>
        <DateRangeFilter range={range} setRange={setRange} min={dataset.time_start} max={dataset.time_end} />
      </PageHeader>
      {firstError ? <ErrorBanner error={firstError} onRetry={() => { stats.reload(); series.reload(); anomalies.reload(); }} /> : null}

      <div className="grid cols-4 mt">
        <StatCard label="Total telemetry records" value={s ? fmtNumber(s.total_records, 0) : "…"} hint={range.start || range.end ? "within selected range" : "entire dataset"} />
        <StatCard label="Normal records" value={s ? fmtNumber(s.normal_records, 0) : "…"} accent="#4ade80" />
        <StatCard label="Detected anomalies" value={s ? fmtNumber(s.anomalous_records, 0) : "…"} hint={s ? `${s.anomaly_intervals} interval(s)` : ""} accent="#f43f5e" />
        <StatCard label="Anomaly percentage" value={s ? fmtPercent(s.anomaly_percentage) : "…"} hint="of records in range" accent="#facc15" />
      </div>

      <div className="card mt">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <div>
            <h2>Anomaly severity</h2>
            <div className="card-sub">Relative to the largest score in this dataset; not an engineering severity rating.</div>
          </div>
          <div className="row">
            {s ? ["Low", "Medium", "High", "Critical"].map((k) => (
              <span key={k} className="row" style={{ gap: 6 }}>
                <SeverityBadge severity={k} /> <strong>{s.severity_counts[k]}</strong>
              </span>
            )) : null}
          </div>
        </div>
      </div>

      {series.loading && !series.data ? <Loading label="Loading telemetry charts…" /> : null}
      {series.data ? (
        <div className="grid cols-2 mt">
          {channels.map((c) => (
            <TelemetryChart key={c} channel={c} series={series.data} anomalies={list} />
          ))}
          <div style={{ gridColumn: "1 / -1" }}>
            <ScoreChart series={series.data} anomalies={list} />
          </div>
        </div>
      ) : null}
      <div className="legend">
        <span><i style={{ background: "#f43f5e" }} />flagged record</span>
        <span><i style={{ background: "#f43f5e55" }} />anomaly interval (colour = severity)</span>
        <span><i style={{ background: "#facc15" }} />score threshold</span>
      </div>

      <div className="grid cols-2 mt">
        <div className="card">
          <h2>Root-cause candidate ranking</h2>
          <div className="card-sub">
            {inv ? `Anomaly #${inv.anomaly_id} (${fmtDateTime(inv.start_time)}) — most severe in range` : "Select an anomaly to see its candidates."}
          </div>
          {investigation.loading ? <Loading /> : null}
          {inv ? (
            <>
              <DataTable
                rowKey="channel"
                columns={[
                  { key: "rank", label: "#" },
                  { key: "channel", label: "Channel" },
                  { key: "evidence_score", label: "Evidence", render: (c) => (
                    <div className="row" style={{ gap: 8 }}>
                      <div className="bar" style={{ width: 90 }}><span style={{ width: `${c.evidence_score * 100}%` }} /></div>
                      {fmtNumber(c.evidence_score, 2)}
                    </div>
                  ) },
                  { key: "deviation_sigma", label: "Deviation (σ)", align: "right", render: (c) => `${c.deviation_sigma >= 0 ? "+" : ""}${fmtNumber(c.deviation_sigma, 1)}` },
                ]}
                rows={inv.candidates}
              />
              <p className="muted small">Candidates are statistical associations, not proven causes. <Link to={`/root-cause?anomaly=${inv.anomaly_id}`}>See the evidence →</Link></p>
            </>
          ) : null}
          {!inv && !investigation.loading ? <p className="muted">No anomaly intervals in the selected range.</p> : null}
        </div>
        <div className="card">
          <h2>Correlation heatmap</h2>
          <div className="card-sub">Pearson correlation across the whole dataset</div>
          {analytics.loading && !analytics.data ? <Loading /> : <CorrelationHeatmap data={analytics.data?.correlation_all} label="Correlation of all records" />}
          {analytics.error ? <ErrorBanner error={analytics.error} /> : null}
        </div>
      </div>

      <div className="card mt">
        <h2>Recent anomalies</h2>
        <div className="card-sub">Latest intervals in the selected range</div>
        <DataTable
          columns={[
            { key: "id", label: "ID" },
            { key: "start_time", label: "Start", render: (a) => fmtDateTime(a.start_time) },
            { key: "end_time", label: "End", render: (a) => fmtDateTime(a.end_time) },
            { key: "n_points", label: "Points", align: "right" },
            { key: "peak_score", label: "Peak score", align: "right", render: (a) => fmtNumber(a.peak_score, 3) },
            { key: "severity", label: "Severity", render: (a) => <SeverityBadge severity={a.severity} /> },
            { key: "top_candidate", label: "Top candidate", render: (a) => a.top_candidate?.channel ?? "–" },
          ]}
          rows={recent}
          emptyMessage="No anomaly intervals in the selected range."
        />
      </div>
    </>
  );
}

export default function Dashboard() {
  return (
    <Guard need="analysis">
      <DashboardContent />
    </Guard>
  );
}
