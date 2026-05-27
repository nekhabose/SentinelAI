# AI Identity Risk Agent — Architecture Plan

> **Target:** Mid-market companies (100–2,000 employees) on AWS + Okta  
> **Differentiator:** First IAM platform to treat AI agent identities as a first-class security primitive  
> **Build timeline:** 24 weeks across 3 phases

---

## The Problem

Machine identities — service accounts, API keys, OAuth clients, and AI agents — are multiplying faster than any security team can track. Existing IAM tools (Okta, CyberArk, SailPoint) were designed for humans and bolt machine support on as an afterthought. None of them understand AI agent behavior.

The specific gaps:
1. No one inventories AI agent identities or models what "normal" tool-call behavior looks like
2. Blast radius of a compromised service account or AI agent is unknown until after an incident
3. 67% of unused permissions are never cleaned up — everything is over-provisioned
4. Mid-market companies have no IAM security team; they need automation, not dashboards to manage

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         INGESTION LAYER                              │
│  AWS IAM/CloudTrail │ Azure AD │ GCP IAM │ Okta │ AI Agent SDKs    │
│            ↓              ↓         ↓        ↓         ↓            │
│              Kafka Topics (per provider, per event type)             │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│                      PROCESSING LAYER                                │
│   Normalizer → Deduplicator → Enricher → Event Router               │
└──────────┬──────────────────────┬────────────────────┬──────────────┘
           │                      │                    │
    ┌──────▼──────┐      ┌────────▼────────┐  ┌───────▼──────────────┐
    │  Identity   │      │  Behavior       │  │  Risk Scoring        │
    │  Graph      │      │  Engine         │  │  Engine              │
    │  (Neo4j)    │      │  (TimescaleDB   │  │                      │
    │             │      │   + ML Models)  │  │  permission_score    │
    │  Identities │      │                 │  │  behavioral_score    │
    │  Permissions│      │  Per-identity   │  │  staleness_score     │
    │  Roles      │      │  baselines      │  │  association_score   │
    │  Blast Radii│      │  Anomaly scores │  │  ai_specific_score   │
    │  Lineage    │      │                 │  │                      │
    └──────┬──────┘      └────────┬────────┘  └───────┬──────────────┘
           │                      │                    │
┌──────────▼──────────────────────▼────────────────────▼──────────────┐
│                   POLICY ENFORCEMENT ENGINE                          │
│   Circuit Breaker → Blast Radius Gate → Graduated Response          │
│   alert | reduce permissions | quarantine | suspend | revoke        │
│                   + Rollback Log (every action reversible)          │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│                        API + DASHBOARD                               │
│   FastAPI REST │ WebSocket (real-time scores) │ React + D3 graphs   │
│   SCIM endpoint│ Webhooks / SOAR integration  │ Blast radius viz    │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Data Models

### Identity (Neo4j node)
```
Identity {
  id: UUID
  type: ENUM(human | service_account | api_key | oauth_client
             | ai_agent | bot | federated)
  source: ENUM(aws_iam | azure_ad | gcp_iam | okta | github | custom)
  external_id: string        // provider's native ID
  name: string
  created_at: datetime
  last_active_at: datetime
  status: ENUM(active | suspended | revoked | pending_review | ephemeral)
  risk_score: float          // 0-100, continuously updated
  tags: string[]             // ['critical', 'prod', 'auto-remediable', 'ai-agent']
  metadata: json
}
```

### Permission (Neo4j relationship)
```
(Identity)-[:HAS_PERMISSION {
  resource: string           // "arn:aws:s3:::prod-bucket"
  action: string             // "s3:GetObject" or "*"
  effect: ENUM(allow | deny)
  granted_at: datetime
  granted_by_id: UUID
  last_used_at: datetime
  use_count_90d: int
  is_stale: bool             // unused in last 90 days
}]->(Resource)
```

