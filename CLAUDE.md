# CLAUDE.md — AI Identity Risk Agent

Project working directory: `/Users/nekhabose/Downloads/Nekha-Projects/Cyber agent`

## Project Overview

**AI Identity Risk Agent** — An AI-native cybersecurity platform that continuously inventories, scores, and enforces least-privilege across all identity types. Key differentiator: AI agent identities (LangChain, AutoGen, CrewAI etc.) are treated as first-class security primitives.

**Target customer:** Mid-market companies (100–2,000 employees) on AWS + Okta.

## Architecture

```
backend/     FastAPI + SQLite + SQLAlchemy + NetworkX
frontend/    React 18 + TypeScript + Vite + Tailwind CSS
```

## Running the App

### Backend
```bash
cd backend
pip3 install -r requirements.txt   # first time only
python3 -m uvicorn app.main:app --reload --port 8000
```
- API base: http://localhost:8000
- Swagger docs: http://localhost:8000/docs
- Auto-seeds 138 mock identities on first run (SQLite file: `backend/identity_risk.db`)
- Includes 8 critical showcase identities (3 AI agents scoring 87.6, 5 service accounts scoring 81+)

### Frontend
```bash
cd frontend
npm install   # first time only
npm run dev
```
- UI: http://localhost:5173
- Proxies `/api` → `http://localhost:8000`

## Test Suite

```bash
cd backend
python3 -m pytest tests/ -v                    # all tests
python3 -m pytest tests/ -v --cov=app          # with coverage
python3 -m pytest tests/test_risk_scorer.py    # scorer only
python3 -m pytest tests/test_enforcement.py    # circuit breaker only
python3 -m pytest tests/test_identities.py     # API endpoints
python3 -m pytest tests/test_remediation.py    # remediation actions
```

Currently: **66 tests passing**.

## Backend Structure

```
backend/app/
├── config.py          # Pydantic settings — all thresholds/weights here
├── database.py        # SQLAlchemy engine + session factory
├── models/            # SQLAlchemy ORM models (Identity, Permission, BehaviorEvent, RemediationLog)
├── schemas/           # Pydantic v2 request/response schemas
├── routes/            # FastAPI routers (identities, risk, events, remediation)
├── services/
│   ├── risk_scorer.py     # Multi-factor risk scoring algorithm
│   ├── identity_service.py # Business logic + DB queries
│   ├── graph_service.py   # NetworkX identity graph + blast radius
│   └── enforcement.py     # Circuit breaker enforcement engine
└── utils/seeder.py    # Mock data generator (138 identities: 120 baseline + 18 showcase)
```

## Frontend Structure

```
frontend/src/
├── types/index.ts      # All TypeScript interfaces
├── services/api.ts     # Axios API client (identities, risk, events, remediation)
├── utils/risk.ts       # Shared color maps, formatters, cn()
├── components/
│   ├── ui/             # Badge, Button, Card, Input, Skeleton
│   ├── layout/         # Sidebar, Header, Layout
│   ├── dashboard/      # KPICard, RiskChart, AlertFeed, CriticalIdentities
│   └── identities/     # RiskRing (SVG), IdentityTable, FilterBar
└── pages/              # Dashboard, Identities, IdentityDetail, AIAgents, Alerts, Settings
```

## Key Design Decisions

| Decision | Choice | Reason |
|----------|--------|--------|
| Database | SQLite (dev) | Zero-dependency dev setup; upgrade path to Postgres |
| Identity graph | NetworkX (in-memory) | No Neo4j needed for MVP; rebuilt on startup |
| ML models | Rule-based scoring only | Phase 1 MVP; Phase 2 adds Isolation Forest |
| Risk score | Weighted 5-factor formula | Explainable, auditable, adjustable via config |
| Auto-remediation | Circuit breaker with blast-radius gate | Prevents false-positive outages |
| Test strategy | In-memory SQLite per test | Fast, isolated, no Docker needed |

## Risk Scoring Formula

```
total = 0.30 * permission + 0.30 * behavioral + 0.20 * staleness + 0.10 * association + 0.10 * ai_specific
```

