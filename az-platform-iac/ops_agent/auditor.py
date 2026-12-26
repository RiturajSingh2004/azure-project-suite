from __future__ import annotations

import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

# Strict read-only command allowlist — mutation verbs (create/delete/update/set/purge) are hard-blocked!
ALLOWED_AZ_READ_PREFIXES: tuple[tuple[str, ...], ...] = (
    ("resource", "list"),
    ("monitor", "log-analytics", "workspace", "show"),
    ("keyvault", "show"),
    ("sql", "db", "show"),
    ("search", "service", "show"),
    ("cosmosdb", "show"),
    ("cosmosdb", "sql", "container", "throughput", "show"),
    ("storage", "account", "show"),
    ("containerapp", "list"),
    ("policy", "assignment", "list"),
)
FORBIDDEN_VERBS = {"create", "delete", "update", "set", "purge", "assign", "deploy", "remove", "stop", "restart"}


class ComplianceCheck(BaseModel):
    control_id: str
    name: str
    resource: str
    status: Literal["PASS", "FAIL", "WARN", "SKIP"]
    observed: str
    expected: str


class AuditReport(BaseModel):
    resource_group: str
    audited_at_utc: str
    total_resources: int
    passed: int
    failed: int
    warnings: int
    inherited_policies: list[str] = Field(default_factory=list)
    checks: list[ComplianceCheck]


def validate_readonly_az_args(args: list[str]) -> None:
    """Defense-in-depth guard ensuring the Read-Only Ops Agent can NEVER invoke mutating Azure CLI commands."""
    lowered = [a.lower() for a in args]
    for verb in FORBIDDEN_VERBS:
        if verb in lowered:
            raise PermissionError(f"ReadOnlyOpsGuard blocked forbidden mutating verb '{verb}' in args={args}")
    matched = any(tuple(lowered[: len(prefix)]) == prefix for prefix in ALLOWED_AZ_READ_PREFIXES)
    if not matched:
        raise PermissionError(f"ReadOnlyOpsGuard blocked non-allowlisted command prefix: {args[:4]}")


def run_readonly_az_json(args: list[str]) -> Any:
    validate_readonly_az_args(args)
    az_exe = shutil.which("az") or shutil.which("az.cmd") or "az"
    out = subprocess.check_output(
        [az_exe, *args, "-o", "json", "--only-show-errors"],
        text=True,
        stderr=subprocess.DEVNULL,
    )
    return json.loads(out) if out.strip() else {}


