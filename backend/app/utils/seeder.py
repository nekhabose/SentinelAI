"""
Realistic mock data generator for demonstration and testing.
Creates ~140 identities: 120 realistic baseline + 20 showcase high-risk.
"""
import random
import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import Identity, Permission, BehaviorEvent, RemediationLog
from app.models.identity import IdentityType, IdentitySource, IdentityStatus
from app.models.permission import PermissionEffect
from app.models.event import EventResult
from app.models.remediation import ActionType, TriggerSource

random.seed(42)

# ── Resource templates ────────────────────────────────────────────────────────
AWS_RESOURCES = [
    ("arn:aws:s3:::prod-customer-data", "s3:*", "critical"),
    ("arn:aws:s3:::prod-logs", "s3:GetObject", "medium"),
    ("arn:aws:s3:::staging-assets", "s3:PutObject", "low"),
    ("arn:aws:rds:us-east-1:123456789:db/prod-postgres", "rds:*", "critical"),
    ("arn:aws:secretsmanager:us-east-1:123456789:secret/prod-db-creds", "secretsmanager:GetSecretValue", "critical"),
    ("arn:aws:iam::123456789:role/AdminRole", "sts:AssumeRole", "critical"),
    ("arn:aws:ec2:us-east-1:123456789:instance/*", "ec2:*", "high"),
    ("arn:aws:lambda:us-east-1:123456789:function/*", "lambda:InvokeFunction", "high"),
    ("arn:aws:sqs:us-east-1:123456789:prod-queue", "sqs:SendMessage", "medium"),
    ("arn:aws:dynamodb:us-east-1:123456789:table/users", "dynamodb:*", "high"),
    ("arn:aws:kms:us-east-1:123456789:key/prod-key", "kms:Decrypt", "critical"),
    ("arn:aws:s3:::dev-assets", "s3:GetObject", "low"),
    ("arn:aws:cloudwatch:us-east-1::*", "cloudwatch:PutMetricData", "low"),
    ("arn:aws:sns:us-east-1:123456789:alerts", "sns:Publish", "medium"),
    ("arn:aws:eks:us-east-1:123456789:cluster/prod-cluster", "eks:*", "critical"),
]

# Resources used by showcase identities to create cross-identity associations
SHOWCASE_CRITICAL_RESOURCES = [
    ("arn:aws:s3:::prod-customer-data", "s3:*", "critical"),
    ("arn:aws:rds:us-east-1:123456789:db/prod-postgres", "rds:*", "critical"),
    ("arn:aws:secretsmanager:us-east-1:123456789:secret/prod-db-creds", "secretsmanager:*", "critical"),
    ("arn:aws:iam::123456789:role/AdminRole", "iam:*", "critical"),
    ("arn:aws:kms:us-east-1:123456789:key/prod-key", "kms:*", "critical"),
    ("arn:aws:eks:us-east-1:123456789:cluster/prod-cluster", "eks:*", "critical"),
    ("arn:aws:ec2:us-east-1:123456789:instance/*", "ec2:*", "high"),
    ("arn:aws:dynamodb:us-east-1:123456789:table/users", "dynamodb:*", "high"),
    ("arn:aws:lambda:us-east-1:123456789:function/*", "lambda:*", "high"),
    ("arn:aws:s3:::prod-logs", "s3:*", "high"),
]

OKTA_RESOURCES = [
    ("okta:app:slack", "app:access", "low"),
    ("okta:app:github", "app:access", "medium"),
    ("okta:app:aws-console", "app:access", "high"),
    ("okta:app:jira", "app:access", "low"),
    ("okta:group:engineers", "group:member", "medium"),
    ("okta:group:admins", "group:member", "critical"),
    ("okta:app:salesforce", "app:access", "high"),
]

ACTIONS = [
    "s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:*",
    "ec2:DescribeInstances", "ec2:StartInstances", "ec2:*",
    "iam:GetUser", "iam:CreateUser", "iam:AttachUserPolicy", "iam:*",
    "rds:DescribeDBInstances", "rds:*",
    "secretsmanager:GetSecretValue",
    "lambda:InvokeFunction", "lambda:*",
    "kms:Decrypt", "kms:GenerateDataKey",
    "dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:*",
    "sts:AssumeRole",
]

