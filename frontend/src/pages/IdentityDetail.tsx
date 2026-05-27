import { useState } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, Shield, Key, Activity, History,
  AlertTriangle, CheckCircle2, RotateCcw, Zap, Clock
} from "lucide-react";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer,
  AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid,
} from "recharts";
import { identitiesApi, remediationApi, eventsApi } from "../services/api";
import { RiskRing } from "../components/identities/RiskRing";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/Card";
import { Skeleton } from "../components/ui/Skeleton";
import {
  riskBgClasses, identityTypeIcons, identityTypeBgClasses,
  sourceBgClasses, sourceLabels, statusBgClasses, actionLabels,
  actionColors, formatDate, cn,
} from "../utils/risk";
import type { ActionType } from "../types";

const TABS = [
  { id: "overview", label: "Overview", icon: Shield },
  { id: "permissions", label: "Permissions", icon: Key },
  { id: "behavior", label: "Behavior", icon: Activity },
  { id: "remediation", label: "Remediation", icon: History },
] as const;

type TabId = typeof TABS[number]["id"];

export function IdentityDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<TabId>("overview");

  const { data: identity, isLoading } = useQuery({
    queryKey: ["identity", id],
    queryFn: () => identitiesApi.get(id!),
    enabled: !!id,
  });

  const { data: events } = useQuery({
    queryKey: ["events", id],
    queryFn: () => eventsApi.forIdentity(id!),
    enabled: !!id && activeTab === "behavior",
  });

  const { data: remediations, refetch: refetchRemediations } = useQuery({
    queryKey: ["remediations", id],
    queryFn: () => remediationApi.history(id!),
    enabled: !!id,
  });

  const applyAction = useMutation({
    mutationFn: ({ action, notes }: { action: ActionType; notes?: string }) =>
      remediationApi.apply(id!, action, notes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["identity", id] });
      queryClient.invalidateQueries({ queryKey: ["identities"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      refetchRemediations();
    },
  });

  const rollback = useMutation({
    mutationFn: (logId: string) => remediationApi.rollback(logId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["identity", id] });
      refetchRemediations();
    },
  });

  if (isLoading || !identity) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-48 rounded-xl" />
        <Skeleton className="h-64 rounded-xl" />
      </div>
    );
  }

  const radarData = [
    { subject: "Permission", A: identity.permission_score },
    { subject: "Behavioral", A: identity.behavioral_score },
    { subject: "Staleness", A: identity.staleness_score },
    { subject: "Association", A: identity.association_score },
    { subject: "AI Risk", A: identity.ai_specific_score },
  ];

  const eventChartData = events?.items
    .slice(0, 30)
    .reverse()
    .map((e, i) => ({
      time: i,
      anomaly: Math.round((e.anomaly_score ?? 0) * 100),
      failed: e.is_failed ? 1 : 0,
    })) ?? [];

  const canAct = identity.status === "active" || identity.status === "pending_review";

  return (
    <div className="space-y-5 animate-fade-in">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm">
        <button onClick={() => navigate(-1)} className="flex items-center gap-1.5 text-slate-500 hover:text-slate-300 transition-colors">
          <ArrowLeft size={14} />
          Back
        </button>
        <span className="text-slate-700">/</span>
        <Link to="/identities" className="text-slate-500 hover:text-slate-300">Identities</Link>
        <span className="text-slate-700">/</span>
        <span className="text-slate-300 truncate max-w-[200px]">{identity.display_name}</span>
      </div>

      {/* Hero section */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-6"
      >
        <div className="flex flex-col sm:flex-row items-start sm:items-center gap-5">
          {/* Risk ring */}
          <RiskRing score={identity.risk_score} level={identity.risk_level} size={96} strokeWidth={7} />

          {/* Identity info */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap mb-1">
              <span className="text-xl">{identityTypeIcons[identity.type]}</span>
              <h1 className="text-xl font-bold text-white truncate">{identity.display_name}</h1>
              <Badge className={riskBgClasses[identity.risk_level]}>
                {identity.risk_level}
              </Badge>
              <Badge className={statusBgClasses[identity.status]}>
                {identity.status.replace("_", " ")}
              </Badge>
            </div>

            <p className="text-sm font-mono text-slate-500 mb-3 truncate">{identity.name}</p>

            <div className="flex items-center gap-3 flex-wrap">
              <Badge className={identityTypeBgClasses[identity.type]}>
                {identity.type.replace("_", " ")}
              </Badge>
              <Badge className={cn("text-[10px]", sourceBgClasses[identity.source])}>
                {sourceLabels[identity.source]}
              </Badge>
              {identity.tags.map((tag) => (
                <Badge key={tag} className="bg-slate-700/50 text-slate-400 border-slate-600/30 text-[10px]">
                  #{tag}
                </Badge>
              ))}
            </div>

            {identity.risk_explanation && (
              <p className="mt-3 text-xs text-slate-400 bg-white/[0.03] rounded-lg px-3 py-2 border border-white/[0.06] max-w-2xl">
                <AlertTriangle size={10} className="inline mr-1.5 text-amber-400" />
                {identity.risk_explanation}
              </p>
            )}
          </div>

          {/* Action buttons */}
          <div className="flex flex-col gap-2 flex-shrink-0">
            <div className="grid grid-cols-2 gap-2">
              <Button
                size="sm"
                variant="warning"
                disabled={!canAct || applyAction.isPending}
                loading={applyAction.isPending && applyAction.variables?.action === "suspend"}
                onClick={() => applyAction.mutate({ action: "suspend" })}
              >
                <Zap size={12} />
                Suspend
              </Button>
              <Button
                size="sm"
                variant="secondary"
                loading={applyAction.isPending && applyAction.variables?.action === "reduce_permissions"}
                onClick={() => applyAction.mutate({ action: "reduce_permissions" })}
              >
                <Shield size={12} />
                Reduce Perms
              </Button>
            </div>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => identitiesApi.refreshScore(id!).then(() => queryClient.invalidateQueries({ queryKey: ["identity", id] }))}
            >
              <RotateCcw size={12} />
              Refresh Score
            </Button>
          </div>
        </div>

        {/* Quick stats */}
        <div className="grid grid-cols-3 sm:grid-cols-6 gap-3 mt-5 pt-5 border-t border-white/[0.06]">
          {[
            { label: "Permissions", value: identity.permission_count, icon: Key },
            { label: "Stale Perms", value: identity.stale_permission_count, icon: Clock },
            { label: "Wildcards", value: identity.wildcard_permission_count, icon: AlertTriangle },
            { label: "Events (30d)", value: identity.recent_event_count, icon: Activity },
            { label: "Failures (24h)", value: identity.failed_event_count_24h, icon: AlertTriangle },
            { label: "Blast Radius", value: `${Math.round(identity.blast_radius_score)}`, icon: Zap },
          ].map(({ label, value, icon: Icon }) => (
            <div key={label} className="text-center">
              <p className="text-lg font-bold text-white">{value}</p>
              <p className="text-[10px] text-slate-500 mt-0.5">{label}</p>
            </div>
          ))}
        </div>
      </motion.div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-white/[0.06] pb-0">
        {TABS.map(({ id: tabId, label, icon: Icon }) => (
          <button
            key={tabId}
            onClick={() => setActiveTab(tabId)}
            className={cn(
              "flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium border-b-2 transition-all",
              activeTab === tabId
                ? "text-indigo-400 border-indigo-500"
                : "text-slate-500 border-transparent hover:text-slate-300"
            )}
          >
            <Icon size={13} />
            {label}
          </button>
        ))}
      </div>

      <AnimatePresence mode="wait">
        {activeTab === "overview" && (
          <motion.div
            key="overview"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="grid grid-cols-1 md:grid-cols-2 gap-4"
          >
            {/* Score breakdown radar */}
            <Card>
              <CardHeader>
                <CardTitle>Score Breakdown</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={220}>
                  <RadarChart data={radarData}>
                    <PolarGrid stroke="rgba(255,255,255,0.06)" />
                    <PolarAngleAxis dataKey="subject" tick={{ fill: "#64748b", fontSize: 11 }} />
                    <Radar
                      name="Score"
                      dataKey="A"
                      stroke="#6366f1"
                      fill="#6366f1"
                      fillOpacity={0.15}
                      strokeWidth={2}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "rgba(9,20,38,0.95)",
                        border: "1px solid rgba(255,255,255,0.08)",
                        borderRadius: "8px",
                        fontSize: "12px",
                      }}
                    />
                  </RadarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            {/* Identity details */}
            <Card>
              <CardHeader>
                <CardTitle>Identity Details</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2.5">
                  {[
                    { label: "External ID", value: identity.external_id ?? "—", mono: true },
                    { label: "Created", value: formatDate(identity.created_at), mono: false },
                    { label: "Last Active", value: formatDate(identity.last_active_at), mono: false },
                    { label: "Score Updated", value: formatDate(identity.score_updated_at), mono: false },
                    ...(identity.type === "ai_agent"
                      ? [
                          { label: "AI Framework", value: identity.ai_framework ?? "Unknown", mono: false },
                          { label: "Prompt Hash", value: identity.ai_prompt_hash ? `${identity.ai_prompt_hash.slice(0, 12)}…` : "⚠️ Not set", mono: true },
                          { label: "Allowed Tools", value: identity.ai_allowed_tools?.join(", ") ?? "⚠️ No allowlist", mono: false },
                        ]
                      : []),
                  ].map(({ label, value, mono }) => (
                    <div key={label} className="flex items-center justify-between gap-4">
                      <span className="text-xs text-slate-500">{label}</span>
                      <span className={cn("text-xs text-slate-300 truncate max-w-[200px]", mono && "font-mono")}>
                        {value}
                      </span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}

        {activeTab === "permissions" && (
          <motion.div key="permissions" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <Card>
              <CardHeader>
                <CardTitle>Permissions ({identity.permission_count})</CardTitle>
                <span className="text-xs text-slate-500">
                  {identity.stale_permission_count} stale · {identity.wildcard_permission_count} wildcard
                </span>
              </CardHeader>
              <CardContent className="pt-0">
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-white/[0.06] text-[10px] text-slate-500 uppercase tracking-widest">
                        <th className="pb-2 text-left pr-4">Resource</th>
                        <th className="pb-2 text-left pr-4">Action</th>
                        <th className="pb-2 text-left pr-4">Sensitivity</th>
                        <th className="pb-2 text-left pr-4">Last Used</th>
                        <th className="pb-2 text-center">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {identity.permissions.map((perm) => (
                        <tr
                          key={perm.id}
                          className={cn(
                            "border-b border-white/[0.03] py-1",
                            perm.is_stale && "opacity-60"
                          )}
                        >
                          <td className="py-2 pr-4 font-mono text-slate-400 truncate max-w-[200px]">
                            {perm.resource.split(":").slice(-1)[0] || perm.resource.slice(0, 40)}
                          </td>
                          <td className="py-2 pr-4 font-mono text-slate-300">
                            {perm.action}
                            {perm.is_wildcard && <span className="ml-1 text-amber-400">⚡</span>}
                          </td>
                          <td className="py-2 pr-4">
                            <Badge
                              className={cn(
                                perm.sensitivity === "critical" && "bg-red-500/10 text-red-400 border-red-500/20",
                                perm.sensitivity === "high" && "bg-orange-500/10 text-orange-400 border-orange-500/20",
                                perm.sensitivity === "medium" && "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
                                perm.sensitivity === "low" && "bg-slate-500/10 text-slate-400 border-slate-500/20"
                              )}
                            >
                              {perm.sensitivity}
                            </Badge>
                          </td>
                          <td className="py-2 pr-4 text-slate-500 font-mono">
                            {formatDate(perm.last_used_at)}
                          </td>
                          <td className="py-2 text-center">
                            {perm.is_stale ? (
                              <Badge className="bg-red-500/10 text-red-400 border-red-500/20 text-[9px]">stale</Badge>
                            ) : (
                              <CheckCircle2 size={12} className="text-green-400 mx-auto" />
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}

        {activeTab === "behavior" && (
          <motion.div key="behavior" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Anomaly Score Over Time</CardTitle>
                <span className="text-xs text-slate-500">Last 30 events</span>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={180}>
                  <AreaChart data={eventChartData}>
                    <defs>
                      <linearGradient id="anomalyGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false} />
                    <XAxis dataKey="time" hide />
                    <YAxis tick={{ fill: "#64748b", fontSize: 10 }} axisLine={false} tickLine={false} domain={[0, 100]} />
                    <Tooltip
                      contentStyle={{ background: "rgba(9,20,38,0.95)", border: "1px solid rgba(255,255,255,0.08)", borderRadius: "8px", fontSize: "11px" }}
                    />
                    <Area type="monotone" dataKey="anomaly" name="Anomaly %" stroke="#6366f1" fill="url(#anomalyGrad)" strokeWidth={2} dot={false} />
                  </AreaChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Recent Events</CardTitle>
                <span className="text-xs text-slate-500">{events?.total ?? 0} total</span>
              </CardHeader>
              <CardContent className="pt-0">
                <div className="space-y-1 max-h-72 overflow-y-auto">
                  {events?.items.slice(0, 20).map((evt) => (
                    <div
                      key={evt.id}
                      className={cn(
                        "flex items-center gap-3 py-1.5 px-2 rounded-lg",
                        evt.is_anomalous && "bg-red-500/5 border border-red-500/10",
                        evt.is_failed && !evt.is_anomalous && "bg-orange-500/5"
                      )}
                    >
                      <div className={cn("w-1.5 h-1.5 rounded-full flex-shrink-0",
                        evt.is_anomalous ? "bg-red-400" : evt.is_failed ? "bg-orange-400" : "bg-green-400 opacity-40"
                      )} />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-mono text-slate-300">{evt.action}</span>
                          <Badge className={cn("text-[9px]",
                            evt.result === "success" ? "bg-green-500/10 text-green-400" : "bg-red-500/10 text-red-400"
                          )}>
                            {evt.result}
                          </Badge>
                          {evt.anomaly_score !== null && evt.anomaly_score > 0.6 && (
                            <Badge className="bg-red-500/10 text-red-400 text-[9px]">
                              anomaly: {Math.round(evt.anomaly_score * 100)}%
                            </Badge>
                          )}
                        </div>
                        <p className="text-[10px] text-slate-600 font-mono truncate">
                          {evt.region} · {evt.source_ip}
                        </p>
                      </div>
                      <span className="text-[10px] text-slate-600 flex-shrink-0">{formatDate(evt.timestamp)}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}

        {activeTab === "remediation" && (
          <motion.div key="remediation" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="space-y-4">
            {/* Action panel */}
            <Card>
              <CardHeader>
                <CardTitle>Apply Action</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {(["alert", "reduce_permissions", "quarantine", "suspend"] as ActionType[]).map((action) => (
                    <Button
                      key={action}
                      size="sm"
                      variant={action === "suspend" ? "warning" : "secondary"}
                      loading={applyAction.isPending && applyAction.variables?.action === action}
                      onClick={() => applyAction.mutate({ action })}
                    >
                      {actionLabels[action]}
                    </Button>
                  ))}
                </div>
                {applyAction.isError && (
                  <p className="mt-2 text-xs text-red-400">
                    {(applyAction.error as Error)?.message ?? "Action failed"}
                  </p>
                )}
              </CardContent>
            </Card>

            {/* History */}
            <Card>
              <CardHeader>
                <CardTitle>Remediation History</CardTitle>
                <span className="text-xs text-slate-500">{remediations?.length ?? 0} actions</span>
              </CardHeader>
              <CardContent className="pt-0">
                {!remediations?.length ? (
                  <p className="text-sm text-slate-600 text-center py-6">No remediation history</p>
                ) : (
                  <div className="space-y-2">
                    {remediations.map((log) => (
                      <div
                        key={log.id}
                        className={cn(
                          "flex items-center gap-3 p-3 rounded-lg border",
                          log.rolled_back ? "border-white/[0.04] opacity-60" : "border-white/[0.06]"
                        )}
                      >
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 mb-0.5">
                            <Badge className={cn("capitalize text-[10px]", actionColors[log.action_type])}>
                              {actionLabels[log.action_type]}
                            </Badge>
                            <Badge className={log.triggered_by === "auto" ? "bg-purple-500/10 text-purple-400" : "bg-blue-500/10 text-blue-400"}>
                              {log.triggered_by}
                            </Badge>
                            {log.rolled_back && (
                              <Badge className="bg-slate-500/10 text-slate-400">rolled back</Badge>
                            )}
                          </div>
                          <div className="flex items-center gap-3">
                            <span className="text-[10px] text-slate-600">{formatDate(log.triggered_at)}</span>
                            {log.risk_score_at && (
                              <span className="text-[10px] text-slate-600">risk: {Math.round(log.risk_score_at)}</span>
                            )}
                            {log.notes && (
                              <span className="text-[10px] text-slate-500 truncate">{log.notes}</span>
                            )}
                          </div>
                        </div>
                        {log.is_reversible && !log.rolled_back && (
                          <Button
                            size="sm"
                            variant="ghost"
                            loading={rollback.isPending}
                            onClick={() => rollback.mutate(log.id)}
                          >
                            <RotateCcw size={11} />
                            Rollback
                          </Button>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
