# AI Identity Risk Agent

**An AI-native identity security platform that continuously discovers, scores, and auto-remediates risk across all human and machine identities — with AI agent identities as a first-class security primitive.**

[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com)
[![React 18](https://img.shields.io/badge/React-18-blue.svg)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.6-blue.svg)](https://typescriptlang.org)
[![Tests](https://img.shields.io/badge/tests-66%20passing-brightgreen.svg)](#testing)

---

## The Problem

Machine identities — service accounts, API keys, OAuth clients, and now **AI agents** — are multiplying faster than any security team can track. Existing IAM tools were built for humans. None of them understand AI agent behavior, blast radius, or behavioral baselines for automated identities.

**Key pain points:**
- 67% of permissions are never used — privilege creep is universal
- No tooling models AI agent identities (what is "normal" behavior for a LangChain agent?)
- Mid-market companies have no dedicated IAM security team
- Blast radius of a compromised service account is unknown until after an incident

---

## Solution

IdentityGuard provides:

| Capability | What it does |
|-----------|--------------|
| **Continuous Inventory** | Discovers all identities across AWS IAM + Okta (Phase 1) |
| **5-Factor Risk Scoring** | Permission blast radius · Behavioral anomaly · Staleness · Association · AI-specific |
| **Circuit Breaker Enforcement** | Safe auto-remediation with blast-radius gates and protected-tag overrides |
| **AI Agent Monitoring** | Prompt hash tracking · Tool allowlisting · Delegation chain detection |
| **One-Click Rollback** | Every automated action is logged and reversible |
| **Explainable Scores** | Every risk score has a human-readable reason |

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+

### 1. Backend

```bash
cd backend
pip3 install -r requirements.txt
python3 -m uvicorn app.main:app --reload --port 8000
```

The backend auto-seeds **120 realistic mock identities** (humans, service accounts, API keys, AI agents) with permissions, behavior events, and risk scores on first launch.

- **API:** http://localhost:8000
- **Swagger UI:** http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

- **App:** http://localhost:5173

---

## Features

### Dashboard
Real-time security posture overview:
- **KPI cards:** Total identities, At-risk count, AI agents, Pending actions
- **Risk distribution donut** with animated D3-style rings
- **Critical identities** list with blast radius indicators
- **Recent actions** feed

### Identity Management
- Filterable, sortable table of all 120+ identities
- Filter by: type, risk level, source, status
- Animated **risk rings** (SVG) showing per-identity scores at a glance
- Quick suspend/review actions inline

### Identity Detail
Full deep-dive per identity:
- **Risk ring hero** with animated SVG score display
- **Score breakdown radar chart** (5 factors)
- **Permission table** with staleness indicators
- **Behavior timeline** with anomaly scoring
- **Remediation history** with one-click rollback

### AI Agent Monitoring
- Dedicated AI agents view with framework details
- Prompt hash monitoring status (tamper detection)
- Tool allowlist enforcement tracking
- Session and delegation chain visibility

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     INGESTION LAYER                          │
│   AWS IAM/CloudTrail │ Okta │ Azure AD │ AI Agent SDKs       │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│                   PROCESSING LAYER                           │
│   Identity Graph (NetworkX) · Behavior Engine · Risk Scorer  │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│              POLICY ENFORCEMENT ENGINE                       │
│   Circuit Breaker → Blast Radius Gate → Graduated Response  │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│                   FastAPI REST API                           │
│          React + TypeScript + Tailwind Dashboard             │
└─────────────────────────────────────────────────────────────┘
```

### Tech Stack

| Layer | Technology |
|-------|-----------|
| API | Python 3.14 + FastAPI 0.115 |
| Database | SQLite + SQLAlchemy 2.0 |
| Identity graph | NetworkX (in-memory) |
| Validation | Pydantic v2 |
| Frontend | React 18 + TypeScript + Vite |
| Styling | Tailwind CSS v3 (dark glassmorphism) |
| Charts | Recharts (pie, radar, area charts) |
| Animations | Framer Motion |
| State | TanStack Query v5 |

---

## Risk Scoring

### Formula

```
total = 0.30 × permission_score
      + 0.30 × behavioral_score
      + 0.20 × staleness_score
      + 0.10 × association_score
      + 0.10 × ai_specific_score
```

### Risk Levels

| Level | Score | Action |
|-------|-------|--------|
| 🔴 Critical | ≥ 80 | Auto-suspend (if blast radius ≤ 50) |
| 🟠 High | 60–79 | Auto-reduce stale permissions |
| 🟡 Medium | 40–59 | Alert only |
| 🟢 Low | < 40 | Monitor |

### Score Factors

**Permission Score** (30%): Wildcard permissions, unused permissions (stale), sensitive resource access, blast radius volume.

**Behavioral Score** (30%): Auth failures in 24h, API call velocity spike vs. 30-day average, unusual region access, ML anomaly score.

**Staleness Score** (20%): Days inactive since last use, % unused permissions in 90-day window, credential age.

**Association Score** (10%): Connected to suspended/compromised identities in the graph.

**AI-Specific Score** (10%, AI agents only): Missing prompt hash, no tool allowlist, unknown framework.

---

## Enforcement Circuit Breaker

```
is tagged ['prod-critical', 'manual-only']?   → ALERT ONLY. Never auto-act.
blast_radius_score > 80?                       → Auto-quarantine + human approval required
risk_score > 85 AND blast_radius ≤ 50?        → Auto-suspend credentials
risk_score > 70 AND blast_radius ≤ 30?        → Auto-remove stale permissions only
risk_score > 50?                               → Alert + dashboard recommendation
```

Every automated action is:
1. Written to `remediation_log` before execution
2. Reversible via one-click rollback (≤ 5s restore)
3. Visible in Identity Detail → Remediation tab

---

## Testing

```bash
cd backend
python3 -m pytest tests/ -v          # 66 tests
python3 -m pytest tests/ --cov=app   # with coverage report
```

| Test File | Coverage |
|-----------|----------|
| `test_risk_scorer.py` | All 5 scoring dimensions, edge cases, formula accuracy |
| `test_enforcement.py` | Circuit breaker decision tree, all branches |
| `test_identities.py` | List/filter/sort/detail API endpoints |
| `test_remediation.py` | Apply action, rollback, history, validation |

---

## API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/identities` | GET | List + filter + paginate |
| `/api/v1/identities/{id}` | GET | Identity detail with permissions |
| `/api/v1/identities/{id}/refresh-score` | POST | Recompute risk score |
| `/api/v1/identities/{id}/graph` | GET | Blast radius graph data |
| `/api/v1/risk/dashboard` | GET | Dashboard statistics |
| `/api/v1/risk/refresh-all` | POST | Batch rescore all identities |
| `/api/v1/events/{identity_id}` | GET | Behavior events |
| `/api/v1/events/recent/all` | GET | Recent events across all |
| `/api/v1/remediation/{identity_id}` | GET | Remediation history |
| `/api/v1/remediation/{identity_id}/action` | POST | Apply action |
| `/api/v1/remediation/rollback/{log_id}` | POST | Roll back action |

---

## Configuration

Edit `backend/app/config.py` to adjust:

```python
# Risk weights (must sum to 1.0)
weight_permission = 0.30
weight_behavioral = 0.30
weight_staleness  = 0.20
weight_association = 0.10
weight_ai_specific = 0.10

# Enforcement thresholds
auto_suspend_threshold = 85.0
human_approval_blast_radius = 80.0
auto_reduce_permissions_threshold = 70.0
alert_only_threshold = 50.0

# Staleness thresholds (days)
staleness_critical_days = 90
credential_age_warning_days = 90
```

---

## Roadmap

### Phase 2 (Weeks 9–16)
- Azure AD + GCP ingestion adapters
- Isolation Forest per-identity anomaly models (scikit-learn)
- D3.js interactive blast radius graph
- Multi-cloud permission aggregation

### Phase 3 (Weeks 17–24)
- Python + JavaScript AI agent registration SDK
- Prompt injection detection via LLM classifier
- Inter-agent trust certificates (JWT)
- LSTM sequential anomaly models for agent tool-call patterns
- SOAR webhook integration (Splunk, Palo Alto)

---

## Market Context

> "Identity management was hard. AI made it harder." — Help Net Security, 2025

- **$201.9B** projected agentic AI spending in 2026
- **67%** of organizations already deploying agentic AI
- Only **~13 companies** focus on securing AI/LLM systems — < 5% of cybersecurity funding
- **4M+** global cybersecurity talent gap
- **60–150 days** average vulnerability patch lag

---

## License

MIT

---

*Built as a Phase 1 MVP demonstrating the core risk scoring, enforcement, and UI for the AI Identity Risk Agent platform.*
