import React from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  ListChecks,
  LineChart,
  TrendingUp,
  AlertTriangle,
  Activity,
  Wand2,
  MessagesSquare,
  FileText,
  Settings,
  Wallet,
  Moon,
  Sun,
  LogOut,
  Sparkles,
} from "lucide-react";
import { useAuth } from "../services/auth";
import { cn } from "../utils/format";
import { useTheme } from "../hooks/useTheme";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/transactions", label: "Transactions", icon: ListChecks },
  { to: "/analytics", label: "Analytics", icon: LineChart },
  { to: "/forecast", label: "Forecast", icon: TrendingUp },
  { to: "/anomalies", label: "Anomalies", icon: AlertTriangle },
  { to: "/risk", label: "Health & Risk", icon: Activity },
  { to: "/simulator", label: "What-If", icon: Wand2 },
  { to: "/assistant", label: "Assistant", icon: MessagesSquare },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/settings", label: "Settings", icon: Settings },
];

function Brand() {
  return (
    <Link to="/dashboard" className="flex items-center gap-2 px-3 py-3">
      <div className="w-9 h-9 rounded-lg bg-brand-600 text-white grid place-items-center font-semibold">
        AF
      </div>
      <div className="leading-tight">
        <div className="text-sm font-semibold">AI Finance</div>
        <div className="text-[10px] text-ink-500 uppercase tracking-wide">Intelligence</div>
      </div>
    </Link>
  );
}

export default function Layout() {
  const { user, logout } = useAuth();
  const { theme, toggle } = useTheme();
  const navigate = useNavigate();
  const [openMobile, setOpenMobile] = React.useState(false);

  return (
    <div className="min-h-screen flex bg-ink-50 dark:bg-ink-950 text-ink-900 dark:text-ink-100">
      <aside
        className={cn(
          "fixed lg:static z-20 top-0 left-0 h-full w-64 lg:w-60 border-r border-ink-100 dark:border-ink-800 bg-white dark:bg-ink-900 flex flex-col transition-transform",
          openMobile ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <Brand />
        <nav className="flex-1 px-2 py-2 space-y-0.5 overflow-y-auto scroll-fade">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setOpenMobile(false)}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition",
                  isActive
                    ? "bg-brand-50 text-brand-700 dark:bg-brand-900/30 dark:text-brand-200"
                    : "text-ink-600 hover:bg-ink-100 dark:text-ink-300 dark:hover:bg-ink-800"
                )
              }
            >
              <item.icon size={18} /> {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-ink-100 dark:border-ink-800 px-3 py-3 text-xs space-y-1">
          <div className="flex items-center gap-2 text-ink-600 dark:text-ink-300">
            <Wallet size={14} /> v0.1.0
          </div>
          <div className="text-ink-400 truncate" title={user?.email ?? ""}>{user?.email}</div>
        </div>
      </aside>

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="bg-white dark:bg-ink-900 border-b border-ink-100 dark:border-ink-800 px-4 lg:px-6 py-3 flex items-center justify-between">
          <button
            className="lg:hidden btn-secondary !p-2"
            onClick={() => setOpenMobile((v) => !v)}
            aria-label="Toggle menu"
          >
            ☰
          </button>
          <div className="flex items-center gap-2 lg:hidden">
            <Sparkles size={16} className="text-brand-600" /> AI Finance
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => navigate("/assistant")}
              className="btn-secondary"
              title="Open AI assistant"
            >
              <MessagesSquare size={14} /> Ask AI
            </button>
            <button onClick={toggle} className="btn-secondary !p-2" title="Toggle theme">
              {theme === "dark" ? <Sun size={14} /> : <Moon size={14} />}
            </button>
            <button
              onClick={() => {
                logout();
                navigate("/login");
              }}
              className="btn-secondary"
              title="Sign out"
            >
              <LogOut size={14} /> Sign out
            </button>
          </div>
        </header>
        <main className="flex-1 px-4 lg:px-8 py-6 overflow-x-hidden">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
