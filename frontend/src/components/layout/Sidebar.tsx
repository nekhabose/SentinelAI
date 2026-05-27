import { NavLink, useLocation } from "react-router-dom";
import {
  LayoutDashboard,
  Users,
  Bot,
  ShieldAlert,
  Settings,
  Shield,
  Activity,
  Zap,
} from "lucide-react";
import { cn } from "../../utils/risk";

const nav = [
  { to: "/", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/identities", icon: Users, label: "Identities" },
  { to: "/ai-agents", icon: Bot, label: "AI Agents" },
  { to: "/alerts", icon: ShieldAlert, label: "Alerts" },
  { to: "/settings", icon: Settings, label: "Settings" },
];

export function Sidebar() {
  const location = useLocation();

  return (
    <aside className="fixed inset-y-0 left-0 w-[220px] z-40 flex flex-col border-r border-white/[0.06] bg-navy-900/80 backdrop-blur-xl">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 h-16 border-b border-white/[0.06]">
        <div className="relative flex items-center justify-center w-8 h-8 rounded-lg bg-indigo-600/20 border border-indigo-500/30">
          <Shield size={16} className="text-indigo-400" />
          <span className="absolute -top-0.5 -right-0.5 w-2 h-2 bg-indigo-500 rounded-full animate-pulse" />
        </div>
        <div>
          <p className="text-sm font-semibold text-white leading-none">IdentityGuard</p>
          <p className="text-[10px] text-slate-500 mt-0.5 uppercase tracking-widest">AI Risk Agent</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
        <p className="px-2 mb-2 text-[10px] font-semibold text-slate-600 uppercase tracking-widest">
          Navigation
        </p>
        {nav.map(({ to, icon: Icon, label }) => {
          const isActive =
            to === "/"
              ? location.pathname === "/"
              : location.pathname.startsWith(to);
          return (
            <NavLink
              key={to}
              to={to}
              className={cn(
                "flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-all duration-150 group",
                isActive
                  ? "bg-indigo-600/15 text-indigo-300 border border-indigo-500/20"
                  : "text-slate-500 hover:text-slate-300 hover:bg-white/[0.04] border border-transparent"
              )}
            >
              <Icon
                size={16}
                className={cn(
                  "transition-colors",
                  isActive ? "text-indigo-400" : "text-slate-600 group-hover:text-slate-400"
                )}
              />
              {label}
              {isActive && (
                <span className="ml-auto w-1.5 h-1.5 rounded-full bg-indigo-400" />
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Status footer */}
      <div className="px-4 py-4 border-t border-white/[0.06] space-y-2">
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <Activity size={12} className="text-green-400" />
          <span>System Operational</span>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <Zap size={12} className="text-indigo-400" />
          <span>Scoring active</span>
        </div>
        <div className="mt-2 h-1 rounded-full bg-white/[0.04] overflow-hidden">
          <div className="h-full w-3/4 rounded-full bg-gradient-to-r from-indigo-600 to-cyan-500" />
        </div>
        <p className="text-[10px] text-slate-600">v1.0.0 · MVP</p>
      </div>
    </aside>
  );
}
