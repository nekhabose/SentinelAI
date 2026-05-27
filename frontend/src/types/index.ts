export type IdentityType = "human" | "service_account" | "api_key" | "ai_agent" | "oauth_client" | "bot";
export type IdentitySource = "aws_iam" | "azure_ad" | "gcp_iam" | "okta" | "github" | "custom";
export type IdentityStatus = "active" | "suspended" | "revoked" | "pending_review" | "ephemeral";
export type RiskLevel = "critical" | "high" | "medium" | "low";
export type ActionType = "alert" | "reduce_permissions" | "quarantine" | "suspend" | "revoke";

export interface Identity {
  id: string;
  name: string;
  display_name: string;
  type: IdentityType;
  source: IdentitySource;
  status: IdentityStatus;
  risk_score: number;
  risk_level: RiskLevel;
  permission_score: number;
  behavioral_score: number;
  staleness_score: number;
  association_score: number;
  ai_specific_score: number;
  risk_explanation: string | null;
  tags: string[];
  created_at: string;
  last_active_at: string | null;
  score_updated_at: string | null;
  external_id: string | null;
  ai_framework: string | null;
  ai_allowed_tools: string[] | null;
  ai_prompt_hash: string | null;
  extra_metadata: Record<string, unknown>;
}

export interface Permission {
  id: string;
  resource: string;
  action: string;
  effect: "allow" | "deny";
  sensitivity: "critical" | "high" | "medium" | "low";
  is_stale: boolean;
  is_wildcard: boolean;
  last_used_at: string | null;
  use_count_90d: number;
  risk_weight: number;
}

export interface IdentityDetail extends Identity {
  permissions: Permission[];
  permission_count: number;
  stale_permission_count: number;
  wildcard_permission_count: number;
  blast_radius_score: number;
  recent_event_count: number;
  failed_event_count_24h: number;
  remediation_count: number;
}

export interface IdentityListResponse {
  items: Identity[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface BehaviorEvent {
  id: string;
  identity_id: string;
  timestamp: string;
  event_type: string;
  action: string;
  resource: string | null;
  result: "success" | "failure" | "denied" | "error";
  source_ip: string | null;
  cloud_provider: string | null;
  region: string | null;
  anomaly_score: number | null;
  is_anomalous: boolean;
  is_failed: boolean;
  context: Record<string, unknown>;
}

export interface RemediationLog {
  id: string;
  identity_id: string;
  identity_name: string | null;
  action_type: ActionType;
  triggered_by: "auto" | "human";
  triggered_at: string;
  triggered_by_user: string | null;
  risk_score_at: number | null;
  blast_radius_at: number | null;
  notes: string | null;
  rolled_back: boolean;
  rolled_back_at: string | null;
  rolled_back_by: string | null;
  is_reversible: boolean;
}

export interface RiskDistribution {
  critical: number;
  high: number;
  medium: number;
  low: number;
}

export interface TypeDistribution {
  type: IdentityType;
  count: number;
  avg_risk: number;
}

export interface DashboardStats {
  total_identities: number;
  at_risk_count: number;
  critical_count: number;
  ai_agent_count: number;
  pending_actions: number;
  suspended_count: number;
  stale_identities: number;
  new_identities_24h: number;
  risk_distribution: RiskDistribution;
  type_distribution: TypeDistribution[];
  top_critical: Array<{
    id: string;
    name: string;
    type: IdentityType;
    risk_score: number;
    risk_level: RiskLevel;
    status: IdentityStatus;
  }>;
  recent_alerts: Array<{
    id: string;
    identity_id: string;
    action: ActionType;
    triggered_at: string;
    risk_score_at: number | null;
  }>;
}

export interface GraphNode {
  id: string;
  label: string;
  type: string;
  source?: string;
  sensitivity?: string;
  risk_score?: number;
  status?: string;
}

export interface GraphLink {
  source: string;
  target: string;
  action: string;
  effect: string;
  is_stale: boolean;
  is_wildcard: boolean;
  sensitivity: string;
}

export interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

// Utility types for filter state
export interface IdentityFilters {
  type: IdentityType[];
  source: IdentitySource[];
  status: IdentityStatus[];
  risk_level: RiskLevel[];
  search: string;
  min_risk_score?: number;
  max_risk_score?: number;
}