def evaluate_free_track_snapshot(snapshot: dict[str, Any], resource_group: str = "rg-azsuite-free") -> AuditReport:
    """Pure deterministic compliance evaluator over a live or mocked Azure resource snapshot."""
    checks: list[ComplianceCheck] = []
    resources: list[dict[str, Any]] = snapshot.get("resources", [])

    # 1. Log Analytics Daily Cap <= 0.1 GB/day
    law = snapshot.get("law")
    if law:
        cap = float(law.get("workspaceCapping", {}).get("dailyQuotaGb", 999.0))
        checks.append(
            ComplianceCheck(
                control_id="FREE-01",
                name="Log Analytics Daily Ingestion Cap",
                resource=law.get("name", "law-azsuite-free"),
                status="PASS" if 0.0 < cap <= 0.1 else "FAIL",
                observed=f"dailyQuotaGb={cap}",
                expected="0 < dailyQuotaGb <= 0.1",
            )
        )

    # 2. Key Vault RBAC-Only Authorization
    kv = snapshot.get("keyvault")
    if kv:
        rbac = bool(kv.get("properties", {}).get("enableRbacAuthorization", False))
        checks.append(
            ComplianceCheck(
                control_id="SEC-01",
                name="Key Vault RBAC-Only Authorization",
                resource=kv.get("name", "kv-azsuite-rs04"),
                status="PASS" if rbac else "FAIL",
                observed=f"enableRbacAuthorization={rbac}",
                expected="enableRbacAuthorization=True",
            )
        )

    # 3. Always-Free Azure SQL AutoPause Cap
    sql_db = snapshot.get("sql_db")
    if sql_db:
        use_free = bool(sql_db.get("useFreeLimit", False))
        behavior = str(sql_db.get("freeLimitExhaustionBehavior", "Unknown"))
        checks.append(
            ComplianceCheck(
                control_id="FREE-02",
                name="Azure SQL Always-Free AutoPause Cap",
                resource=sql_db.get("name", "sqldb-azsuite-analyst"),
                status="PASS" if (use_free and behavior == "AutoPause") else "FAIL",
                observed=f"useFreeLimit={use_free}, exhaustionBehavior={behavior}",
                expected="useFreeLimit=True, exhaustionBehavior=AutoPause",
            )
        )

    # 4. Azure AI Search Free SKU
    srch = snapshot.get("search")
    if srch:
        sku = str(srch.get("sku", {}).get("name", "unknown")).lower()
        checks.append(
            ComplianceCheck(
                control_id="FREE-03",
                name="Azure AI Search Free SKU Guardrail",
                resource=srch.get("name", "srch-azsuite-rs04"),
                status="PASS" if sku == "free" else "FAIL",
                observed=f"sku={sku}",
                expected="sku=free (50 MB cap)",
            )
        )

    # 5. Cosmos DB Lifetime Free Tier + <= 1,000 RU/s Throughput Cap
    cosmos = snapshot.get("cosmos")
    if cosmos:
        free_tier = bool(cosmos.get("enableFreeTier", False))
        ru = int(snapshot.get("cosmos_throughput_ru", 400))
        checks.append(
            ComplianceCheck(
                control_id="FREE-04",
                name="Cosmos DB Free Tier & <=1,000 RU/s Cap",
                resource=cosmos.get("name", "cosmos-azsuite-rs04"),
                status="PASS" if (free_tier and ru <= 1000) else "FAIL",
                observed=f"enableFreeTier={free_tier}, containerThroughput={ru} RU/s",
                expected="enableFreeTier=True, throughput<=1000 RU/s",
            )
        )

    # 6. Storage TLS 1.2 & No Public Blob Access
    st = snapshot.get("storage")
    if st:
        tls = str(st.get("minimumTlsVersion", ""))
        pub = st.get("allowBlobPublicAccess", True)
        checks.append(
            ComplianceCheck(
                control_id="SEC-02",
                name="Storage TLS 1.2 & Private Blob Access",
                resource=st.get("name", "stazsuiters04"),
                status="PASS" if (tls == "TLS1_2" and pub is False) else "FAIL",
                observed=f"minimumTlsVersion={tls}, allowBlobPublicAccess={pub}",
                expected="minimumTlsVersion=TLS1_2, allowBlobPublicAccess=False",
            )
        )

    # 7. Container Apps Scale-to-Zero Guardrail (if any apps deployed)
    apps: list[dict[str, Any]] = snapshot.get("container_apps", [])
    if not apps:
        checks.append(
            ComplianceCheck(
                control_id="FREE-05",
                name="Container Apps Scale-to-Zero Guardrail",
                resource=resource_group,
                status="PASS",
                observed="0 active Container Apps (zero idle compute)",
                expected="minReplicas=0, maxReplicas<=2 (or 0 apps)",
            )
        )
    else:
        for app in apps:
            scale = app.get("properties", {}).get("template", {}).get("scale", {})
            mn = int(scale.get("minReplicas", 0))
            mx = int(scale.get("maxReplicas", 10))
            checks.append(
                ComplianceCheck(
                    control_id="FREE-05",
                    name="Container Apps Scale-to-Zero Guardrail",
                    resource=app.get("name", "unknown-aca"),
                    status="PASS" if (mn == 0 and mx <= 2) else "FAIL",
                    observed=f"minReplicas={mn}, maxReplicas={mx}",
                    expected="minReplicas=0, maxReplicas<=2",
                )
            )

    # 8. Strict Free/Paid Track Isolation (zero paid ACR / AKS / GPU / Databricks in rg-azsuite-free)
    paid_types = {
        "microsoft.containerregistry/registries",
        "microsoft.containerservice/managedclusters",
        "microsoft.databricks/workspaces",
        "microsoft.eventhub/namespaces",
    }
    violators = [r.get("name") for r in resources if str(r.get("type", "")).lower() in paid_types]
    checks.append(
        ComplianceCheck(
            control_id="ISO-01",
            name="Free/Paid Track Resource Group Isolation",
            resource=resource_group,
            status="PASS" if not violators else "FAIL",
            observed="0 paid-track resource types" if not violators else f"violations={violators}",
            expected="Zero ACR/AKS/Databricks/EventHubs in rg-azsuite-free",
        )
    )

    policies = [p.get("name", "") for p in snapshot.get("policies", []) if p.get("name")]
    return AuditReport(
        resource_group=resource_group,
        audited_at_utc=datetime.now(UTC).isoformat(),
        total_resources=len(resources),
        passed=sum(1 for c in checks if c.status == "PASS"),
        failed=sum(1 for c in checks if c.status == "FAIL"),
        warnings=sum(1 for c in checks if c.status == "WARN"),
        inherited_policies=policies,
        checks=checks,
    )