REGIONS = ["us-east-1", "us-west-2", "eu-west-1", "ap-southeast-1", "ap-east-1"]
UNUSUAL_REGIONS = ["ap-east-1", "me-south-1", "af-south-1"]
IPS = [f"10.0.{i}.{j}" for i in range(1, 5) for j in range(1, 50)]
EXTERNAL_IPS = ["203.0.113.1", "198.51.100.5", "185.220.101.1", "45.33.32.156", "91.108.56.129"]

AI_FRAMEWORKS = ["langchain", "autogen", "crewai", "openai", "custom"]
AI_TOOLS = [
    ["search_kb", "create_ticket"],
    ["send_email", "query_db", "read_docs"],
    ["web_search", "code_execute", "file_read"],
    ["api_call", "data_transform"],
    ["list_users", "create_report", "send_slack"],
]

SERVICE_NAMES = [
    "data-pipeline-svc", "auth-service", "payment-processor", "notification-svc",
    "analytics-worker", "ml-training-job", "backup-agent", "monitoring-probe",
    "deployment-bot", "report-generator", "cache-warmer", "event-consumer",
    "image-resizer", "webhook-handler", "session-cleaner", "audit-exporter",
    "compliance-scanner", "secret-rotator", "cert-manager", "log-archiver",
]

HUMAN_FIRST = ["alice", "bob", "carol", "david", "eve", "frank", "grace", "henry",
               "iris", "jack", "kate", "liam", "mia", "noah", "olivia", "peter",
               "quinn", "rachel", "sam", "tara", "uma", "victor", "wendy", "xavier"]
HUMAN_LAST = ["smith", "jones", "garcia", "chen", "patel", "kim", "miller", "wilson",
              "moore", "taylor", "anderson", "thomas", "jackson", "white", "harris"]


def _rand_date(days_back_max: int, days_back_min: int = 0) -> datetime:
    offset = random.randint(days_back_min, days_back_max)
    return datetime.utcnow() - timedelta(days=offset)


def _rand_recent_date(hours_back: int = 48) -> datetime:
    offset = random.randint(0, hours_back * 3600)
    return datetime.utcnow() - timedelta(seconds=offset)


# ── Baseline identity builders ────────────────────────────────────────────────

def _make_human(idx: int) -> dict:
    first = HUMAN_FIRST[idx % len(HUMAN_FIRST)]
    last = HUMAN_LAST[idx % len(HUMAN_LAST)]
    source = random.choice([IdentitySource.okta, IdentitySource.azure_ad])
    last_active = _rand_date(120, 0) if random.random() > 0.15 else None
    tags = []
    if random.random() < 0.05:
        tags.append("prod-critical")
    return {
        "id": str(uuid.uuid4()),
        "name": f"{first}.{last}@acme.com",
        "display_name": f"{first.capitalize()} {last.capitalize()}",
        "type": IdentityType.human,
        "source": source,
        "external_id": f"user_{uuid.uuid4().hex[:8]}",
        "status": IdentityStatus.active,
        "tags": tags,
        "last_active_at": last_active,
        "created_at": _rand_date(730, 180),
    }


def _make_service_account(idx: int) -> dict:
    name = SERVICE_NAMES[idx % len(SERVICE_NAMES)]
    env = random.choice(["prod", "staging", "dev"])
    source = random.choice([IdentitySource.aws_iam, IdentitySource.gcp_iam])
    last_active = _rand_date(200, 0) if random.random() > 0.2 else None
    tags = []
    if "prod" in env and random.random() < 0.3:
        tags.append("prod-critical")
    return {
        "id": str(uuid.uuid4()),
        "name": f"{name}-{env}",
        "display_name": f"{name} ({env})",
        "type": IdentityType.service_account,
        "source": source,
        "external_id": f"svc_{uuid.uuid4().hex[:8]}",
        "status": IdentityStatus.active,
        "tags": tags,
        "last_active_at": last_active,
        "created_at": _rand_date(500, 30),
    }


def _make_api_key(idx: int) -> dict:
    purpose = random.choice(["monitoring", "ci-cd", "reporting", "integration", "backup"])
    source = random.choice([IdentitySource.aws_iam, IdentitySource.github, IdentitySource.custom])
    last_active = _rand_date(180, 0) if random.random() > 0.3 else None
    return {
        "id": str(uuid.uuid4()),
        "name": f"api-key-{purpose}-{idx:03d}",
        "display_name": f"API Key: {purpose.replace('-', ' ').title()}",
        "type": IdentityType.api_key,
        "source": source,
        "external_id": f"AKIA{uuid.uuid4().hex[:16].upper()}",
        "status": IdentityStatus.active,
        "tags": [],
        "last_active_at": last_active,
        "created_at": _rand_date(400, 7),
    }


