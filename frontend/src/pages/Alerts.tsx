import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Bell, ExternalLink } from "lucide-react";
import { remediationApi } from "../services/api";
import { Badge } from "../components/ui/Badge";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/Card";
import { Skeleton } from "../components/ui/Skeleton";
import { actionLabels, actionColors, formatDate, cn } from "../utils/risk";

export function Alerts() {
  // Pull remediation logs for all high-risk identities
  const { data: recent, isLoading } = useQuery({
    queryKey: ["recent-events"],
    queryFn: () => remediationApi.history(""),
    enabled: false,
  });

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-48" />
        {[...Array(5)].map((_, i) => <Skeleton key={i} className="h-16 rounded-xl" />)}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <Bell size={20} className="text-red-400" />
          Alerts
        </h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Real-time security alerts and enforcement actions
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Coming Soon</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-12">
            <Bell size={40} className="mx-auto text-slate-700 mb-3" />
            <p className="text-slate-500 text-sm">Alert feed with real-time WebSocket updates</p>
            <p className="text-slate-600 text-xs mt-1">
              Phase 2 feature — connecting Kafka alert topics to the UI
            </p>
            <div className="mt-4 flex items-center justify-center gap-2">
              <Link to="/" className="text-xs text-indigo-400 flex items-center gap-1 hover:underline">
                <ExternalLink size={11} />
                See recent actions on Dashboard
              </Link>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Quick reference for action types */}
      <Card>
        <CardHeader>
          <CardTitle>Action Reference</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {[
              { action: "alert" as const, desc: "Risk threshold crossed. Monitoring only, no change to identity." },
              { action: "reduce_permissions" as const, desc: "Stale, unused permissions automatically removed." },
              { action: "quarantine" as const, desc: "Read-only mode. Awaiting human approval before further action." },
              { action: "suspend" as const, desc: "Credentials suspended. Reversible via one-click rollback." },
            ].map(({ action, desc }) => (
              <div key={action} className="p-3 rounded-lg border border-white/[0.06] bg-white/[0.02]">
                <Badge className={cn("mb-2", actionColors[action])}>{actionLabels[action]}</Badge>
                <p className="text-xs text-slate-500">{desc}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
