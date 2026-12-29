import { useApp } from "../context/AppContext";
import { fmtDateTime } from "../utils/format";

export default function Topbar({ onMenu }) {
  const { datasets, datasetAnalyses, datasetId, analysisId, selectDataset, selectAnalysis, health, healthError } = useApp();
  return (
    <header className="topbar">
      <button className="btn menu-btn" onClick={onMenu} aria-label="Toggle navigation">
        ☰
      </button>
      <label className="field-inline">
        Dataset
        <select aria-label="Dataset selection" value={datasetId ?? ""} onChange={(e) => selectDataset(e.target.value)} disabled={!datasets.length}>
          {!datasets.length ? <option value="">No datasets</option> : null}
          {datasets.map((d) => (
            <option key={d.id} value={d.id}>
              #{d.id} · {d.name}
            </option>
          ))}
        </select>
      </label>
      <label className="field-inline">
        Analysis
        <select aria-label="Analysis selection" value={analysisId ?? ""} onChange={(e) => selectAnalysis(e.target.value)} disabled={!datasetAnalyses.length}>
          {!datasetAnalyses.length ? <option value="">No analyses</option> : null}
          {datasetAnalyses.map((a) => (
            <option key={a.id} value={a.id}>
              #{a.id} · {fmtDateTime(a.created_at)}
            </option>
          ))}
        </select>
      </label>
      <div className="spacer" />
      <span className="pill" title={healthError || "Backend API status"}>
        <span className={`dot ${health && health.status === "ok" ? "ok" : "bad"}`} />
        {health ? (health.status === "ok" ? "API online" : "API degraded") : "API offline"}
      </span>
    </header>
  );
}