### BehaviorEvent (TimescaleDB — hypertable on timestamp)
```sql
CREATE TABLE behavior_events (
  event_id        UUID,
  identity_id     UUID          NOT NULL,
  timestamp       TIMESTAMPTZ   NOT NULL,   -- hypertable partition key
  event_type      TEXT,                     -- 'api_call' | 'login' | 'resource_access'
  action          TEXT,
  resource        TEXT,
  result          TEXT,                     -- 'success' | 'failure' | 'denied' | 'error'
  source_ip       INET,
  cloud_provider  TEXT,
  anomaly_score   FLOAT,                    -- filled async by ML engine
  context         JSONB
);
SELECT create_hypertable('behavior_events', 'timestamp');
```

### RiskSnapshot (TimescaleDB)
```sql
CREATE TABLE risk_snapshots (
  identity_id       UUID          NOT NULL,
  timestamp         TIMESTAMPTZ   NOT NULL,
  total_score       FLOAT,
  permission_score  FLOAT,
  behavioral_score  FLOAT,
  staleness_score   FLOAT,
  association_score FLOAT,
  ai_specific_score FLOAT,        -- 0 for non-AI identities
  factors           JSONB,        -- explainability breakdown
  triggered_policies TEXT[]
);
SELECT create_hypertable('risk_snapshots', 'timestamp');
```

### AIAgentIdentity (additional Neo4j properties on Identity nodes)
```
{
  framework:          ENUM(langchain | autogen | crewai | openai | custom)
  parent_agent_id:    UUID          // sub-agent lineage
  session_id:         UUID          // ephemeral session
  token_budget:       int           // triggers review if exceeded
  allowed_tools:      string[]      // explicit capability allowlist
  prompt_hash:        string        // SHA-256 of system prompt
  trust_certificate:  string        // signed JWT from orchestrator
  framework_version:  string
  deployment_env:     string
}
```

### RemediationLog (PostgreSQL)
```sql
CREATE TABLE remediation_log (
  action_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  identity_id          UUID          NOT NULL,
  action_type          TEXT          NOT NULL,  -- alert|reduce|quarantine|suspend|revoke
  triggered_by         TEXT          NOT NULL,  -- 'auto' | 'human'
  triggered_at         TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  risk_score_at        FLOAT,
  blast_radius_at      FLOAT,
  changed_permissions  JSONB,        -- before/after snapshot for rollback
  rolled_back          BOOLEAN       DEFAULT FALSE,
  rolled_back_at       TIMESTAMPTZ,
  rolled_back_by       UUID
);
```

---

## Risk Scoring Engine

### Formula
```
total_score = (
  0.30 × permission_score  +
  0.30 × behavioral_score  +
  0.20 × staleness_score   +
  0.10 × association_score +
  0.10 × ai_specific_score   ← weighted 0 for non-AI identities
)
```

