import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { useAsync } from "../hooks/useAsync";
import Guard from "../components/Guards";
import PageHeader from "../components/PageHeader";
import CorrelationHeatmap from "../components/CorrelationHeatmap";
import DataTable from "../components/DataTable";
import ErrorBanner from "../components/ErrorBanner";
import Loading from "../components/Loading";
import Notice from "../components/Notice";
import { fmtNumber } from "../utils/format";

const tooltipStyle = { background: "#07142a", border: "1px solid #213a5e" };

function EvaluationCard({ evaluation }) {
  if (!evaluation) return null;
  if (!evaluation.available) {
    return (
      <div className="card">
        <h2>Evaluation against ground truth</h2>
        <p className="muted">{evaluation.message}</p>
      </div>
    );
  }
  const p = evaluation.detection.point_level;
  const e = evaluation.detection.event_level;
  const r = evaluation.ranking;
  return (
    <div className="card">
      <h2>Evaluation against ground truth (synthetic labels)</h2>
      <div className="card-sub">{evaluation.note}</div>
      <div className="grid cols-3">
        <div>
          <h4 className="muted small">Point level (held-out records: {fmtNumber(evaluation.detection.evaluated_records, 0)})</h4>
          <dl className="kv mt">
            <dt>Precision</dt><dd>{fmtNumber(p.precision, 3)}</dd>
            <dt>Recall</dt><dd>{fmtNumber(p.recall, 3)}</dd>
            <dt>F1-score</dt><dd>{fmtNumber(p.f1, 3)}</dd>
            <dt>False-positive rate</dt><dd>{fmtNumber(p.false_positive_rate, 3)}</dd>
            <dt>TP / FP / FN / TN</dt><dd>{p.tp} / {p.fp} / {p.fn} / {p.tn}</dd>
          </dl>
        </div>
        <div>
          <h4 className="muted small">Event level</h4>
          <dl className="kv mt">
            <dt>True events detected</dt><dd>{e.true_events_detected} of {e.true_events}</dd>
            <dt>Detected intervals matching truth</dt><dd>{e.detected_events_matching_truth} of {e.detected_events}</dd>
            <dt>Event recall</dt><dd>{fmtNumber(e.event_recall, 3)}</dd>
            <dt>Event precision</dt><dd>{fmtNumber(e.event_precision, 3)}</dd>
          </dl>
        </div>
        <div>
          <h4 className="muted small">Root-cause ranking vs injected fault channel</h4>
          <dl className="kv mt">
            <dt>Events evaluated</dt><dd>{r.events_evaluated}</dd>
            <dt>Top-1 hit rate</dt><dd>{r.top1_rate === null || r.top1_rate === undefined ? "–" : fmtNumber(r.top1_rate, 3)}</dd>
            <dt>Top-3 hit rate</dt><dd>{r.top3_rate === null || r.top3_rate === undefined ? "–" : fmtNumber(r.top3_rate, 3)}</dd>
          </dl>
          <p className="muted small">A hit means the injected primary fault channel was ranked first (or in the top three). It does not show physical causation.</p>
        </div>
      </div>
    </div>
  );
}