All weights configurable in `backend/app/config.py`.

## Enforcement Circuit Breaker

```
Protected tags (prod-critical, manual-only) → alert only, never auto-act
blast_radius > 80                           → quarantine + human approval
risk > 85 AND blast_radius ≤ 50            → auto-suspend
risk > 70 AND blast_radius ≤ 30            → auto-reduce stale permissions
risk > 50                                  → alert only
```

All automated actions are logged to `remediation_log` and reversible via rollback.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/v1/identities | List + filter + paginate identities |
| GET | /api/v1/identities/{id} | Identity detail with permissions |
| POST | /api/v1/identities/{id}/refresh-score | Recompute risk score |
| GET | /api/v1/identities/{id}/graph | Blast radius graph data |
| GET | /api/v1/risk/dashboard | Dashboard stats |
| POST | /api/v1/risk/refresh-all | Batch rescore all identities |
| GET | /api/v1/events/{identity_id} | Behavior events for identity |
| GET | /api/v1/events/recent/all | Recent events across all identities |
| GET | /api/v1/remediation/{identity_id} | Remediation history |
| POST | /api/v1/remediation/{identity_id}/action | Apply action (suspend, etc.) |
| POST | /api/v1/remediation/rollback/{log_id} | Roll back action |

## UI Pages

| Route | Page | Description |
|-------|------|-------------|
| / | Dashboard | KPI cards, risk distribution chart, critical identities list |
| /identities | Identities | Filterable/sortable identity table with risk rings |
| /identities/:id | Identity Detail | Risk ring hero, score radar, permissions, behavior, remediation |
| /ai-agents | AI Agents | AI agent cards with monitoring status |
| /alerts | Alerts | Remediation action log |
| /settings | Settings | Integration status, threshold display, score weights |

## Common Dev Tasks

**Reset database and re-seed:**
```bash
cd backend && rm -f identity_risk.db && python3 -m uvicorn app.main:app --reload
```

**Add a new identity type:**
1. Add to `IdentityType` enum in `backend/app/models/identity.py`
2. Add type icon/label/color in `frontend/src/utils/risk.ts`
3. Add seed data in `backend/app/utils/seeder.py`

**Change risk scoring weights:**
Edit `backend/app/config.py` — weights are `weight_permission`, `weight_behavioral`, etc.

**Change enforcement thresholds:**
Edit `backend/app/config.py` — `auto_suspend_threshold`, `human_approval_blast_radius`, etc.

## Changelog

### v1.1.0 (2026-05-24)
- Fixed `GraphService.get_neighbors()`: was using `predecessors()` on identity nodes (always empty).
  Now finds neighbors via shared resource access (identities sharing the same critical resources).
  This enables the association scoring dimension to work correctly.
- Enhanced seeder: 138 identities (120 baseline + 5 shadow/compromised + 5 critical service accounts
  + 3 critical AI agents + 5 high-risk service accounts).
  Showcase identities use attack-pattern events (30 failures/24h from external IPs in unusual regions).
  Seeder now builds a local GraphService instance to compute real association scores during seeding.
- Added `ai_prompt_hash` field to `IdentityOut` Pydantic schema (was missing from list API response).
- Dashboard now shows 8 critical identities, 7 high, realistic risk distribution.

### v1.0.0 (2026-05-23)
- Initial MVP build
- Backend: FastAPI + SQLAlchemy + SQLite
- 5-factor risk scoring engine with explainability
- Circuit breaker enforcement (alert → reduce → quarantine → suspend)
- NetworkX identity graph + blast radius calculation
- 120 mock identities with permissions, behavior events, remediation logs
- 66 comprehensive tests (risk scorer, enforcement, identities, remediation)
- Frontend: React 18 + TypeScript + Tailwind CSS dark theme
- Pages: Dashboard, Identities, Identity Detail, AI Agents, Alerts, Settings
- Glassmorphism UI with animated risk rings (SVG), recharts visualizations
- Filter + pagination + sort on identity table
- Framer Motion animations throughout
