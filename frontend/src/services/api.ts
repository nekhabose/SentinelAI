import axios from "axios";
import type {
  Identity,
  IdentityDetail,
  IdentityListResponse,
  BehaviorEvent,
  RemediationLog,
  DashboardStats,
  GraphData,
  ActionType,
} from "../types";

const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
  timeout: 15000,
});

// ── Identities ─────────────────────────────────────────────────────────────

export interface ListParams {
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_dir?: "asc" | "desc";
  type?: string[];
  source?: string[];
  status?: string[];
  risk_level?: string[];
  min_risk_score?: number;
  max_risk_score?: number;
  search?: string;
}

export const identitiesApi = {
  list: (params: ListParams = {}): Promise<IdentityListResponse> => {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val === undefined || val === null || val === "") return;
      if (Array.isArray(val)) {
        val.forEach((v) => q.append(key, String(v)));
      } else {
        q.set(key, String(val));
      }
    });
    return api.get<IdentityListResponse>(`/identities?${q.toString()}`).then((r) => r.data);
  },

  get: (id: string): Promise<IdentityDetail> =>
    api.get<IdentityDetail>(`/identities/${id}`).then((r) => r.data),

  refreshScore: (id: string): Promise<Identity> =>
    api.post<Identity>(`/identities/${id}/refresh-score`).then((r) => r.data),

  getGraph: (id: string): Promise<GraphData> =>
    api.get<GraphData>(`/identities/${id}/graph`).then((r) => r.data),
};

// ── Risk ───────────────────────────────────────────────────────────────────

export const riskApi = {
  dashboard: (): Promise<DashboardStats> =>
    api.get<DashboardStats>("/risk/dashboard").then((r) => r.data),

  refreshAll: (): Promise<{ message: string }> =>
    api.post<{ message: string }>("/risk/refresh-all").then((r) => r.data),
};

// ── Events ─────────────────────────────────────────────────────────────────

export const eventsApi = {
  forIdentity: (
    id: string,
    page = 1,
    pageSize = 30
  ): Promise<{ items: BehaviorEvent[]; total: number; page: number; page_size: number }> =>
    api
      .get(`/events/${id}?page=${page}&page_size=${pageSize}`)
      .then((r) => r.data),

  recent: (limit = 20): Promise<BehaviorEvent[]> =>
    api.get<BehaviorEvent[]>(`/events/recent/all?limit=${limit}`).then((r) => r.data),
};

// ── Remediation ────────────────────────────────────────────────────────────

export const remediationApi = {
  history: (identityId: string): Promise<RemediationLog[]> =>
    api.get<RemediationLog[]>(`/remediation/${identityId}`).then((r) => r.data),

  apply: (
    identityId: string,
    action: ActionType,
    notes?: string
  ): Promise<RemediationLog> =>
    api
      .post<RemediationLog>(`/remediation/${identityId}/action`, {
        action_type: action,
        notes,
        triggered_by_user: "admin@acme.com",
      })
      .then((r) => r.data),

  rollback: (logId: string): Promise<{ message: string }> =>
    api
      .post<{ message: string }>(`/remediation/rollback/${logId}`, {
        rolled_back_by: "admin@acme.com",
      })
      .then((r) => r.data),
};
