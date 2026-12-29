import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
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
import EmptyState from "../components/EmptyState";
import { channelMeta, fmtDateTime, fmtNumber } from "../utils/format";
import { makeTimeLookup, shortTime } from "../utils/chartData";

const sigma = (value, c) => (value === null || value === undefined ? null : (value - c.baseline_median) / c.baseline_spread);

function ContextChart({ series, inv }) {
  const lookup = useMemo(() => (series ? makeTimeLookup(series.indices, series.timestamps) : () => ""), [series]);
  const data = useMemo(() => {
    if (!series) return [];
    const pad = Math.max(15, (inv.end_index - inv.start_index + 1) * 2);
    const lo = inv.start_index - pad;
    const hi = inv.end_index + pad;
    const rows = [];
    series.indices.forEach((idx, i) => {
      if (idx < lo || idx > hi) return;
      const row = { idx };
      inv.candidates.forEach((c) => {
        const v = series.channels[c.channel]?.[i];
        row[c.channel] = v === undefined ? null : (v - c.baseline_median) / c.baseline_spread;
      });
      rows.push(row);
    });
    return rows;
  }, [series, inv]);

  if (!data.length) return <div className="muted small">No context data available.</div>;
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data} margin={{ top: 6, right: 12, bottom: 0, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="idx" type="number" domain={["dataMin", "dataMax"]} tickFormatter={(v) => shortTime(lookup(v))} minTickGap={50} />
        <YAxis width={44} tickFormatter={(v) => fmtNumber(v, 0)} label={{ value: "σ from baseline", angle: -90, position: "insideLeft", fill: "#8ea4c2", fontSize: 11 }} />
        <Tooltip formatter={(v) => `${fmtNumber(v, 2)} σ`} labelFormatter={(v) => shortTime(lookup(v))} contentStyle={{ background: "#07142a", border: "1px solid #213a5e" }} />
        <Legend />
        <ReferenceArea x1={inv.start_index} x2={inv.end_index} fill="#f43f5e" fillOpacity={0.15} strokeOpacity={0} />
        {inv.candidates.map((c) => (
          <Line key={c.channel} type="monotone" dataKey={c.channel} name={channelMeta(c.channel).label} stroke={channelMeta(c.channel).color} dot={false} strokeWidth={1.6} isAnimationActive={false} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

function RootCauseContent() {
  const { analysis, analysisId } = useApp();
  const [params, setParams] = useSearchParams();
  const anomalies = useAsync(() => api.getAnomalies(analysisId, { limit: 1000 }), [analysisId]);
  const list = anomalies.data || [];
  const requested = Number(params.get("anomaly")) || null;
  const [selected, setSelected] = useState(requested);

  useEffect(() => {
    if (!list.length) return;
    if (!list.some((a) => a.id === selected)) {
      const fallback = list.some((a) => a.id === requested) ? requested : [...list].sort((a, b) => b.severity_index - a.severity_index)[0].id;
      setSelected(fallback);
    }
  }, [list, selected, requested]);

  const choose = (id) => {
    setSelected(id);
    setParams({ anomaly: String(id) }, { replace: true });
  };

  const investigation = useAsync(() => api.getInvestigation(analysisId, { anomaly_id: selected }), [analysisId, selected], Boolean(selected));
  const series = useAsync(() => api.getSeries(analysisId, { max_points: 5000 }), [analysisId]);
  const inv = investigation.data?.investigations?.[0];
  const [open, setOpen] = useState(null);
  useEffect(() => setOpen(null), [selected]);

  const comparison = useMemo(
    () => (inv ? inv.candidates.map((c) => ({ channel: channelMeta(c.channel).label, Before: sigma(c.mean_before, c), During: sigma(c.mean_during, c), After: sigma(c.mean_after, c) })) : []),
    [inv]
  );

  return (
    <>
      <PageHeader title="Root-Cause Investigation" subtitle={`Candidate contributing channels for analysis #${analysis.id}.`} />
      <Notice kind="warn">
        <strong>Candidates, not causes.</strong> The ranking shows which channels are statistically associated with each anomaly. Correlation, temporal precedence and model scores
        can suggest contributing factors but do not prove the physical cause of a fault.
      </Notice>
      {anomalies.loading && !anomalies.data ? <Loading /> : null}
      {anomalies.error ? <div className="mt"><ErrorBanner error={anomalies.error} onRetry={anomalies.reload} /></div> : null}
      {anomalies.data && list.length === 0 ? (
        <div className="mt"><EmptyState title="No anomaly intervals" message="This analysis did not detect any anomaly intervals. Try a higher contamination value on the Anomaly Detection page." /></div>
      ) : null}

      {list.length ? (
        <div className="grid mt" style={{ gridTemplateColumns: "300px minmax(0, 1fr)" }}>
          <div className="card">
            <h2>Anomalies</h2>
            <div className="card-sub">{list.length} interval(s)</div>
            <div className="anom-list">
              {list.map((a) => (
                <button key={a.id} className={`anom-item ${a.id === selected ? "selected" : ""}`} onClick={() => choose(a.id)} aria-pressed={a.id === selected}>
                  <div className="row" style={{ justifyContent: "space-between" }}>
                    <strong>#{a.id}</strong>
                    <SeverityBadge severity={a.severity} />
                  </div>
                  <div className="muted small">{fmtDateTime(a.start_time)}</div>
                  <div className="small">Top: {a.top_candidate?.channel ?? "–"}</div>
                </button>
              ))}
            </div>
          </div>

          <div className="stack">
            {investigation.loading && !inv ? <Loading label="Loading investigation…" /> : null}
            {investigation.error ? <ErrorBanner error={investigation.error} onRetry={investigation.reload} /> : null}
            {inv ? (
              <>
                <div className="card">
                  <div className="row" style={{ justifyContent: "space-between" }}>
                    <div>
                      <h2>Anomaly #{inv.anomaly_id}</h2>
                      <div className="card-sub">{fmtDateTime(inv.start_time)} → {fmtDateTime(inv.end_time)} · peak score {fmtNumber(inv.peak_score, 3)}</div>
                    </div>
                    <SeverityBadge severity={inv.severity} />
                  </div>
                  <DataTable
                    rowKey="channel"
                    selectedKey={open}
                    onRowClick={(c) => setOpen(open === c.channel ? null : c.channel)}
                    columns={[
                      { key: "rank", label: "Rank" },
                      { key: "channel", label: "Channel" },
                      { key: "evidence_score", label: "Evidence index", render: (c) => (
                        <div className="row" style={{ gap: 8 }}>
                          <div className="bar" style={{ width: 100 }}><span style={{ width: `${c.evidence_score * 100}%` }} /></div>
                          {fmtNumber(c.evidence_score, 2)}
                        </div>
                      ) },
                      { key: "deviation_sigma", label: "Deviation (σ)", align: "right", render: (c) => `${c.deviation_sigma >= 0 ? "+" : ""}${fmtNumber(c.deviation_sigma, 1)}` },
                      { key: "score_drop_fraction", label: "Score explained", align: "right", render: (c) => `${fmtNumber(c.score_drop_fraction * 100, 0)}%` },
                      { key: "onset_lead_samples", label: "Lead (samples)", align: "right", render: (c) => (c.onset_lead_samples === null ? "–" : c.onset_lead_samples) },
                      { key: "recovered_after", label: "Recovered", render: (c) => (c.recovered_after === null ? "–" : c.recovered_after ? "yes" : "no") },
                    ]}
                    rows={inv.candidates}
                  />
                  <p className="muted small">
                    Evidence index = 0.5 × normalised |deviation| + 0.5 × normalised score contribution, relative within this anomaly. It is <strong>not</strong> a probability or a confidence of causation.
                    Click a row for the explanation.
                  </p>
                  {open ? (
                    <div className="candidate mt">
                      {(() => {
                        const c = inv.candidates.find((x) => x.channel === open);
                        return c ? (
                          <>
                            <div className="head"><div><span className="rank">{c.rank}</span><strong>{channelMeta(c.channel).label}</strong></div><span className="muted small">{c.direction}</span></div>
                            <p>{c.explanation}</p>
                          </>
                        ) : null;
                      })()}
                    </div>
                  ) : null}
                </div>

                <div className="grid cols-2">
                  <div className="card">
                    <h2>Before, during and after</h2>
                    <div className="card-sub">Mean value in baseline standard deviations (0 = normal level)</div>
                    <ResponsiveContainer width="100%" height={280}>
                      <BarChart data={comparison} margin={{ top: 6, right: 12, bottom: 0, left: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="channel" />
                        <YAxis width={44} tickFormatter={(v) => fmtNumber(v, 0)} />
                        <Tooltip formatter={(v) => `${fmtNumber(v, 2)} σ`} contentStyle={{ background: "#07142a", border: "1px solid #213a5e" }} />
                        <Legend />
                        <Bar dataKey="Before" fill="#64748b" isAnimationActive={false} />
                        <Bar dataKey="During" fill="#f43f5e" isAnimationActive={false} />
                        <Bar dataKey="After" fill="#38bdf8" isAnimationActive={false} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="card">
                    <h2>Channels around the anomaly</h2>
                    <div className="card-sub">Standardised against the baseline; shaded area = flagged interval</div>
                    {series.loading && !series.data ? <Loading /> : <ContextChart series={series.data} inv={inv} />}
                  </div>
                </div>

                <div className="card">
                  <h2>How the ranking is computed</h2>
                  <ul className="small muted" style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                    <li><strong>Baseline:</strong> {inv.method.baseline}.</li>
                    <li><strong>Deviation:</strong> mean value during the interval compared with the baseline, in baseline standard deviations.</li>
                    <li><strong>Score explained:</strong> share of the interval’s excess anomaly score that disappears when the channel is replaced by its normal value (values are not additive).</li>
                    <li><strong>Lead:</strong> {inv.method.onset_rule}.</li>
                    <li>{inv.method.caveat}</li>
                  </ul>
                </div>
              </>
            ) : null}
          </div>
        </div>
      ) : null}
    </>
  );
}

export default function RootCause() {
  return (
    <Guard need="analysis">
      <RootCauseContent />
    </Guard>
  );
}
