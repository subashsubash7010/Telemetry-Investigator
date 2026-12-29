import { useEffect, useState } from "react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { useAsync } from "../hooks/useAsync";
import PageHeader from "../components/PageHeader";
import FieldGrid from "../components/FieldGrid";
import ConfirmDialog from "../components/ConfirmDialog";
import ErrorBanner from "../components/ErrorBanner";
import Loading from "../components/Loading";
import Notice from "../components/Notice";
import { DETECTION_FIELDS, SIMULATION_FIELDS, toFormValues, toNumbers, validateFields, validateName } from "../utils/forms";
import { fmtDateTime } from "../utils/format";

const GAP_FIELD = [{ key: "max_gap_samples", label: "Max gap to fill (samples)", min: 0, max: 100, step: 1, int: true, help: "Longer gaps are removed during preprocessing" }];

export default function Settings() {
  const { health, healthError, refreshHealth, refreshAll } = useApp();
  const settings = useAsync(() => api.getSettings(), []);
  const [det, setDet] = useState(null);
  const [sim, setSim] = useState(null);
  const [simName, setSimName] = useState("");
  const [gap, setGap] = useState(null);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [saved, setSaved] = useState(false);
  const [scope, setScope] = useState("analyses");
  const [confirm, setConfirm] = useState(false);
  const [resetResult, setResetResult] = useState(null);

  useEffect(() => {
    const s = settings.data;
    if (!s) return;
    setDet(toFormValues(DETECTION_FIELDS.filter((f) => f.key in s.detection), s.detection));
    setSim(toFormValues(SIMULATION_FIELDS, s.simulation));
    setSimName(s.simulation.name);
    setGap(toFormValues(GAP_FIELD, s));
  }, [settings.data]);

  const save = async () => {
    const detFields = DETECTION_FIELDS;
    const e = { ...validateFields(detFields, det), ...validateFields(SIMULATION_FIELDS, sim), ...validateFields(GAP_FIELD, gap) };
    const ne = validateName(simName);
    if (ne) e.simName = ne;
    setErrors(e);
    setSaved(false);
    if (Object.keys(e).length) return;
    setSaving(true);
    setError(null);
    try {
      await api.saveSettings({
        detection: { ...settings.data.detection, ...toNumbers(detFields, det) },
        simulation: { ...toNumbers(SIMULATION_FIELDS, sim), name: simName.trim() },
        max_gap_samples: Number(gap.max_gap_samples),
      });
      setSaved(true);
      settings.reload();
    } catch (err) {
      setError(err);
    } finally {
      setSaving(false);
    }
  };

  const doReset = async () => {
    setConfirm(false);
    try {
      const r = await api.resetData(scope);
      setResetResult(`Deleted ${r.analyses_deleted} analysis result(s)${scope === "all" ? ` and ${r.datasets_deleted} dataset(s)` : ""}.`);
      await refreshAll();
    } catch (err) {
      setError(err);
    }
  };

  return (
    <>
      <PageHeader title="Settings" subtitle="Defaults for detection and simulation, API status and data reset." />
      <div className="grid cols-2">
        <div className="card">
          <h2>API status</h2>
          <div className="row mt">
            <span className="pill"><span className={`dot ${health && health.status === "ok" ? "ok" : "bad"}`} />{health ? `Status: ${health.status}` : "Offline"}</span>
            <button className="btn small" onClick={refreshHealth}>Refresh</button>
          </div>
          {health ? (
            <dl className="kv mt">
              <dt>Version</dt><dd>{health.version}</dd>
              <dt>Database</dt><dd>{health.database}</dd>
              <dt>Datasets / analyses</dt><dd>{health.datasets} / {health.analyses}</dd>
              <dt>Server time (UTC)</dt><dd>{fmtDateTime(health.time)}</dd>
            </dl>
          ) : <div className="mt"><ErrorBanner error={healthError || "The backend is not reachable."} /></div>}
          <p className="muted small mt">API documentation (Swagger): <a href="/docs" target="_blank" rel="noreferrer">/docs</a> on the backend server (http://localhost:8000/docs).</p>
        </div>

        <div className="card">
          <h2>Reset analysis</h2>
          <div className="card-sub">Remove stored results. This cannot be undone.</div>
          <div className="form-field">
            <label htmlFor="reset-scope">What to delete</label>
            <select id="reset-scope" value={scope} onChange={(e) => setScope(e.target.value)}>
              <option value="analyses">Analyses only (keep datasets)</option>
              <option value="all">Everything (datasets and analyses)</option>
            </select>
          </div>
          <div className="row mt"><button className="btn danger" onClick={() => setConfirm(true)}>Reset…</button></div>
          {resetResult ? <div className="mt"><Notice kind="success">{resetResult}</Notice></div> : null}
        </div>
      </div>

      <div className="card mt">
        <h2>Default settings</h2>
        <div className="card-sub">Used as the starting values on the Anomaly Detection and Telemetry Data pages.</div>
        {settings.loading && !det ? <Loading /> : null}
        {settings.error ? <ErrorBanner error={settings.error} onRetry={settings.reload} /> : null}
        {det && sim && gap ? (
          <div className="stack">
            <div>
              <h4 className="muted small">Anomaly detection and model configuration (Isolation Forest)</h4>
              <FieldGrid fields={DETECTION_FIELDS} values={det} errors={errors} idPrefix="sd" onChange={(k, v) => setDet({ ...det, [k]: v })} />
            </div>
            <div>
              <h4 className="muted small">Simulated dataset defaults</h4>
              <div className="form-field" style={{ maxWidth: 360, marginBottom: 12 }}>
                <label htmlFor="s-name">Default dataset name</label>
                <input id="s-name" type="text" value={simName} className={errors.simName ? "invalid" : ""} onChange={(e) => setSimName(e.target.value)} />
                {errors.simName ? <div className="err">{errors.simName}</div> : null}
              </div>
              <FieldGrid fields={SIMULATION_FIELDS} values={sim} errors={errors} idPrefix="ss" onChange={(k, v) => setSim({ ...sim, [k]: v })} />
            </div>
            <div>
              <h4 className="muted small">Dataset configuration</h4>
              <FieldGrid fields={GAP_FIELD} values={gap} errors={errors} idPrefix="sg" onChange={(k, v) => setGap({ ...gap, [k]: v })} />
            </div>
            <div className="row">
              <button className="btn primary" onClick={save} disabled={saving}>{saving ? "Saving…" : "Save settings"}</button>
            </div>
          </div>
        ) : null}
        {error ? <div className="mt"><ErrorBanner error={error} /></div> : null}
        {saved ? <div className="mt"><Notice kind="success">Settings saved.</Notice></div> : null}
      </div>

      <ConfirmDialog
        open={confirm}
        danger
        title={scope === "all" ? "Delete all data?" : "Delete all analyses?"}
        message={scope === "all" ? "All datasets and analysis results will be permanently deleted." : "All analysis results will be permanently deleted. Datasets are kept."}
        confirmLabel="Delete"
        onConfirm={doReset}
        onCancel={() => setConfirm(false)}
      />
    </>
  );
}
