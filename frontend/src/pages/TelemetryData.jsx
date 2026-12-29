import { useEffect, useState } from "react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { useAsync } from "../hooks/useAsync";
import PageHeader from "../components/PageHeader";
import FieldGrid from "../components/FieldGrid";
import DataTable from "../components/DataTable";
import ConfirmDialog from "../components/ConfirmDialog";
import ErrorBanner from "../components/ErrorBanner";
import Loading from "../components/Loading";
import Notice from "../components/Notice";
import EmptyState from "../components/EmptyState";
import { SIMULATION_FIELDS, toFormValues, toNumbers, validateFields, validateName } from "../utils/forms";
import { fmtDateTime, fmtNumber } from "../utils/format";

const MAX_UPLOAD_MB = 20;
const PAGE = 20;

function SimulateCard({ onCreated }) {
  const [name, setName] = useState("Simulated telemetry");
  const [values, setValues] = useState(toFormValues(SIMULATION_FIELDS, { n_records: 2000, interval_seconds: 60, seed: 42, anomaly_count: 4, noise_level: 1 }));
  const [errors, setErrors] = useState({});
  const [nameError, setNameError] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const submit = async () => {
    const e = validateFields(SIMULATION_FIELDS, values);
    const ne = validateName(name);
    setErrors(e);
    setNameError(ne);
    if (Object.keys(e).length || ne) return;
    setBusy(true);
    setError(null);
    try {
      const ds = await api.simulateDataset({ name: name.trim(), ...toNumbers(SIMULATION_FIELDS, values) });
      await onCreated(ds, `Simulated dataset “${ds.name}” created with ${fmtNumber(ds.n_records, 0)} records.`);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card">
      <h2>Generate simulated telemetry</h2>
      <div className="card-sub">Synthetic orbit-driven data with labelled injected faults. Not real spacecraft measurements.</div>
      <div className="form-field" style={{ marginBottom: 14 }}>
        <label htmlFor="sim-name">Dataset name</label>
        <input id="sim-name" type="text" value={name} className={nameError ? "invalid" : ""} onChange={(e) => setName(e.target.value)} />
        {nameError ? <div className="err">{nameError}</div> : null}
      </div>
      <FieldGrid fields={SIMULATION_FIELDS} values={values} errors={errors} idPrefix="sim" onChange={(k, v) => setValues({ ...values, [k]: v })} />
      <div className="row mt">
        <button className="btn primary" onClick={submit} disabled={busy}>
          {busy ? "Generating…" : "Generate dataset"}
        </button>
      </div>
      {error ? <div className="mt"><ErrorBanner error={error} /></div> : null}
    </div>
  );
}

function UploadCard({ onCreated }) {
  const [file, setFile] = useState(null);
  const [name, setName] = useState("");
  const [fileError, setFileError] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const choose = (f) => {
    setError(null);
    if (!f) {
      setFile(null);
      setFileError("");
      return;
    }
    if (!f.name.toLowerCase().endsWith(".csv")) setFileError("Only .csv files are supported.");
    else if (f.size > MAX_UPLOAD_MB * 1024 * 1024) setFileError(`The file is larger than ${MAX_UPLOAD_MB} MB.`);
    else if (f.size === 0) setFileError("The file is empty.");
    else setFileError("");
    setFile(f);
  };

  const submit = async () => {
    if (!file) return setFileError("Choose a CSV file first.");
    if (fileError) return;
    setBusy(true);
    setError(null);
    try {
      const ds = await api.uploadDataset(file, name.trim() || undefined);
      await onCreated(ds, `Uploaded “${ds.name}”: ${fmtNumber(ds.n_records, 0)} valid records, ${ds.channels.length} channel(s).`);
      setFile(null);
      setName("");
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card">
      <h2>Upload a CSV file</h2>
      <div className="card-sub">Needs a timestamp column (e.g. 2025-01-01 00:00:00) and numeric channel columns. Optional 0/1 “label” column enables evaluation.</div>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="up-file">CSV file</label>
          <input id="up-file" type="file" accept=".csv,text/csv" aria-invalid={Boolean(fileError)} onChange={(e) => choose(e.target.files[0] || null)} />
          {fileError ? <div className="err">{fileError}</div> : <div className="help">Maximum {MAX_UPLOAD_MB} MB</div>}
        </div>
        <div className="form-field">
          <label htmlFor="up-name">Dataset name (optional)</label>
          <input id="up-name" type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="Defaults to the file name" />
        </div>
      </div>
      <div className="row mt">
        <button className="btn primary" onClick={submit} disabled={busy}>
          {busy ? "Uploading…" : "Upload and validate"}
        </button>
      </div>
      {error ? <div className="mt"><ErrorBanner error={error} /></div> : null}
    </div>
  );
}

function DatasetDetails({ dataset, onChanged }) {
  const [offset, setOffset] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [done, setDone] = useState(null);
  useEffect(() => setOffset(0), [dataset.id]);

  const page = useAsync(() => api.datasetData(dataset.id, { offset, limit: PAGE }), [dataset.id, offset, dataset.preprocess_report]);
  const v = dataset.validation_report || {};
  const pre = dataset.preprocess_report;

  const preprocess = async () => {
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      await api.preprocessDataset(dataset.id);
      await onChanged();
      setDone("Preprocessing finished. The cleaned data are now used for analysis.");
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const columns = (page.data?.columns || []).map((c) => ({
    key: c,
    label: c,
    align: c === "timestamp" || c === "fault_channel" || c === "anomaly_type" ? undefined : "right",
    render: (r) => (c === "timestamp" ? fmtDateTime(r[c]) : typeof r[c] === "number" ? fmtNumber(r[c], 3) : r[c] || "–"),
  }));

  return (
    <div className="stack">
      <div className="grid cols-2">
        <div className="card">
          <h2>Dataset information</h2>
          <dl className="kv mt">
            <dt>Name</dt><dd>{dataset.name}</dd>
            <dt>Source</dt><dd>{dataset.source === "simulated" ? "Simulated (synthetic)" : "Uploaded CSV"}</dd>
            <dt>Records</dt><dd>{fmtNumber(dataset.n_records, 0)}</dd>
            <dt>Channels</dt><dd>{dataset.channels.join(", ")}</dd>
            <dt>Time range</dt><dd>{fmtDateTime(dataset.time_start)} → {fmtDateTime(dataset.time_end)}</dd>
            <dt>Ground-truth labels</dt><dd>{dataset.has_ground_truth ? "Yes (used only for evaluation)" : "No"}</dd>
            <dt>Rows read / kept</dt><dd>{v.rows_read} / {v.rows_kept}</dd>
            <dt>Invalid timestamps</dt><dd>{v.invalid_timestamp_rows ?? 0}</dd>
            <dt>Missing values</dt><dd>{v.missing_per_channel ? Object.entries(v.missing_per_channel).map(([k, n]) => `${k}: ${n}`).join(" · ") : "–"}</dd>
          </dl>
          {(v.warnings || []).map((w) => (
            <div className="mt" key={w}><Notice kind="warn">{w}</Notice></div>
          ))}
        </div>
        <div className="card">
          <h2>Preprocessing</h2>
          <div className="card-sub">Sort, remove duplicate timestamps, fill short gaps, inspect outliers (reported, not removed).</div>
          <div className="row">
            <button className="btn primary" onClick={preprocess} disabled={busy}>{busy ? "Processing…" : pre ? "Re-run preprocessing" : "Run preprocessing"}</button>
          </div>
          {error ? <div className="mt"><ErrorBanner error={error} /></div> : null}
          {done ? <div className="mt"><Notice kind="success">{done}</Notice></div> : null}
          {pre ? (
            <dl className="kv mt">
              <dt>Rows in → out</dt><dd>{pre.rows_input} → {pre.rows_output}</dd>
              <dt>Duplicates removed</dt><dd>{pre.duplicate_timestamps_removed}</dd>
              <dt>Missing values filled</dt><dd>{Object.values(pre.missing_filled).reduce((a, b) => a + b, 0)}</dd>
              <dt>Rows dropped (long gaps)</dt><dd>{pre.rows_dropped_unfillable}</dd>
              <dt>Median interval</dt><dd>{pre.median_interval_seconds ?? "–"} s ({pre.irregular_intervals} irregular)</dd>
              <dt>Scaling</dt><dd className="small">{pre.scaling}</dd>
            </dl>
          ) : (
            <p className="muted mt">Not run yet. It runs automatically before the first analysis.</p>
          )}
          {(pre?.warnings || []).map((w) => <div className="mt" key={w}><Notice kind="warn">{w}</Notice></div>)}
        </div>
      </div>

      {pre ? (
        <div className="card">
          <h2>Channel statistics and outlier inspection</h2>
          <DataTable
            rowKey="channel"
            columns={[
              { key: "channel", label: "Channel" },
              { key: "mean", label: "Mean", align: "right", render: (r) => fmtNumber(r.mean, 3) },
              { key: "std", label: "Std dev", align: "right", render: (r) => fmtNumber(r.std, 3) },
              { key: "min", label: "Min", align: "right", render: (r) => fmtNumber(r.min, 3) },
              { key: "max", label: "Max", align: "right", render: (r) => fmtNumber(r.max, 3) },
              { key: "iqr", label: "IQR outliers", align: "right" },
              { key: "rz", label: "Robust-z > 3.5", align: "right" },
            ]}
            rows={dataset.channels.map((c) => ({
              channel: c,
              ...pre.channel_stats[c],
              iqr: pre.outlier_inspection[c].iqr_outliers,
              rz: pre.outlier_inspection[c].robust_z_outliers,
            }))}
          />
        </div>
      ) : null}

      <div className="card">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <div>
            <h2>Data preview</h2>
            <div className="card-sub">{page.data ? `Showing ${page.data.total ? offset + 1 : 0}–${Math.min(offset + PAGE, page.data.total)} of ${fmtNumber(page.data.total, 0)} (${page.data.source_file} data)` : ""}</div>
          </div>
          <div className="row">
            <button className="btn small" onClick={() => setOffset(Math.max(0, offset - PAGE))} disabled={offset === 0}>← Previous</button>
            <button className="btn small" onClick={() => setOffset(offset + PAGE)} disabled={!page.data || offset + PAGE >= page.data.total}>Next →</button>
          </div>
        </div>
        {page.loading && !page.data ? <Loading /> : null}
        {page.error ? <ErrorBanner error={page.error} onRetry={page.reload} /> : null}
        {page.data ? <DataTable columns={columns} rows={page.data.rows} rowKey="timestamp" emptyMessage="No records." /> : null}
      </div>
    </div>
  );
}

export default function TelemetryData() {
  const { datasets, dataset, datasetId, selectDataset, refreshAll, initialising } = useApp();
  const [notice, setNotice] = useState(null);
  const [toDelete, setToDelete] = useState(null);
  const [deleteError, setDeleteError] = useState(null);

  const created = async (ds, message) => {
    await refreshAll();
    selectDataset(ds.id);
    setNotice(message);
  };

  const confirmDelete = async () => {
    try {
      await api.deleteDataset(toDelete.id);
      setNotice(`Dataset “${toDelete.name}” was deleted together with its analyses.`);
      setToDelete(null);
      await refreshAll();
    } catch (e) {
      setDeleteError(e);
      setToDelete(null);
    }
  };

  return (
    <>
      <PageHeader title="Telemetry Data" subtitle="Generate, upload, validate and preprocess telemetry datasets." />
      {notice ? <div style={{ marginBottom: 16 }}><Notice kind="success">{notice}</Notice></div> : null}
      {deleteError ? <div style={{ marginBottom: 16 }}><ErrorBanner error={deleteError} /></div> : null}

      <div className="grid cols-2">
        <SimulateCard onCreated={created} />
        <UploadCard onCreated={created} />
      </div>

      <div className="card mt">
        <h2>Datasets</h2>
        <div className="card-sub">Select a dataset to inspect it. The selection is shared by every page.</div>
        {initialising ? <Loading /> : (
          <DataTable
            columns={[
              { key: "id", label: "ID" },
              { key: "name", label: "Name" },
              { key: "source", label: "Source", render: (d) => (d.source === "simulated" ? "Simulated" : "Upload") },
              { key: "n_records", label: "Records", align: "right", render: (d) => fmtNumber(d.n_records, 0) },
              { key: "channels", label: "Channels", render: (d) => d.channels.length },
              { key: "time_start", label: "From", render: (d) => fmtDateTime(d.time_start) },
              { key: "time_end", label: "To", render: (d) => fmtDateTime(d.time_end) },
              { key: "actions", label: "", render: (d) => (
                <button className="btn small danger" onClick={(e) => { e.stopPropagation(); setToDelete(d); }}>Delete</button>
              ) },
            ]}
            rows={datasets}
            selectedKey={datasetId}
            onRowClick={(d) => selectDataset(d.id)}
            emptyMessage="No datasets yet. Generate or upload one above."
          />
        )}
      </div>

      <div className="mt">
        {dataset ? <DatasetDetails dataset={dataset} onChanged={refreshAll} /> : !initialising ? (
          <EmptyState title="No dataset selected" message="Create or select a dataset to see its details." />
        ) : null}
      </div>

      <ConfirmDialog
        open={Boolean(toDelete)}
        danger
        title="Delete dataset?"
        message={toDelete ? `“${toDelete.name}” and all of its analyses will be permanently deleted.` : ""}
        confirmLabel="Delete"
        onConfirm={confirmDelete}
        onCancel={() => setToDelete(null)}
      />
    </>
  );
}