def _make_ai_agent(idx: int) -> dict:
    names = [
        "customer-support-agent", "code-review-bot", "data-analyst-agent",
        "onboarding-assistant", "incident-responder-agent", "report-generator-bot",
        "security-scanner-agent", "deployment-assistant",
    ]
    name = names[idx % len(names)]
    framework = random.choice(AI_FRAMEWORKS)
    has_monitoring = random.random() > 0.4
    tools = random.choice(AI_TOOLS) if random.random() > 0.3 else None
    return {
        "id": str(uuid.uuid4()),
        "name": f"{name}-v{random.randint(1, 3)}",
        "display_name": name.replace("-", " ").title(),
        "type": IdentityType.ai_agent,
        "source": IdentitySource.custom,
        "external_id": f"agent_{uuid.uuid4().hex[:8]}",
        "status": IdentityStatus.active,
        "tags": ["ai-agent"],
        "last_active_at": _rand_date(30, 0) if random.random() > 0.1 else None,
        "created_at": _rand_date(120, 7),
        "ai_framework": framework,
        "ai_allowed_tools": tools,
        "ai_prompt_hash": uuid.uuid4().hex if has_monitoring else None,
        "ai_token_budget": random.choice([10_000, 50_000, 100_000]) if has_monitoring else None,
    }


def _make_oauth_client(idx: int) -> dict:
    apps = ["github-oauth", "google-workspace", "slack-integration", "zoom-connector", "salesforce-sync"]
    name = apps[idx % len(apps)]
    return {
        "id": str(uuid.uuid4()),
        "name": f"{name}-{idx:03d}",
        "display_name": name.replace("-", " ").title(),
        "type": IdentityType.oauth_client,
        "source": IdentitySource.okta,
        "external_id": f"0oa{uuid.uuid4().hex[:10]}",
        "status": IdentityStatus.active,
        "tags": [],
        "last_active_at": _rand_date(60, 0),
        "created_at": _rand_date(365, 30),
    }


# ── Showcase identity builders (high-risk demo data) ─────────────────────────

def _make_shadow_account(idx: int) -> dict:
    """Suspended/revoked account — counts as 'compromised neighbor' for association scoring."""
    names = [
        "legacy-exfil-svc", "deprecated-admin-bot", "old-pipeline-svc",
        "archived-sync-agent", "decommissioned-crawler",
    ]
    return {
        "id": str(uuid.uuid4()),
        "name": f"{names[idx]}-compromised",
        "display_name": f"{names[idx].replace('-', ' ').title()} (Compromised)",
        "type": IdentityType.service_account,
        "source": IdentitySource.aws_iam,
        "external_id": f"svc_{uuid.uuid4().hex[:8]}",
        "status": IdentityStatus.suspended,  # Suspended = counts as compromised
        "tags": [],
        "last_active_at": _rand_date(60, 30),
        "created_at": datetime.utcnow() - timedelta(days=random.randint(500, 800)),
    }


def _make_showcase_critical_svc(idx: int) -> dict:
    """Service account with many wildcard permissions on critical resources + recent attack pattern."""
    names = [
        ("shadow-data-exporter", "Shadow Data Exporter"),
        ("ghost-credential-broker", "Ghost Credential Broker"),
        ("rogue-iam-provisioner", "Rogue IAM Provisioner"),
        ("phantom-db-accessor", "Phantom DB Accessor"),
        ("stealth-config-manager", "Stealth Config Manager"),
    ]
    name, display = names[idx]
    return {
        "id": str(uuid.uuid4()),
        "name": f"{name}-prod",
        "display_name": f"{display} [CRITICAL]",
        "type": IdentityType.service_account,
        "source": IdentitySource.aws_iam,
        "external_id": f"svc_{uuid.uuid4().hex[:8]}",
        "status": IdentityStatus.active,
        "tags": [],
        "last_active_at": datetime.utcnow() - timedelta(days=random.randint(250, 400)),
        "created_at": datetime.utcnow() - timedelta(days=random.randint(650, 800)),
    }


