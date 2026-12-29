import { NavLink } from "react-router-dom";

export const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: "◈", end: true },
  { to: "/telemetry", label: "Telemetry Data", icon: "≋" },
  { to: "/detection", label: "Anomaly Detection", icon: "⚠" },
  { to: "/root-cause", label: "Root-Cause Investigation", icon: "⌖" },
  { to: "/analytics", label: "Analytics", icon: "▦" },
  { to: "/reports", label: "Reports", icon: "▤" },
  { to: "/settings", label: "Settings", icon: "⚙" },
];

export default function Sidebar({ open, onNavigate }) {
  return (
    <aside className={`sidebar ${open ? "open" : ""}`} aria-label="Primary navigation">
      <div className="brand">
        <div className="brand-logo">
          <svg width="22" height="22" viewBox="0 0 64 64" aria-hidden="true">
            <ellipse cx="32" cy="32" rx="26" ry="9" fill="none" stroke="#22d3ee" strokeWidth="4" transform="rotate(-25 32 32)" />
            <circle cx="32" cy="32" r="8" fill="#38bdf8" />
          </svg>
        </div>
        <div>
          <div className="brand-title">Telemetry Investigator</div>
          <div className="brand-sub">Team 289 · Mini Project</div>
        </div>
      </div>
      <nav className="nav">
        {NAV_ITEMS.map((item) => (
          <NavLink key={item.to} to={item.to} end={item.end} onClick={onNavigate} className={({ isActive }) => (isActive ? "active" : "")}>
            <span className="ico" aria-hidden="true">
              {item.icon}
            </span>
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-foot">
        Candidate rankings are statistical associations, not proven physical causes.
      </div>
    </aside>
  );
}
