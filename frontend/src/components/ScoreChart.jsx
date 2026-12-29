import { useMemo } from "react";
import { CartesianGrid, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { SEVERITY_COLORS, fmtNumber } from "../utils/format";
import { makeTimeLookup, shortTime, visibleBands } from "../utils/chartData";

export default function ScoreChart({ series, anomalies = [], height = 260 }) {
  const { data, lookup } = useMemo(() => {
    if (!series) return { data: [], lookup: () => "" };
    return {
      data: series.indices.map((idx, i) => ({ idx, score: series.scores[i], flagged: series.is_anomaly[i] ? series.scores[i] : null })),
      lookup: makeTimeLookup(series.indices, series.timestamps),
    };
  }, [series]);
  const bands = useMemo(() => visibleBands(anomalies, data.map((d) => d.idx)), [anomalies, data]);

  return (
    <div className="card" data-testid="score-chart">
      <div className="chart-title">
        <h2>Anomaly score</h2>
        <span className="unit">higher = more unusual</span>
      </div>
      {data.length === 0 ? (
        <div className="muted small" style={{ padding: 30, textAlign: "center" }}>
          No data in the selected range.
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={height}>
          <LineChart data={data} margin={{ top: 6, right: 12, bottom: 0, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="idx" type="number" domain={["dataMin", "dataMax"]} tickFormatter={(v) => shortTime(lookup(v))} minTickGap={50} />
            <YAxis domain={["auto", "auto"]} width={52} tickFormatter={(v) => fmtNumber(v, 2)} />
            <Tooltip
              content={({ active, payload, label }) =>
                active && payload && payload.length ? (
                  <div className="chart-tooltip">
                    <div>{shortTime(lookup(label))}</div>
                    <div>Score: {fmtNumber(payload[0].payload.score, 4)}</div>
                  </div>
                ) : null
              }
            />
            {bands.map((b) => (
              <ReferenceArea key={b.id} x1={b.x1} x2={b.x2} fill={SEVERITY_COLORS[b.severity] || "#f43f5e"} fillOpacity={0.18} strokeOpacity={0} />
            ))}
            <ReferenceLine y={series.threshold} stroke="#facc15" strokeDasharray="6 4" label={{ value: "threshold", fill: "#facc15", fontSize: 11, position: "insideTopRight" }} />
            <Line type="monotone" dataKey="score" stroke="#38bdf8" dot={false} strokeWidth={1.4} isAnimationActive={false} />
            <Line type="monotone" dataKey="flagged" stroke="none" dot={{ r: 2.5, fill: "#f43f5e", stroke: "none" }} activeDot={false} isAnimationActive={false} connectNulls={false} />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