def _make_showcase_critical_agent(idx: int) -> dict:
    """AI agent with zero monitoring — completely uncontrolled."""
    names = [
        ("lateral-movement-agent", "Lateral Movement Agent"),
        ("ghost-pipeline-agent", "Ghost Pipeline Agent"),
        ("shadow-data-agent", "Shadow Data Agent"),
    ]
    name, display = names[idx]
    return {
        "id": str(uuid.uuid4()),
        "name": f"{name}-v{idx + 1}",
        "display_name": f"{display} [CRITICAL]",
        "type": IdentityType.ai_agent,
        "source": IdentitySource.custom,
        "external_id": f"agent_{uuid.uuid4().hex[:8]}",
        "status": IdentityStatus.active,
        "tags": ["ai-agent"],
        "last_active_at": datetime.utcnow() - timedelta(days=random.randint(180, 350)),
        "created_at": datetime.utcnow() - timedelta(days=random.randint(600, 720)),
        "ai_framework": None,       # unknown framework → +15
        "ai_allowed_tools": None,   # no allowlist → +25
        "ai_prompt_hash": None,     # no monitoring → +30
        "ai_token_budget": None,
    }


def _make_showcase_high_svc(idx: int) -> dict:
    """Service account with elevated permissions and recent suspicious activity."""
    names = [
        ("overprivileged-reporter", "Overprivileged Reporter"),
        ("stale-etl-worker", "Stale ETL Worker"),
        ("forgotten-backup-svc", "Forgotten Backup Service"),
        ("unmonitored-sync-bot", "Unmonitored Sync Bot"),
        ("leaked-api-consumer", "Leaked API Consumer"),
    ]
    name, display = names[idx]
    return {
        "id": str(uuid.uuid4()),
        "name": f"{name}-prod",
        "display_name": f"{display} [HIGH]",
        "type": IdentityType.service_account,
        "source": random.choice([IdentitySource.aws_iam, IdentitySource.gcp_iam]),
        "external_id": f"svc_{uuid.uuid4().hex[:8]}",
        "status": IdentityStatus.active,
        "tags": [],
        "last_active_at": datetime.utcnow() - timedelta(days=random.randint(100, 200)),
        "created_at": datetime.utcnow() - timedelta(days=random.randint(400, 600)),
    }


# ── Permission builders ───────────────────────────────────────────────────────

def _make_permissions(identity_id: str, identity_type: IdentityType, count: int) -> list[dict]:
    perms = []
    resources = AWS_RESOURCES if identity_type != IdentityType.oauth_client else OKTA_RESOURCES
    chosen = random.sample(resources, min(count, len(resources)))
    for resource, action, sensitivity in chosen:
        last_used = _rand_date(120, 0) if random.random() > 0.35 else None
        is_stale = last_used is None or (datetime.utcnow() - last_used).days > 90
        use_count = random.randint(0, 500) if not is_stale else random.randint(0, 5)
        is_wildcard = "*" in action or action.endswith(":*")
        perms.append({
            "id": str(uuid.uuid4()),
            "identity_id": identity_id,
            "resource": resource,
            "action": action,
            "effect": PermissionEffect.allow,
            "resource_type": resource.split(":")[2] if ":" in resource else "custom",
            "sensitivity": sensitivity,
            "granted_at": _rand_date(365, 30),
            "granted_by": "terraform@ci",
            "last_used_at": last_used,
            "use_count_90d": use_count,
            "is_stale": is_stale,
            "is_wildcard": is_wildcard,
        })
    return perms


def _make_showcase_permissions(identity_id: str, resources: list[tuple]) -> list[dict]:
    """All-wildcard all-stale critical permissions for showcase high-risk identities."""
    perms = []
    old_date = datetime.utcnow() - timedelta(days=random.randint(300, 600))
    for resource, action, sensitivity in resources:
        # Force wildcard in the action
        wildcard_action = action if "*" in action else action.split(":")[0] + ":*"
        perms.append({
            "id": str(uuid.uuid4()),
            "identity_id": identity_id,
            "resource": resource,
            "action": wildcard_action,
            "effect": PermissionEffect.allow,
            "resource_type": resource.split(":")[2] if ":" in resource else "custom",
            "sensitivity": sensitivity,
            "granted_at": old_date - timedelta(days=random.randint(0, 100)),
            "granted_by": "unknown@legacy-ci",
            "last_used_at": None,  # Never used — maximizes staleness
            "use_count_90d": 0,
            "is_stale": True,
            "is_wildcard": True,
        })
    return perms


# ── Event builders ────────────────────────────────────────────────────────────

