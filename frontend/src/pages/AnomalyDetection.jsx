import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { useAsync } from "../hooks/useAsync";
import Guard from "../components/Guards";
import PageHeader from "../components/PageHeader";
import FieldGrid from "../components/FieldGrid";
import StatCard from "../components/StatCard";
import ScoreChart from "../components/ScoreChart";
import DataTable from "../components/DataTable";
import SeverityBadge from "../components/SeverityBadge";
import ConfirmDialog from "../components/ConfirmDialog";
import ErrorBanner from "../components/ErrorBanner";
import Loading from "../components/Loading";
import Notice from "../components/Notice";
import { DETECTION_FIELDS, toFormValues, toNumbers, validateFields } from "../utils/forms";
import { fmtDateTime, fmtNumber, fmtPercent } from "../utils/format";

function Results({ analysis }) {
  const navigate = useNavigate();
  const series = useAsync(() => api.getSeries(analysis.id, { max_points: 2000 }), [analysis.id]);
  const anomalies = useAsync(() => api.getAnomalies(analysis.id, { limit: 1000 }), [analysis.id]);
  const s = analysis.summary;

  return (
    <div className="stack">
      <div className="grid cols-4">
        <StatCard label="Records analysed" value={fmtNumber(s.n_records, 0)} hint={`model fitted on first ${fmtNumber(s.n_train, 0)}`} />
        <StatCard label="Anomalous records" value={fmtNumber(s.n_anomalous_records, 0)} hint={fmtPercent(s.anomaly_percentage)} accent="#f43f5e" />
        <StatCard label="Anomaly intervals" value={fmtNumber(s.n_intervals, 0)} hint={Object.entries(s.severity_counts).map(([k, v]) => `${k[0]}:${v}`).join("  ")} accent="#fb923c" />
        <StatCard label="Score threshold" value={fmtNumber(s.threshold, 4)} hint={`analysis took ${s.duration_seconds}s`} accent="#facc15" />
      </div>
      {series.loading && !series.data ? <Loading label="Loading score chart…" /> : null}
      {series.error ? <ErrorBanner error={series.error} onRetry={series.reload} /> : null}
      {series.data ? <ScoreChart series={series.data} anomalies={anomalies.data || []} /> : null}
      <div className="card">
        <h2>Detected anomaly intervals</h2>
        <div className="card-sub">Click a row to investigate the candidate contributing channels.</div>
        {anomalies.error ? <ErrorBanner error={anomalies.error} onRetry={anomalies.reload} /> : null}
        <DataTable
          columns={[
            { key: "id", label: "ID" },
            { key: "start_time", label: "Start", render: (a) => fmtDateTime(a.start_time) },
            { key: "end_time", label: "End", render: (a) => fmtDateTime(a.end_time) },
            { key: "n_points", label: "Points", align: "right" },
            { key: "n_flagged", label: "Flagged", align: "right" },
            { key: "peak_score", label: "Peak score", align: "right", render: (a) => fmtNumber(a.peak_score, 3) },
            { key: "severity", label: "Severity", render: (a) => <SeverityBadge severity={a.severity} /> },
            { key: "top", label: "Top candidate", render: (a) => (a.top_candidate ? `${a.top_candidate.channel} (${fmtNumber(a.top_candidate.evidence_score, 2)})` : "–") },
          ]}
          rows={anomalies.data || []}
          onRowClick={(a) => navigate(`/root-cause?anomaly=${a.id}`)}
          emptyMessage="No anomaly intervals were detected with this configuration."
        />
      </div>
    </div>
  );
}

function DetectionContent() {
  const { dataset, analysis, analysisId, refreshAll, selectAnalysis } = useApp();
  const settings = useAsync(() => api.getSettings(), []);
  const [values, setValues] = useState(null);
  const [errors, setErrors] = useState({});
  const [channels, setChannels] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    if (settings.data && !values) setValues(toFormValues(DETECTION_FIELDS, settings.data.detection));
  }, [settings.data, values]);
  useEffect(() => setChannels(dataset.channels), [dataset.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const run = async () => {
    const e = validateFields(DETECTION_FIELDS, values);
    if (!channels.length) e.channels = "Select at least one channel";
    setErrors(e);
    if (Object.keys(e).length) return;
    setBusy(true);
    setError(null);
    setSuccess(null);
    try {
      const config = { ...toNumbers(DETECTION_FIELDS, values), channels: channels.length === dataset.channels.length ? null : channels };
      const a = await api.runAnalysis({ dataset_id: dataset.id, config });
      await refreshAll();
      selectAnalysis(a.id);
      setSuccess(`Analysis #${a.id} finished: ${a.summary.n_intervals} anomaly interval(s) in ${a.summary.duration_seconds}s.`);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    setConfirmDelete(false);
    try {
      await api.deleteAnalysis(analysisId);
      await refreshAll();
      setSuccess("Analysis deleted.");
    } catch (err) {
      setError(err);
    }
  };

  const toggle = (c) => setChannels((cur) => (cur.includes(c) ? cur.filter((x) => x !== c) : [...cur, c]));

  return (
    <>
      <PageHeader title="Anomaly Detection" subtitle={`Isolation Forest on ${dataset.name} (${fmtNumber(dataset.n_records, 0)} records).`} />
      <div className="card">
        <h2>Detection settings</h2>
        <div className="card-sub">Defaults come from Settings. Unsupervised: “anomalous” means statistically unusual, not necessarily faulty.</div>
        {settings.loading || !values ? <Loading label="Loading settings…" /> : (
          <>
            <FieldGrid fields={DETECTION_FIELDS} values={values} errors={errors} idPrefix="det" onChange={(k, v) => setValues({ ...values, [k]: v })} />
            <div className="form-field mt">
              <label>Channels to analyse</label>
              <div className="checks">
                {dataset.channels.map((c) => (
                  <label key={c}>
                    <input type="checkbox" checked={channels.includes(c)} onChange={() => toggle(c)} /> {c}
                  </label>
                ))}
              </div>
              {errors.channels ? <div className="err">{errors.channels}</div> : null}
            </div>
            <div className="row mt">
              <button className="btn primary" onClick={run} disabled={busy}>{busy ? "Running detection…" : "Run anomaly detection"}</button>
              {analysis ? <button className="btn danger" onClick={() => setConfirmDelete(true)}>Delete selected analysis</button> : null}
            </div>
          </>
        )}
        {error ? <div className="mt"><ErrorBanner error={error} /></div> : null}
        {success ? <div className="mt"><Notice kind="success">{success} <Link to="/">Open dashboard →</Link></Notice></div> : null}
        {dataset.has_ground_truth && Number(values?.train_fraction) === 1 ? (
          <div className="mt"><Notice kind="info">This dataset contains injected faults. With a training fraction of 1.0 the model is fitted on data that include them; use 0.2 to keep evaluation data separate.</Notice></div>
        ) : null}
      </div>
      <div className="mt">{analysis ? <Results analysis={analysis} /> : <Notice kind="info">No analysis yet for this dataset. Run detection above.</Notice>}</div>
      <ConfirmDialog open={confirmDelete} danger title="Delete analysis?" message={`Analysis #${analysisId} and its results will be permanently deleted.`} confirmLabel="Delete" onConfirm={remove} onCancel={() => setConfirmDelete(false)} />
    </>
  );
}

export default function AnomalyDetection() {
  return (
    <Guard need="dataset">
      <DetectionContent />
    </Guard>
  );
}
