import type { RiskLevel, IdentityType, IdentityStatus, ActionType } from "../types";

export const riskColors: Record<RiskLevel, string> = {
  critical: "#ef4444",
  high: "#f97316",
  medium: "#eab308",
  low: "#22c55e",
};

export const riskBgClasses: Record<RiskLevel, string> = {
  critical: "bg-red-500/10 text-red-400 border-red-500/20",
  high: "bg-orange-500/10 text-orange-400 border-orange-500/20",
  medium: "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
  low: "bg-green-500/10 text-green-400 border-green-500/20",
};

export const riskBorderClasses: Record<RiskLevel, string> = {
  critical: "border-red-500/30",
  high: "border-orange-500/30",
  medium: "border-yellow-500/30",
  low: "border-green-500/30",
};

export const riskGlowClasses: Record<RiskLevel, string> = {
  critical: "shadow-red-500/20",
  high: "shadow-orange-500/20",
  medium: "shadow-yellow-500/20",
  low: "shadow-green-500/20",
};

export const getRiskLevel = (score: number): RiskLevel => {
  if (score >= 80) return "critical";
  if (score >= 60) return "high";
  if (score >= 40) return "medium";
  return "low";
};

export const identityTypeLabels: Record<IdentityType, string> = {
  human: "Human",
  service_account: "Service Account",
  api_key: "API Key",
  ai_agent: "AI Agent",
  oauth_client: "OAuth Client",
  bot: "Bot",
};

export const identityTypeIcons: Record<IdentityType, string> = {
  human: "👤",
  service_account: "⚙️",
  api_key: "🔑",
  ai_agent: "🤖",
  oauth_client: "🔗",
  bot: "🦾",
};

export const identityTypeBgClasses: Record<IdentityType, string> = {
  human: "bg-blue-500/10 text-blue-400 border-blue-500/20",
  service_account: "bg-purple-500/10 text-purple-400 border-purple-500/20",
  api_key: "bg-amber-500/10 text-amber-400 border-amber-500/20",
  ai_agent: "bg-cyan-500/10 text-cyan-400 border-cyan-500/20",
  oauth_client: "bg-pink-500/10 text-pink-400 border-pink-500/20",
  bot: "bg-violet-500/10 text-violet-400 border-violet-500/20",
};

export const statusBgClasses: Record<IdentityStatus, string> = {
  active: "bg-green-500/10 text-green-400",
  suspended: "bg-orange-500/10 text-orange-400",
  revoked: "bg-red-500/10 text-red-400",
  pending_review: "bg-yellow-500/10 text-yellow-400",
  ephemeral: "bg-blue-500/10 text-blue-400",
};

export const actionLabels: Record<ActionType, string> = {
  alert: "Alert",
  reduce_permissions: "Reduce Permissions",
  quarantine: "Quarantine",
  suspend: "Suspend",
  revoke: "Revoke",
};

export const actionColors: Record<ActionType, string> = {
  alert: "text-blue-400",
  reduce_permissions: "text-yellow-400",
  quarantine: "text-orange-400",
  suspend: "text-red-400",
  revoke: "text-red-600",
};

export const sourceLabels: Record<string, string> = {
  aws_iam: "AWS IAM",
  azure_ad: "Azure AD",
  gcp_iam: "GCP IAM",
  okta: "Okta",
  github: "GitHub",
  custom: "Custom",
};

export const sourceBgClasses: Record<string, string> = {
  aws_iam: "bg-orange-500/10 text-orange-300",
  azure_ad: "bg-blue-500/10 text-blue-300",
  gcp_iam: "bg-red-500/10 text-red-300",
  okta: "bg-sky-500/10 text-sky-300",
  github: "bg-slate-500/10 text-slate-300",
  custom: "bg-violet-500/10 text-violet-300",
};

export const formatScore = (score: number): string => Math.round(score).toString();

export const formatDate = (dateStr: string | null): string => {
  if (!dateStr) return "Never";
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffDays === 0) {
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    if (diffHours === 0) return "Just now";
    return `${diffHours}h ago`;
  }
  if (diffDays === 1) return "Yesterday";
  if (diffDays < 7) return `${diffDays}d ago`;
  if (diffDays < 30) return `${Math.floor(diffDays / 7)}w ago`;
  if (diffDays < 365) return `${Math.floor(diffDays / 30)}mo ago`;
  return `${Math.floor(diffDays / 365)}y ago`;
};

export const cn = (...classes: (string | undefined | null | false)[]): string =>
  classes.filter(Boolean).join(" ");
