export default function DataTable({ columns, rows, rowKey = "id", emptyMessage = "No records.", onRowClick, selectedKey }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key} className={c.align === "right" ? "num" : ""}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="muted" style={{ textAlign: "center", padding: 22 }}>
                {emptyMessage}
              </td>
            </tr>
          ) : (
            rows.map((r, i) => {
              const key = r[rowKey] ?? i;
              return (
                <tr
                  key={key}
                  className={`${onRowClick ? "clickable" : ""} ${selectedKey !== undefined && selectedKey === key ? "selected" : ""}`}
                  onClick={onRowClick ? () => onRowClick(r) : undefined}
                >
                  {columns.map((c) => (
                    <td key={c.key} className={c.align === "right" ? "num" : ""}>
                      {c.render ? c.render(r) : r[c.key] ?? "–"}
                    </td>
                  ))}
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </div>
  );
}