function AnalyticsContent() {
  const { analysis, analysisId } = useApp();
  const analytics = useAsync(() => api.getAnalytics(analysisId), [analysisId]);
  const evaluation = useAsync(() => api.getEvaluation(analysisId), [analysisId]);
  const a = analytics.data;

  const hist = a ? a.score_histogram.counts.map((count, i) => ({ score: (a.score_histogram.bin_edges[i] + a.score_histogram.bin_edges[i + 1]) / 2, count })) : [];
  const tops = a ? Object.entries(a.top_candidate_counts).map(([channel, count]) => ({ channel, count })) : [];

  return (
    <>
      <PageHeader title="Analytics" subtitle={`Multivariate analysis for analysis #${analysis.id}.`} />
      {analytics.loading && !a ? <Loading label="Computing analytics…" /> : null}
      {analytics.error ? <ErrorBanner error={analytics.error} onRetry={analytics.reload} /> : null}
      {a ? (
        <div className="stack">
          <Notice kind="info">{a.note}</Notice>
          <div className="grid cols-2">
            <div className="card"><h2>Correlation: all records</h2><div className="card-sub">{a.n_normal_records + a.n_anomalous_records} records (some in neither group)</div><CorrelationHeatmap data={a.correlation_all} label="All records" /></div>
            <div className="card"><h2>Correlation: normal intervals</h2><div className="card-sub">{a.n_normal_records} records away from anomalies</div><CorrelationHeatmap data={a.correlation_normal} label="Normal records" /></div>
            <div className="card"><h2>Correlation: anomalous intervals</h2><div className="card-sub">{a.n_anomalous_records} records inside anomaly intervals</div><CorrelationHeatmap data={a.correlation_anomalous} label="Anomalous records" /></div>
            <div className="card"><h2>Change in correlation</h2><div className="card-sub">anomalous minus normal</div><CorrelationHeatmap data={a.correlation_change} label="Correlation change" /></div>
          </div>

          <div className="grid cols-2">
            <div className="card">
              <h2>Normal vs anomalous intervals</h2>
              <div className="card-sub">Standardised difference = (anomalous mean − normal mean) / normal std</div>
              <DataTable
                rowKey="channel"
                columns={[
                  { key: "channel", label: "Channel" },
                  { key: "normal_mean", label: "Normal mean", align: "right", render: (r) => fmtNumber(r.normal_mean, 3) },
                  { key: "anomalous_mean", label: "Anomalous mean", align: "right", render: (r) => fmtNumber(r.anomalous_mean, 3) },
                  { key: "standardised_difference", label: "Std. difference", align: "right", render: (r) => fmtNumber(r.standardised_difference, 2) },
                ]}
                rows={a.channel_comparison}
              />
            </div>
            <div className="card">
              <h2>Largest changes in channel relationships</h2>
              <div className="card-sub">Pairs whose correlation differs most inside anomalies</div>
              <DataTable
                rowKey="pair"
                columns={[
                  { key: "pair", label: "Pair" },
                  { key: "normal_correlation", label: "Normal r", align: "right", render: (r) => fmtNumber(r.normal_correlation, 2) },
                  { key: "anomalous_correlation", label: "Anomalous r", align: "right", render: (r) => fmtNumber(r.anomalous_correlation, 2) },
                  { key: "change", label: "Change", align: "right", render: (r) => fmtNumber(r.change, 2) },
                ]}
                rows={a.pair_changes.slice(0, 8).map((p) => ({ ...p, pair: `${p.channel_a} / ${p.channel_b}` }))}
                emptyMessage="Not enough anomalous records to compare."
              />
            </div>
          </div>

          <div className="grid cols-2">
            <div className="card">
              <h2>Unusual parameter combinations</h2>
              <div className="card-sub">Mahalanobis distance of each interval’s mean vector from the normal distribution (larger = more unusual combination)</div>
              <DataTable
                rowKey="interval_index"
                columns={[
                  { key: "interval_index", label: "Interval #", render: (r) => r.interval_index + 1 },
                  { key: "range", label: "Record range", render: (r) => `${r.start_index} – ${r.end_index}` },
                  { key: "mahalanobis_distance", label: "Distance", align: "right", render: (r) => fmtNumber(r.mahalanobis_distance, 2) },
                ]}
                rows={a.unusual_combinations}
                emptyMessage="No anomaly intervals."
              />
            </div>
            <div className="card">
              <h2>Top-ranked candidate per anomaly</h2>
              <div className="card-sub">How often each channel was ranked first</div>
              <ResponsiveContainer width="100%" height={230}>
                <BarChart data={tops}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="channel" /><YAxis allowDecimals={false} width={32} /><Tooltip contentStyle={tooltipStyle} /><Bar dataKey="count" fill="#22d3ee" isAnimationActive={false} /></BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card">
            <h2>Anomaly score distribution</h2>
            <div className="card-sub">Histogram of per-record scores; the dashed line is the detection threshold</div>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={hist}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="score" type="number" domain={["dataMin", "dataMax"]} tickFormatter={(v) => fmtNumber(v, 2)} />
                <YAxis width={40} />
                <Tooltip labelFormatter={(v) => `score ≈ ${fmtNumber(v, 3)}`} contentStyle={tooltipStyle} />
                <ReferenceLine x={a.score_histogram.threshold} stroke="#facc15" strokeDasharray="6 4" />
                <Bar dataKey="count" fill="#38bdf8" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      ) : null}
      <div className="mt">
        {evaluation.loading && !evaluation.data ? <Loading /> : null}
        {evaluation.error ? <ErrorBanner error={evaluation.error} onRetry={evaluation.reload} /> : null}
        <EvaluationCard evaluation={evaluation.data} />
      </div>
    </>
  );
}

export default function Analytics() {
  return (
    <Guard need="analysis">
      <AnalyticsContent />
    </Guard>
  );
}
