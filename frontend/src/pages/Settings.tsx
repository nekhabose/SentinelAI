import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { CheckCircle2, Circle, Zap, Shield, Bot, Activity } from "lucide-react";

const integrations = [
  { name: "AWS IAM", description: "CloudTrail + IAM Access Analyzer", status: "connected", icon: "🟠" },
  { name: "Okta", description: "Event Hooks + System Log API", status: "connected", icon: "🔵" },
  { name: "Azure AD", description: "Diagnostic Settings + Graph API", status: "pending", icon: "🔷" },
  { name: "GCP IAM", description: "Cloud Audit Logs + Asset Inventory", status: "pending", icon: "🔴" },
];

const thresholds = [
  { label: "Auto-Suspend Threshold", value: 85, description: "Risk score at which identities are automatically suspended" },
  { label: "Human Approval Required", value: 80, description: "Blast radius score requiring manual approval before action" },
  { label: "Reduce Permissions", value: 70, description: "Risk score at which stale permissions are auto-removed" },
  { label: "Alert Only", value: 50, description: "Minimum score to trigger an alert" },
  { label: "Staleness Warning (days)", value: 60, description: "Days inactive before staleness score begins rising" },
  { label: "Staleness Critical (days)", value: 90, description: "Days inactive before maximum staleness penalty" },
];

export function Settings() {
  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-white">Settings</h1>
        <p className="text-sm text-slate-500 mt-0.5">Configure risk thresholds, integrations, and notifications</p>
      </div>

      {/* Integrations */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Zap size={14} className="text-indigo-400" />
            <CardTitle>Integrations</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="pt-0 space-y-3">
          {integrations.map((integ) => (
            <div
              key={integ.name}
              className="flex items-center justify-between p-3 rounded-lg border border-white/[0.06] hover:bg-white/[0.02] transition-colors"
            >
              <div className="flex items-center gap-3">
                <span className="text-xl">{integ.icon}</span>
                <div>
                  <p className="text-sm font-medium text-slate-200">{integ.name}</p>
                  <p className="text-xs text-slate-500">{integ.description}</p>
                </div>
              </div>
              <Badge
                className={
                  integ.status === "connected"
                    ? "bg-green-500/10 text-green-400 border-green-500/20"
                    : "bg-slate-500/10 text-slate-500 border-slate-500/20"
                }
              >
                {integ.status === "connected" ? (
                  <CheckCircle2 size={10} />
                ) : (
                  <Circle size={10} />
                )}
                {integ.status}
              </Badge>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Risk Thresholds */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Shield size={14} className="text-indigo-400" />
            <CardTitle>Risk Thresholds</CardTitle>
          </div>
          <span className="text-xs text-slate-500">Read-only (edit via config file)</span>
        </CardHeader>
        <CardContent className="pt-0 space-y-3">
          {thresholds.map((t) => (
            <div key={t.label} className="flex items-center justify-between gap-4">
              <div className="flex-1">
                <p className="text-xs font-medium text-slate-300">{t.label}</p>
                <p className="text-[10px] text-slate-600 mt-0.5">{t.description}</p>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                <div className="w-32 h-1.5 rounded-full bg-white/[0.05] overflow-hidden">
                  <div
                    className="h-full rounded-full bg-indigo-500/70"
                    style={{ width: `${t.value}%` }}
                  />
                </div>
                <span className="text-xs font-mono text-indigo-300 w-8 text-right">{t.value}</span>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Score Weights */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Activity size={14} className="text-indigo-400" />
            <CardTitle>Score Weights</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          <div className="space-y-3">
            {[
              { label: "Permission Score", weight: 30, color: "#6366f1" },
              { label: "Behavioral Score", weight: 30, color: "#8b5cf6" },
              { label: "Staleness Score", weight: 20, color: "#06b6d4" },
              { label: "Association Score", weight: 10, color: "#f97316" },
              { label: "AI-Specific Score", weight: 10, color: "#22c55e" },
            ].map((w) => (
              <div key={w.label} className="flex items-center gap-3">
                <span className="text-xs text-slate-400 w-40">{w.label}</span>
                <div className="flex-1 h-1.5 rounded-full bg-white/[0.05] overflow-hidden">
                  <div
                    className="h-full rounded-full"
                    style={{ width: `${w.weight}%`, backgroundColor: w.color }}
                  />
                </div>
                <span className="text-xs font-mono text-slate-400 w-8 text-right">{w.weight}%</span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* AI Agent Settings */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Bot size={14} className="text-cyan-400" />
            <CardTitle>AI Agent Monitoring</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="pt-0 space-y-2">
          {[
            { label: "Prompt hash monitoring", enabled: true },
            { label: "Tool allowlist enforcement", enabled: true },
            { label: "Inter-agent trust verification", enabled: false },
            { label: "Jailbreak pattern detection", enabled: false },
            { label: "Token budget alerts", enabled: true },
          ].map((f) => (
            <div key={f.label} className="flex items-center justify-between py-1.5">
              <span className="text-xs text-slate-400">{f.label}</span>
              <Badge
                className={
                  f.enabled
                    ? "bg-green-500/10 text-green-400 border-green-500/20"
                    : "bg-slate-500/10 text-slate-500 border-slate-500/20"
                }
              >
                {f.enabled ? "Enabled" : "Coming soon"}
              </Badge>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