### permission_score
| Factor | Weight |
|--------|--------|
| Blast radius (# accessible sensitive resources) | High |
| Wildcard permissions present (`*`, `admin`) | High |
| % permissions unused in last 90 days | Medium |
| Distance from least-privilege baseline | Medium |
| PII/secrets in scope of accessible resources | High |

### behavioral_score
| Factor | Notes |
|--------|-------|
| Isolation Forest anomaly (per-identity baseline) | Phase 2 |
| API call velocity spike vs. 30-day rolling avg | Phase 1 (rule) |
| Geo anomaly: new region or impossible travel | Phase 1 (rule) |
| Time anomaly: activity at statistically unusual hours | Phase 2 |
| Failed auth rate in 1-hour sliding window | Phase 1 (rule) |
| New resource access: never-previously-touched resources | Phase 1 (rule) |
| Lateral movement in graph (unusual traversal patterns) | Phase 2 |

### staleness_score
- `days_since_last_use > 90` → +30 pts
- `unused_permission_pct > 50%` → +20 pts
- `credential_age_days > 90` → +15 pts
- Orphaned account (parent user/service gone) → +35 pts

### ai_specific_score (AI agent identities only)
| Signal | Description |
|--------|-------------|
| `prompt_hash_changed` | System prompt tampered mid-session |
| `tool_call_outside_allowlist` | Agent called an API not pre-registered |
| `trust_cert_failure` | Called by unverified agent (no valid JWT) |
| `credential_exfil_pattern` | Agent reading/writing its own credential values |
| `token_budget_exceeded` | Session running far beyond expected duration |
| `unusual_delegation_chain` | A → B → C where C accesses resources A cannot |
| `jailbreak_indicator` | LLM classifier flagged tool-call sequence pattern |

### Explainability — every score surfaces a human-readable reason
```json
{
  "total_score": 78,
  "explanation": "High risk: 67% of permissions unused in 90 days (+24pts), 
                  unusual API call spike at 3am (+18pts), 
                  connected to suspended identity svc-legacy-api (+12pts)",
  "factors": { ... }
}
```

---

## Policy Enforcement Engine (Circuit Breaker)

The highest-risk component. A false-positive auto-revocation of a prod service account causes an outage. Every automated action is gated and reversible.

```
Decision tree (evaluated in order):

1. Tagged ['manual-only', 'prod-critical']?
   → ALERT ONLY. Never auto-act. Page human via PagerDuty.

2. blast_radius_score > 80?
   → Auto-quarantine (read-only mode) immediately
   → Open human approval workflow (Slack/email with approve/deny)
   → Wait for human decision before any further action

3. risk_score > 85 AND blast_radius_score ≤ 50?
   → Auto-suspend credentials
   → Create ticket in Jira/Linear
   → Alert via Slack + webhook

4. risk_score > 70 AND blast_radius_score ≤ 30?
   → Auto-remove ONLY stale, unused permissions (never active ones)
   → Alert

5. risk_score > 50?
   → Alert + recommendation card in dashboard
   → No auto-action

ALL automated actions:
  → Written to remediation_log before execution
  → One-click rollback available in dashboard (≤ 5s restore SLA)
  → Webhook fired to SOAR/SIEM immediately
```

---

## Ingestion Adapters

Each cloud provider gets its own adapter. **Core logic never touches provider APIs directly** — all adapters normalize to a common event schema before Kafka.

| Provider | Mechanism | Latency |
|----------|-----------|---------|
| AWS IAM | CloudTrail → EventBridge → SNS → Kafka | ~30s |
| AWS inventory | IAM API polling every 15 min | 15 min |
| Okta | Event Hooks (push) → Kafka adapter | ~5s |
| Azure AD | Diagnostic Settings → Event Hub → Kafka | ~60s |
| GCP | Cloud Audit Logs → Pub/Sub → Kafka | ~30s |
| AI Agent SDK | SDK wraps every tool call → Kafka | Real-time |

### AI Agent SDK (differentiator — 3 lines to integrate)
```python
from identity_risk_sdk import AgentIdentity

agent = AgentIdentity.register(
    name="customer-support-agent",
    framework="langchain",
    allowed_tools=["search_kb", "create_ticket"],
    token_budget=50_000,
)
# SDK auto-wraps every LangChain tool call → emits BehaviorEvent to Kafka
# Hashes system prompt on init; detects changes mid-session automatically
```

---

## ML Model Strategy

| Phase | Model | Trigger |
|-------|-------|---------|
| 1 (MVP) | Rule-based scoring only | Ship immediately, no data needed |
| 2 | Isolation Forest (per-identity) | After 30 behavior events per identity |
| 3 | LSTM sequence model | After 1,000 tool-call sequences per agent type |

**Cold start:** New identities use peer group model (same type + source) until 30 events accumulate.

**Retraining:** Celery scheduled task, weekly per identity, daily for high-activity ones.

**Deployment:** Async scorer — anomaly scoring never blocks event ingestion pipeline.

---

## Tech Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| Ingestion workers | **Go** | High throughput, low memory, excellent Kafka client |
| API / processing | **Python + FastAPI** | Async, ML ecosystem, rapid dev |
| Identity graph | **Neo4j** | Blast radius = graph traversal; Cypher does it in 1 query |
| Time-series events | **TimescaleDB** | SQL familiarity, continuous aggregations, columnar compression |
| Message bus | **Apache Kafka** | Durable, replayable; adapter isolation |
| ML models | **scikit-learn → PyTorch** | Isolation Forest (Ph2), LSTM (Ph3) |
| Task queue | **Celery + Redis** | Async remediation workflows + model retraining |
| Frontend | **React + D3.js** | D3 required for interactive graph/blast-radius visualization |
| Auth (platform) | **OAuth 2.0 + RBAC** | Dogfood identity security on our own platform |
| Infra (dev) | **Docker Compose** | All datastores local in one command |
| Infra (prod) | **Kubernetes + Terraform** | Standard cloud deployment |

---

## Project Structure

```
identity-risk-agent/
├── ingestion/
│   ├── adapters/
│   │   ├── aws.go              # CloudTrail → Kafka
│   │   ├── okta.go             # Okta hooks → Kafka
│   │   ├── azure.go            # Event Hub → Kafka (Phase 2)
│   │   └── ai_agent.go         # SDK events → Kafka
│   └── normalizer/             # All providers → common event schema
├── processing/
│   ├── identity_graph/         # Neo4j write models + Cypher queries
│   ├── behavior_engine/        # TimescaleDB writes + async anomaly scoring
│   └── risk_engine/            # Score calculation + snapshot writes
├── enforcement/
│   ├── circuit_breaker.py      # Blast radius gate logic
│   ├── policies.py             # Rule definitions (YAML-driven)
│   ├── actions.py              # suspend/revoke/quarantine executors
│   └── rollback.py             # Remediation log + undo
├── ml/
│   ├── isolation_forest.py     # Per-identity anomaly models
│   ├── peer_group.py           # Cold-start peer group model
│   ├── lstm_sequence.py        # Phase 3 sequence model
│   └── training_jobs/          # Celery tasks for model retraining
├── api/
│   ├── main.py                 # FastAPI app entrypoint
│   ├── routes/
│   │   ├── identities.py       # GET /identities, GET /identities/{id}
│   │   ├── risk.py             # GET /risk-scores, GET /risk-scores/{id}
│   │   ├── remediation.py      # POST /actions, POST /actions/{id}/rollback
│   │   └── webhooks.py         # Outbound webhook management
│   └── websocket.py            # Real-time risk score streaming
├── sdk/
│   ├── python/                 # pip install identity-risk-sdk
│   │   ├── identity_risk_sdk/
│   │   │   ├── agent.py        # AgentIdentity.register()
│   │   │   └── wrapper.py      # LangChain/AutoGen tool wrappers
│   └── javascript/             # npm install @identity-risk/sdk
├── dashboard/
│   └── src/
│       ├── components/
│       │   ├── IdentityGraph.tsx     # D3 blast radius visualizer
│       │   ├── RiskHeatmap.tsx       # Identity risk heatmap
│       │   ├── RemediationModal.tsx  # Approve/deny + rollback UI
│       │   └── AlertFeed.tsx         # Real-time alert stream
│       └── pages/
│           ├── Dashboard.tsx
│           ├── IdentityDetail.tsx
│           └── Settings.tsx
├── infra/
│   ├── docker-compose.yml      # Neo4j + TimescaleDB + Kafka + Redis
│   ├── terraform/
│   └── k8s/
└── tests/
    ├── unit/                   # Risk scoring, circuit breaker, normalizer
    ├── integration/            # Real Neo4j + TimescaleDB + Kafka in Docker
    └── e2e/                    # Full flow: event in → alert out
```

---

## Build Phases

### Phase 1 — Foundation (Weeks 1–8)
**Goal:** Shippable product with real AWS + Okta data, no ML yet

| Task | Component |
|------|-----------|
| Docker Compose: Neo4j + TimescaleDB + Kafka + Redis | infra/ |
| AWS CloudTrail → Kafka ingestion adapter | ingestion/adapters/aws.go |
| Okta Event Hooks → Kafka adapter | ingestion/adapters/okta.go |
| Event normalizer (CloudTrail/Okta → common schema) | ingestion/normalizer/ |
| Neo4j identity graph writer (inventory) | processing/identity_graph/ |
| TimescaleDB schema + behavior event writer | processing/behavior_engine/ |
| Rule-based risk scorer (staleness + wildcards + velocity) | processing/risk_engine/ |
| FastAPI: identity list, risk scores, permission detail | api/routes/ |
| React dashboard: identity table with risk scores | dashboard/ |
| Manual remediation: suspend/revoke with confirmation | enforcement/actions.py |
| Slack/email alerts for threshold breaches | enforcement/ |

**Demo checkpoint:** "Here are all 847 identities in your AWS + Okta environment, ranked by risk. These 23 service accounts haven't been used in 90+ days. Here are 5 with wildcard S3 permissions."

---

### Phase 2 — Intelligence (Weeks 9–16)
**Goal:** ML-powered behavioral detection + auto-remediation + multi-cloud

| Task | Component |
|------|-----------|
| Azure AD ingestion adapter | ingestion/adapters/azure.go |
| GCP ingestion adapter | ingestion/adapters/gcp.go |
| Isolation Forest per-identity models | ml/isolation_forest.py |
| Celery training jobs (weekly retraining) | ml/training_jobs/ |
| Blast radius calculator (Neo4j Cypher traversal) | processing/identity_graph/ |
| Circuit breaker enforcement engine | enforcement/circuit_breaker.py |
| RemediationLog + one-click rollback | enforcement/rollback.py |
| SOAR webhook integration | api/routes/webhooks.py |
| D3.js interactive graph with blast radius overlay | dashboard/components/IdentityGraph.tsx |
| Association scoring (compromised neighbor graph) | processing/risk_engine/ |

**Demo checkpoint:** "This service account started accessing 3 S3 buckets it's never touched at 3am. Isolation Forest scores it 94/100 anomalous. Blast radius: 2.4TB of prod data. Auto-suspended; here's the one-click rollback."

---

### Phase 3 — AI Agent Identity (Weeks 17–24)
**Goal:** First-class AI agent support — the product wedge and key differentiator

| Task | Component |
|------|-----------|
| Python agent registration SDK | sdk/python/ |
| JavaScript SDK | sdk/javascript/ |
| Ephemeral credential management for agent sessions | processing/identity_graph/ |
| Prompt hash monitoring (detect mid-session tampering) | ingestion/adapters/ai_agent.go |
| Tool capability allowlisting enforcement | enforcement/policies.py |
| Inter-agent trust certificates (JWT-based) | sdk/ + enforcement/ |
| Jailbreak/prompt injection classifier | ml/ |
| LSTM sequence model for agent tool-call patterns | ml/lstm_sequence.py |
| Unusual delegation chain detection in Neo4j | processing/identity_graph/ |

**Demo checkpoint:** "This LangChain agent's system prompt hash changed mid-session. It then called `list_s3_buckets` — an API not in its allowlist. Flagged at t+4s. Here's the full attack chain in the graph."

---

## Key Design Decisions

| Decision | Choice | Rationale | Trade-off |
|----------|--------|-----------|-----------|
| Graph DB for identity | Neo4j | Blast radius = 1 Cypher traversal query | Ops complexity vs Postgres |
| Per-identity ML models | Yes | Machine accounts have wildly different "normals" | Cold-start problem; more models |
| Push ingestion over polling | Push (EventBridge→Kafka) | Near-real-time threat detection | More infra to configure per customer |
| Graduated auto-remediation | Yes, with circuit breaker | Alert-only = ignored; full-auto = outage risk | Complex gate logic required |
| AI agent as first-class type | Yes | Competitors ignore this — it's the product wedge | SDK adoption adds friction |
| Explainability on every score | Required | Mid-market buyer needs to understand and trust decisions | Adds engineering overhead |

---

## Verification Plan

### Unit tests
- Risk scoring: given identity snapshot → verify weighted score calculation
- Circuit breaker: given (blast_radius, risk_score) pairs → verify correct action enum
- Normalizer: given raw CloudTrail JSON → verify normalized event schema

### Integration tests (Docker Compose — real datastores)
- End-to-end ingest: mock CloudTrail event → Identity node appears in Neo4j within 5s
- Behavior pipeline: 50 events → TimescaleDB rows + anomaly_score populated
- Remediation: trigger auto-suspend → RemediationLog entry written → rollback restores

### Manual demo scenarios
1. **Stale detection:** Service account silent for 90 days → staleness score spikes → alert fires
2. **Blast radius viz:** Add `s3:*` wildcard → graph expands showing 500 accessible buckets
3. **AI agent compromise:** Change prompt hash mid-session → ai_specific_score spikes → flagged in <10s
4. **Circuit breaker:** Tag identity `prod-critical` → trigger risk 90 → verify NO auto-action; human modal appears
5. **Rollback:** Execute suspend → one-click rollback → credentials restored in ≤5s
