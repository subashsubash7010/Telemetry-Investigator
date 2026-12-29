import { useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import Topbar from "../components/Topbar";
import Notice from "../components/Notice";
import { useApp } from "../context/AppContext";

export default function AppLayout() {
  const [open, setOpen] = useState(false);
  const { healthError, loadError } = useApp();
  return (
    <div className="app">
      <Sidebar open={open} onNavigate={() => setOpen(false)} />
      <div className="main">
        <Topbar onMenu={() => setOpen((o) => !o)} />
        <main className="content">
          {healthError || loadError ? (
            <div style={{ marginBottom: 16 }}>
              <Notice kind="error">{loadError || healthError}</Notice>
            </div>
          ) : null}
          <Outlet />
        </main>
      </div>
    </div>
  );
}
