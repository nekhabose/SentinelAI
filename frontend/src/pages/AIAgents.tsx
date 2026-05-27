import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Bot, AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import { identitiesApi } from "../services/api";
import { RiskRing } from "../components/identities/RiskRing";
import { Badge } from "../components/ui/Badge";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/Card";
import { Skeleton } from "../components/ui/Skeleton";
import { riskBgClasses, statusBgClasses, formatDate } from "../utils/risk";

export function AIAgents() {
  const { data, isLoading } = useQuery({
    queryKey: ["ai-agents"],
    queryFn: () => identitiesApi.list({ type: ["ai_agent"], sort_by: "risk_score", sort_dir: "desc", page_size: 50 }),
    refetchInterval: 30000,
  });

  const agents = data?.items ?? [];

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-48" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[...Array(6)].map((_, i) => <Skeleton key={i} className="h-44 rounded-xl" />)}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Bot size={20} className="text-cyan-400" />
            AI Agents
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            {agents.length} AI agent identities registered · monitoring for prompt injection and tool misuse
          </p>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-3 gap-4">
        {[
          {
            label: "Total Agents",
            value: agents.length,
            color: "text-cyan-400",
          },
          {
            label: "Unmonitored",
            value: agents.filter((a) => !a.ai_prompt_hash).length,
            color: "text-red-400",
          },
          {
            label: "At Risk",
            value: agents.filter((a) => a.risk_score >= 60).length,
            color: "text-orange-400",
          },
        ].map(({ label, value, color }) => (
          <Card key={label}>
            <CardContent className="pt-4">
              <p className={`text-3xl font-bold ${color}`}>{value}</p>
              <p className="text-xs text-slate-500 mt-1">{label}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {agents.length === 0 ? (
        <Card>
          <CardContent className="py-16 text-center">
            <Bot size={40} className="mx-auto text-slate-700 mb-3" />
            <p className="text-slate-500">No AI agent identities found</p>
            <p className="text-xs text-slate-600 mt-1">
              Install the identity-risk-sdk in your AI agents to register them
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {agents.map((agent) => (
            <Link key={agent.id} to={`/identities/${agent.id}`}>
              <Card hover className="h-full">
                <CardContent className="pt-5">
                  <div className="flex items-start gap-3 mb-4">
                    <RiskRing score={agent.risk_score} level={agent.risk_level} size={52} strokeWidth={4} />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-sm text-white truncate">{agent.display_name}</p>
                      <p className="text-[10px] font-mono text-slate-500 truncate">{agent.name}</p>
                      <div className="flex items-center gap-1.5 mt-1.5">
                        <Badge className={riskBgClasses[agent.risk_level]}>{agent.risk_level}</Badge>
                        <Badge className={statusBgClasses[agent.status]}>{agent.status}</Badge>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-2 border-t border-white/[0.06] pt-3">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] text-slate-600">Framework</span>
                      <span className="text-[10px] text-slate-400 font-mono">
                        {agent.ai_framework ?? "unknown"}
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] text-slate-600">Prompt hash</span>
                      <span className="flex items-center gap-1 text-[10px]">
                        {agent.ai_prompt_hash ? (
                          <><CheckCircle2 size={10} className="text-green-400" />
                          <span className="text-green-400">Monitored</span></>
                        ) : (
                          <><AlertTriangle size={10} className="text-red-400" />
                          <span className="text-red-400">Unmonitored</span></>
                        )}
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] text-slate-600">Tools allowlist</span>
                      <span className="flex items-center gap-1 text-[10px]">
                        {agent.ai_allowed_tools?.length ? (
                          <><CheckCircle2 size={10} className="text-green-400" />
                          <span className="text-green-400">{agent.ai_allowed_tools.length} tools</span></>
                        ) : (
                          <><ShieldAlert size={10} className="text-amber-400" />
                          <span className="text-amber-400">No allowlist</span></>
                        )}
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] text-slate-600">Last active</span>
                      <span className="text-[10px] font-mono text-slate-500">{formatDate(agent.last_active_at)}</span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
