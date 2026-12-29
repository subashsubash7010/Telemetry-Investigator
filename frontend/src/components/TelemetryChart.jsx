import { useMemo } from "react";
import { CartesianGrid, Line, LineChart, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { SEVERITY_COLORS, channelMeta, fmtNumber } from "../utils/format";
import { makeTimeLookup, shortTime, visibleBands } from "../utils/chartData";

export default function TelemetryChart({ channel, series, anomalies = [], height = 230 }) {
  const meta = channelMeta(channel);
  const { data, lookup } = useMemo(() => {
    if (!series || !series.channels || !series.channels[channel]) return { data: [], lookup: () => "" };
    const values = series.channels[channel];
    return {
      data: series.indices.map((idx, i) => ({
        idx,
        value: values[i],
        flagged: series.is_anomaly[i] ? values[i] : null,
      })),
      lookup: makeTimeLookup(series.indices, series.timestamps),
    };
  }, [series, channel]);
  const bands = useMemo(() => visibleBands(anomalies, data.map((d) => d.idx)), [anomalies, data]);

  return (
    <div className="card" data-testid={`chart-${channel}`}>
      <div className="chart-title">
        <h2>{meta.label}</h2>
        <span className="unit">{meta.unit}</span>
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
            <YAxis domain={["auto", "auto"]} width={52} tickFormatter={(v) => fmtNumber(v, 1)} />
            <Tooltip
              content={({ active, payload, label }) =>
                active && payload && payload.length ? (
                  <div className="chart-tooltip">
                    <div>{shortTime(lookup(label))}</div>
                    <div style={{ color: meta.color }}>
                      {meta.label}: {fmtNumber(payload[0].payload.value, 3)} {meta.unit}
                    </div>
                    {payload[0].payload.flagged !== null ? <div style={{ color: SEVERITY_COLORS.Critical }}>flagged as anomalous</div> : null}
                  </div>
                ) : null
              }
            />
            {bands.map((b) => (
              <ReferenceArea key={b.id} x1={b.x1} x2={b.x2} fill={SEVERITY_COLORS[b.severity] || "#f43f5e"} fillOpacity={0.18} strokeOpacity={0} />
            ))}
            <Line type="monotone" dataKey="value" stroke={meta.color} dot={false} strokeWidth={1.6} isAnimationActive={false} />
            <Line type="monotone" dataKey="flagged" stroke="none" dot={{ r: 2.5, fill: "#f43f5e", stroke: "none" }} activeDot={false} isAnimationActive={false} connectNulls={false} />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
