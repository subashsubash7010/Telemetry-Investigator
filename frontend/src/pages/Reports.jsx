import { Fragment, useState } from "react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { useAsync } from "../hooks/useAsync";
import Guard from "../components/Guards";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import SeverityBadge from "../components/SeverityBadge";
import ErrorBanner from "../components/ErrorBanner";
import Loading from "../components/Loading";
import Notice from "../components/Notice";
import { downloadBlob, fmtDateTime, fmtNumber, fmtPercent } from "../utils/format";

const DOWNLOADS = [
  { kind: "pdf", label: "Download PDF report", primary: true },
  { kind: "anomalies.csv", label: "Export anomaly intervals (CSV)" },
  { kind: "records.csv", label: "Export anomalous records (CSV)" },
];

function ReportsContent() {
  const { analysisId, analysis } = useApp();
  const summary = useAsync(() => api.reportSummary(analysisId), [analysisId]);
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(null);
  const [done, setDone] = useState(null);

  const download = async (kind) => {
    setBusy(kind);
    setError(null);
    setDone(null);
    try {
      const { blob, filename } = await api.downloadReport(analysisId, kind);
      downloadBlob(blob, filename);
      setDone(`Saved ${filename}`);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(null);
    }
  };

  const d = summary.data;
  return (
    <>
      <PageHeader title="Reports" subtitle={`Export results of analysis #${analysis.id}.`} />
      <div className="card">
        <h2>Export</h2>
        <div className="card-sub">The PDF contains dataset information, model configuration, detected anomalies, candidate rankings and the limitations of the analysis.</div>
        <div className="row">
          {DOWNLOADS.map((b) => (
            <button key={b.kind} className={`btn ${b.primary ? "primary" : ""}`} onClick={() => download(b.kind)} disabled={busy !== null}>
              {busy === b.kind ? "Preparing…" : b.label}
            </button>
          ))}
        </div>
        {error ? <div className="mt"><ErrorBanner error={error} /></div> : null}
        {done ? <div className="mt"><Notice kind="success">{done}</Notice></div> : null}
      </div>

      {summary.loading && !d ? <Loading label="Building report preview…" /> : null}
      {summary.error ? <div className="mt"><ErrorBanner error={summary.error} onRetry={summary.reload} /></div> : null}
      {d ? (
        <div className="stack mt">
          <div className="grid cols-2">
            <div className="card">
              <h2>Dataset</h2>
              <dl className="kv mt">
                <dt>Name</dt><dd>{d.dataset.name}</dd>
                <dt>Source</dt><dd>{d.dataset.source === "simulated" ? "Simulated (synthetic)" : "Uploaded CSV"}</dd>
                <dt>Records</dt><dd>{fmtNumber(d.dataset.records, 0)}</dd>
                <dt>Channels</dt><dd>{d.dataset.channels.join(", ")}</dd>
                <dt>Time range</dt><dd>{fmtDateTime(d.dataset.time_start)} → {fmtDateTime(d.dataset.time_end)}</dd>
              </dl>
            </div>
            <div className="card">
              <h2>Model configuration</h2>
              <dl className="kv mt">
                {Object.entries(d.analysis.config).map(([k, v]) => (
                  <Fragment key={k}><dt>{k}</dt><dd>{Array.isArray(v) ? v.join(", ") : v === null ? "all channels" : String(v)}</dd></Fragment>
                ))}
              </dl>
            </div>
          </div>
          <div className="card">
            <h2>Summary</h2>
            <dl className="kv mt">
              <dt>Total / normal / anomalous</dt><dd>{d.analysis.summary.n_records} / {d.analysis.summary.n_normal_records} / {d.analysis.summary.n_anomalous_records}</dd>
              <dt>Anomaly percentage</dt><dd>{fmtPercent(d.analysis.summary.anomaly_percentage)}</dd>
              <dt>Anomaly intervals</dt><dd>{d.analysis.summary.n_intervals}</dd>
              <dt>Score threshold</dt><dd>{fmtNumber(d.analysis.summary.threshold, 4)}</dd>
            </dl>
          </div>
          <div className="card">
            <h2>Anomalies included in the report</h2>
            <DataTable
              columns={[
                { key: "id", label: "ID" },
                { key: "start_time", label: "Start", render: (a) => fmtDateTime(a.start_time) },
                { key: "end_time", label: "End", render: (a) => fmtDateTime(a.end_time) },
                { key: "severity", label: "Severity", render: (a) => <SeverityBadge severity={a.severity} /> },
                { key: "top", label: "Top candidate", render: (a) => a.top_candidate?.channel ?? "–" },
              ]}
              rows={d.anomalies}
              emptyMessage="No anomaly intervals were detected."
            />
          </div>
          <div className="card">
            <h2>Limitations stated in the report</h2>
            <ul className="small muted" style={{ paddingLeft: 18 }}>
              {d.limitations.map((l) => <li key={l}>{l}</li>)}
            </ul>
          </div>
        </div>
      ) : null}
    </>
  );
}

export default function Reports() {
  return (
    <Guard need="analysis">
      <ReportsContent />
    </Guard>
  );
}