def _make_events(identity_id: str, count: int) -> list[dict]:
    events = []
    event_types = ["api_call", "login", "resource_access", "permission_change", "auth_failure"]
    for _ in range(count):
        is_failure = random.random() < 0.1
        result = random.choice([EventResult.failure, EventResult.denied]) if is_failure else EventResult.success
        is_external = random.random() < 0.05
        source_ip = random.choice(EXTERNAL_IPS) if is_external else random.choice(IPS)
        anomaly = random.uniform(0.7, 1.0) if is_external and is_failure else random.uniform(0.0, 0.3)
        region = random.choice(REGIONS)
        events.append({
            "id": str(uuid.uuid4()),
            "identity_id": identity_id,
            "timestamp": _rand_recent_date(hours_back=24 * 30),
            "event_type": random.choice(event_types),
            "action": random.choice(ACTIONS),
            "resource": random.choice([r[0] for r in AWS_RESOURCES]),
            "result": result,
            "source_ip": source_ip,
            "cloud_provider": random.choice(["aws", "gcp", "azure"]),
            "region": region,
            "anomaly_score": round(anomaly, 3),
            "context": {"user_agent": "aws-cli/2.x", "request_id": uuid.uuid4().hex},
        })
    return events


def _make_attack_events(identity_id: str, failure_count: int = 30) -> list[dict]:
    """High-frequency failures from external IPs in unusual regions — drives behavioral_score high."""
    now = datetime.utcnow()
    events = []

    # Dense failures in last 24 hours from external IPs
    for _ in range(failure_count):
        events.append({
            "id": str(uuid.uuid4()),
            "identity_id": identity_id,
            "timestamp": now - timedelta(seconds=random.randint(60, 82800)),  # within 24h
            "event_type": "auth_failure",
            "action": random.choice(["iam:*", "s3:*", "kms:Decrypt", "secretsmanager:GetSecretValue"]),
            "resource": random.choice([r[0] for r in SHOWCASE_CRITICAL_RESOURCES[:6]]),
            "result": random.choice([EventResult.failure, EventResult.denied]),
            "source_ip": random.choice(EXTERNAL_IPS),
            "cloud_provider": "aws",
            "region": random.choice(UNUSUAL_REGIONS),
            "anomaly_score": round(random.uniform(0.82, 0.99), 3),
            "context": {"user_agent": "python-requests/2.28", "request_id": uuid.uuid4().hex},
        })

    # 2 older normal events to establish a (low) baseline for velocity spike calc
    for _ in range(2):
        events.append({
            "id": str(uuid.uuid4()),
            "identity_id": identity_id,
            "timestamp": now - timedelta(days=random.randint(3, 7)),
            "event_type": "api_call",
            "action": "s3:GetObject",
            "resource": AWS_RESOURCES[1][0],
            "result": EventResult.success,
            "source_ip": random.choice(IPS),
            "cloud_provider": "aws",
            "region": "us-east-1",
            "anomaly_score": round(random.uniform(0.05, 0.15), 3),
            "context": {},
        })
    return events


def _make_high_risk_events(identity_id: str) -> list[dict]:
    """Moderate attack pattern — fewer failures, still suspicious. Drives HIGH risk."""
    now = datetime.utcnow()
    events = []
    for _ in range(15):
        events.append({
            "id": str(uuid.uuid4()),
            "identity_id": identity_id,
            "timestamp": now - timedelta(seconds=random.randint(60, 82800)),
            "event_type": "auth_failure",
            "action": random.choice(["iam:GetUser", "s3:GetObject", "rds:DescribeDBInstances"]),
            "resource": random.choice([r[0] for r in AWS_RESOURCES[:8]]),
            "result": EventResult.failure,
            "source_ip": random.choice(EXTERNAL_IPS[:3]),
            "cloud_provider": "aws",
            "region": random.choice(UNUSUAL_REGIONS[:2]),
            "anomaly_score": round(random.uniform(0.65, 0.88), 3),
            "context": {},
        })
    for _ in range(5):
        events.append({
            "id": str(uuid.uuid4()),
            "identity_id": identity_id,
            "timestamp": now - timedelta(days=random.randint(2, 6)),
            "event_type": "api_call",
            "action": "s3:GetObject",
            "resource": AWS_RESOURCES[1][0],
            "result": EventResult.success,
            "source_ip": random.choice(IPS),
            "cloud_provider": "aws",
            "region": "us-east-1",
            "anomaly_score": round(random.uniform(0.05, 0.2), 3),
            "context": {},
        })
    return events


