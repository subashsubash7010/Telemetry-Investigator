import { toInputValue } from "../utils/format";

export default function DateRangeFilter({ range, setRange, min, max }) {
  const invalid = range.start && range.end && range.start > range.end;
  return (
    <div className="row" aria-label="Date and time filter">
      <div className="field-inline">
        <span>From</span>
        <input
          type="datetime-local"
          aria-label="Filter start"
          className={invalid ? "invalid" : ""}
          min={toInputValue(min)}
          max={toInputValue(max)}
          value={range.start}
          onChange={(e) => setRange({ ...range, start: e.target.value })}
        />
      </div>
      <div className="field-inline">
        <span>To</span>
        <input
          type="datetime-local"
          aria-label="Filter end"
          className={invalid ? "invalid" : ""}
          min={toInputValue(min)}
          max={toInputValue(max)}
          value={range.end}
          onChange={(e) => setRange({ ...range, end: e.target.value })}
        />
      </div>
      <button className="btn small" onClick={() => setRange({ start: "", end: "" })} disabled={!range.start && !range.end}>
        Clear
      </button>
      {invalid ? <span className="notice error small">Start must be before end.</span> : null}
    </div>
  );
}