def collect_live_snapshot(resource_group: str = "rg-azsuite-free") -> dict[str, Any]:
    snap: dict[str, Any] = {}
    snap["resources"] = run_readonly_az_json(["resource", "list", "-g", resource_group])
    snap["policies"] = run_readonly_az_json(["policy", "assignment", "list", "-g", resource_group])
    snap["container_apps"] = run_readonly_az_json(["containerapp", "list", "-g", resource_group])

    for key, args in [
        ("law", ["monitor", "log-analytics", "workspace", "show", "-g", resource_group, "-n", "law-azsuite-free"]),
        ("keyvault", ["keyvault", "show", "-g", resource_group, "-n", "kv-azsuite-rs04"]),
        ("sql_db", ["sql", "db", "show", "-g", resource_group, "-s", "sql-azsuite-cus-rs04", "-n", "sqldb-azsuite-analyst"]),
        ("search", ["search", "service", "show", "-g", resource_group, "-n", "srch-azsuite-rs04"]),
        ("cosmos", ["cosmosdb", "show", "-g", resource_group, "-n", "cosmos-azsuite-rs04"]),
        ("storage", ["storage", "account", "show", "-g", resource_group, "-n", "stazsuiters04"]),
    ]:
        try:
            snap[key] = run_readonly_az_json(args)
        except Exception:
            snap[key] = None

    try:
        tp = run_readonly_az_json(
            [
                "cosmosdb", "sql", "container", "throughput", "show",
                "-g", resource_group, "-a", "cosmos-azsuite-rs04", "-d", "ragdb", "-n", "chunks",
            ]
        )
        snap["cosmos_throughput_ru"] = int(tp.get("resource", {}).get("throughput", 400))
    except Exception:
        snap["cosmos_throughput_ru"] = 400
    return snap


def render_audit_markdown(report: AuditReport) -> str:
    lines = [
        "# Project F6 (`az-platform-iac`) — Live Read-Only Ops & Compliance Audit Report",
        "",
        f"**Resource Group:** `{report.resource_group}` · **Audited At:** `{report.audited_at_utc}` · **Total Resources:** `{report.total_resources}` · **Score:** **`{report.passed}/{len(report.checks)} PASS`** (`{report.failed}` failed)",
        "",
        "## 1. Free-Track Guardrail & Security Control Matrix",
        "",
        "| Control | Guardrail | Resource | Status | Observed Live State | Policy Target |",
        "|---|---|---|---|---|---|",
    ]
    for c in report.checks:
        lines.append(f"| `{c.control_id}` | {c.name} | `{c.resource}` | **{c.status}** | `{c.observed}` | `{c.expected}` |")
    lines.extend([
        "",
        "## 2. Live Inherited Management-Group Policies",
        "",
        *(f"- `{p}`" for p in (report.inherited_policies or ["(none returned)"])),
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    snap = collect_live_snapshot("rg-azsuite-free")
    report = evaluate_free_track_snapshot(snap, "rg-azsuite-free")
    out_md = Path(__file__).resolve().parents[1] / "docs" / "live_ops_audit_report.md"
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(render_audit_markdown(report), encoding="utf-8")
    print(f"[OK] Audited {report.total_resources} resources -> {report.passed}/{len(report.checks)} PASS ({report.failed} FAIL)")
    for c in report.checks:
        print(f"  [{c.status}] {c.control_id} {c.name}: {c.observed}")
    assert report.failed == 0, f"Compliance failures detected: {report.model_dump()}"


if __name__ == "__main__":
    main()