def _make_remediation(identity_id: str, risk_score: float) -> list[dict]:
    if risk_score < 50:
        return []
    count = random.randint(1, 3)
    actions = [ActionType.alert, ActionType.reduce_permissions, ActionType.suspend]
    logs = []
    for i in range(count):
        action = actions[min(i, len(actions) - 1)]
        triggered_at = _rand_date(30, 0)
        rolled_back = action != ActionType.suspend and random.random() < 0.3
        logs.append({
            "id": str(uuid.uuid4()),
            "identity_id": identity_id,
            "action_type": action,
            "triggered_by": TriggerSource.auto if risk_score > 70 else TriggerSource.human,
            "triggered_at": triggered_at,
            "triggered_by_user": "system" if risk_score > 70 else "admin@acme.com",
            "risk_score_at": risk_score + random.uniform(-10, 5),
            "blast_radius_at": random.uniform(10, 80),
            "notes": "Auto-remediation triggered by risk threshold" if risk_score > 70 else None,
            "rolled_back": rolled_back,
            "rolled_back_at": triggered_at + timedelta(hours=2) if rolled_back else None,
            "rolled_back_by": "admin@acme.com" if rolled_back else None,
        })
    return logs


# ── Main seeder ───────────────────────────────────────────────────────────────

def seed_database(db: Session, force: bool = False) -> None:
    """Seed the database with realistic mock data including high-risk showcase identities."""
    existing = db.query(Identity).count()
    if existing > 0 and not force:
        return

    if force:
        db.query(RemediationLog).delete()
        db.query(BehaviorEvent).delete()
        db.query(Permission).delete()
        db.query(Identity).delete()
        db.commit()

    all_identities: list[Identity] = []

    # ── Baseline identities (120) ─────────────────────────────────────────────
    baseline_specs = (
        [_make_human(i) for i in range(50)]
        + [_make_service_account(i) for i in range(35)]
        + [_make_api_key(i) for i in range(20)]
        + [_make_ai_agent(i) for i in range(10)]
        + [_make_oauth_client(i) for i in range(5)]
    )

    for spec in baseline_specs:
        identity = Identity(**{k: v for k, v in spec.items()
                               if k not in ("ai_framework", "ai_allowed_tools", "ai_prompt_hash", "ai_token_budget")})
        if spec.get("ai_framework") is not None or "ai_framework" in spec:
            identity.ai_framework = spec.get("ai_framework")
            identity.ai_allowed_tools = spec.get("ai_allowed_tools")
            identity.ai_prompt_hash = spec.get("ai_prompt_hash")
            identity.ai_token_budget = spec.get("ai_token_budget")
        db.add(identity)
        all_identities.append(identity)

    # ── Showcase: 5 shadow/compromised accounts (suspended) ──────────────────
    shadow_specs = [_make_shadow_account(i) for i in range(5)]
    shadow_identities: list[Identity] = []
    for spec in shadow_specs:
        identity = Identity(**spec)
        db.add(identity)
        all_identities.append(identity)
        shadow_identities.append(identity)

    # ── Showcase: 5 critical service accounts ────────────────────────────────
    critical_svc_specs = [_make_showcase_critical_svc(i) for i in range(5)]
    critical_svc_identities: list[Identity] = []
    for spec in critical_svc_specs:
        identity = Identity(**spec)
        db.add(identity)
        all_identities.append(identity)
        critical_svc_identities.append(identity)

    # ── Showcase: 3 critical AI agents ───────────────────────────────────────
    critical_ai_specs = [_make_showcase_critical_agent(i) for i in range(3)]
    critical_ai_identities: list[Identity] = []
    for spec in critical_ai_specs:
        identity = Identity(**{k: v for k, v in spec.items()
                               if k not in ("ai_framework", "ai_allowed_tools", "ai_prompt_hash", "ai_token_budget")})
        identity.ai_framework = spec.get("ai_framework")
        identity.ai_allowed_tools = spec.get("ai_allowed_tools")
        identity.ai_prompt_hash = spec.get("ai_prompt_hash")
        identity.ai_token_budget = spec.get("ai_token_budget")
        db.add(identity)
        all_identities.append(identity)
        critical_ai_identities.append(identity)

    # ── Showcase: 5 high-risk service accounts ───────────────────────────────
    high_svc_specs = [_make_showcase_high_svc(i) for i in range(5)]
    high_svc_identities: list[Identity] = []
    for spec in high_svc_specs:
        identity = Identity(**spec)
        db.add(identity)
        all_identities.append(identity)
        high_svc_identities.append(identity)

    db.flush()

    # ── Add permissions ───────────────────────────────────────────────────────
    perm_counts = {
        IdentityType.human: (2, 8),
        IdentityType.service_account: (3, 12),
        IdentityType.api_key: (1, 5),
        IdentityType.ai_agent: (2, 6),
        IdentityType.oauth_client: (1, 4),
        IdentityType.bot: (1, 3),
    }
    event_counts = {
        IdentityType.human: (20, 80),
        IdentityType.service_account: (30, 150),
        IdentityType.api_key: (5, 50),
        IdentityType.ai_agent: (10, 60),
        IdentityType.oauth_client: (5, 30),
        IdentityType.bot: (5, 20),
    }

    # Baseline identities: random permissions + events
    for identity in all_identities[:120]:
        min_p, max_p = perm_counts.get(identity.type, (2, 6))
        n_perms = random.randint(min_p, max_p)
        for p in _make_permissions(identity.id, identity.type, n_perms):
            db.add(Permission(**p))

        min_e, max_e = event_counts.get(identity.type, (10, 50))
        n_events = random.randint(min_e, max_e)
        for e in _make_events(identity.id, n_events):
            db.add(BehaviorEvent(**e))

    # Shadow (compromised) accounts: share SHOWCASE_CRITICAL_RESOURCES, random events
    for identity in shadow_identities:
        for p in _make_showcase_permissions(identity.id, SHOWCASE_CRITICAL_RESOURCES):
            db.add(Permission(**p))
        for e in _make_events(identity.id, 20):
            db.add(BehaviorEvent(**e))

    # Critical service accounts: max-risk permissions + attack events
    for identity in critical_svc_identities:
        for p in _make_showcase_permissions(identity.id, SHOWCASE_CRITICAL_RESOURCES):
            db.add(Permission(**p))
        for e in _make_attack_events(identity.id, failure_count=30):
            db.add(BehaviorEvent(**e))

    # Critical AI agents: max-risk permissions + attack events
    for identity in critical_ai_identities:
        for p in _make_showcase_permissions(identity.id, SHOWCASE_CRITICAL_RESOURCES[:8]):
            db.add(Permission(**p))
        for e in _make_attack_events(identity.id, failure_count=25):
            db.add(BehaviorEvent(**e))

    # High-risk service accounts: fewer wildcards, moderate attack events
    for identity in high_svc_identities:
        for p in _make_showcase_permissions(identity.id, SHOWCASE_CRITICAL_RESOURCES[:6]):
            db.add(Permission(**p))
        for e in _make_high_risk_events(identity.id):
            db.add(BehaviorEvent(**e))

    db.flush()

    # ── Score all identities using graph-computed association neighbors ────────
    from app.services.risk_scorer import RiskScorer
    from app.services.graph_service import GraphService

    scorer = RiskScorer()

    # Build a local graph to compute association scores
    local_graph = GraphService()
    local_graph.rebuild(all_identities)
    compromised_ids = {i.id for i in all_identities if i.status == IdentityStatus.suspended}

    now = datetime.utcnow()
    for identity in all_identities:
        recent_events = [
            e for e in identity.events
            if (now - e.timestamp).days < 30
        ]
        compromised_neighbors = local_graph.get_compromised_neighbor_count(
            identity.id, compromised_ids
        )
        result = scorer.score(
            identity=identity,
            permissions=list(identity.permissions),
            recent_events=recent_events,
            compromised_neighbors=compromised_neighbors,
        )
        identity.risk_score = result.total_score
        identity.permission_score = result.permission_score
        identity.behavioral_score = result.behavioral_score
        identity.staleness_score = result.staleness_score
        identity.association_score = result.association_score
        identity.ai_specific_score = result.ai_specific_score
        identity.risk_explanation = result.explanation
        identity.score_updated_at = datetime.utcnow()

        for r in _make_remediation(identity.id, identity.risk_score):
            db.add(RemediationLog(**r))

    db.commit()
    print(f"[Seeder] Created {len(all_identities)} identities with permissions, events, and scores.")
    print(f"[Seeder] Compromised IDs used for association scoring: {len(compromised_ids)}")
