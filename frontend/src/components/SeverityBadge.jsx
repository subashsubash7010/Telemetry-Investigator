import { SEVERITY_COLORS } from "../utils/format";

export default function SeverityBadge({ severity }) {
  const color = SEVERITY_COLORS[severity] || "#8ea4c2";
  return (
    <span className="badge" style={{ color, borderColor: color, background: `${color}1f` }}>
      {severity}
    </span>
  );
}
