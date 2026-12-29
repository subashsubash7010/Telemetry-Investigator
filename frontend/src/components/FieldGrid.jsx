// Renders a validated numeric form from a field definition list.
export default function FieldGrid({ fields, values, errors = {}, onChange, idPrefix = "f" }) {
  return (
    <div className="form-grid">
      {fields.map((f) => (
        <div className="form-field" key={f.key}>
          <label htmlFor={`${idPrefix}-${f.key}`}>{f.label}</label>
          <input
            id={`${idPrefix}-${f.key}`}
            type="number"
            step={f.step}
            min={f.min}
            max={f.max}
            value={values[f.key]}
            className={errors[f.key] ? "invalid" : ""}
            aria-invalid={Boolean(errors[f.key])}
            onChange={(e) => onChange(f.key, e.target.value)}
          />
          {errors[f.key] ? <div className="err">{errors[f.key]}</div> : <div className="help">{f.help}</div>}
        </div>
      ))}
    </div>
  );
}
