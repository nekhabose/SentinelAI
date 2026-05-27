import { useQuery } from "@tanstack/react-query";
import { Users, ShieldAlert, Bot, Clock, AlertTriangle, TrendingUp } from "lucide-react";
import { KPICard } from "../components/dashboard/KPICard";
import { RiskDistributionChart, TypeDistributionChart } from "../components/dashboard/RiskChart";
import { AlertFeed } from "../components/dashboard/AlertFeed";
import { CriticalIdentities } from "../components/dashboard/CriticalIdentities";
import { Skeleton } from "../components/ui/Skeleton";
import { riskApi } from "../services/api";

function DashboardSkeleton() {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[...Array(4)].map((_, i) => (
          <Skeleton key={i} className="h-28 rounded-xl" />
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Skeleton className="h-52 rounded-xl" />
        <Skeleton className="h-52 rounded-xl" />
        <Skeleton className="h-52 rounded-xl" />
      </div>
    </div>
  );
}

export function Dashboard() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: riskApi.dashboard,
    refetchInterval: 30000,
  });

  if (isLoading || !stats) return <DashboardSkeleton />;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <div>
        <h1 className="text-xl font-bold text-white tracking-tight">Security Dashboard</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Real-time identity risk overview · {stats.total_identities} identities monitored
        </p>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          title="Total Identities"
          value={stats.total_identities}
          subtitle={`${stats.new_identities_24h} new in 24h`}
          icon={<Users size={18} />}
          color="indigo"
          delay={0}
        />
        <KPICard
          title="At Risk"
          value={stats.at_risk_count}
          subtitle={`${stats.critical_count} critical`}
          icon={<AlertTriangle size={18} />}
          color="red"
          trend={{ value: stats.critical_count, label: "critical" }}
          delay={0.08}
        />
        <KPICard
          title="AI Agents"
          value={stats.ai_agent_count}
          subtitle="Active agent identities"
          icon={<Bot size={18} />}
          color="cyan"
          delay={0.16}
        />
        <KPICard
          title="Pending Actions"
          value={stats.pending_actions + stats.suspended_count}
          subtitle={`${stats.stale_identities} stale identities`}
          icon={<Clock size={18} />}
          color="amber"
          delay={0.24}
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <RiskDistributionChart stats={stats} />
        <TypeDistributionChart stats={stats} />
      </div>

      {/* Bottom row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <CriticalIdentities stats={stats} />
        <AlertFeed stats={stats} />
      </div>

      {/* Insight banner */}
      {stats.stale_identities > 10 && (
        <div className="flex items-start gap-3 p-4 rounded-xl border border-amber-500/20 bg-amber-500/5">
          <TrendingUp size={16} className="text-amber-400 mt-0.5 flex-shrink-0" />
          <div>
            <p className="text-sm font-medium text-amber-300">
              {stats.stale_identities} stale identities detected
            </p>
            <p className="text-xs text-slate-500 mt-0.5">
              These identities haven't been active in 90+ days. Consider reviewing and removing unused permissions.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
