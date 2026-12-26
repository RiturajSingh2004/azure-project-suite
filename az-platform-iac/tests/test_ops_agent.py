from __future__ import annotations

import pytest

from ops_agent.auditor import evaluate_free_track_snapshot, validate_readonly_az_args


@pytest.mark.parametrize(
    "bad_args",
    [
        ["group", "delete", "-n", "rg-azsuite-free"],
        ["keyvault", "secret", "set", "--vault-name", "kv-azsuite-rs04"],
        ["sql", "db", "create", "-g", "rg-azsuite-free"],
        ["search", "service", "update", "-n", "srch-azsuite-rs04"],
        ["role", "assignment", "create", "--role", "Owner"],
        ["deployment", "group", "create", "-g", "rg-azsuite-free"],
        ["keyvault", "purge", "-n", "kv-azsuite-rs04"],
        ["account", "clear"],
    ],
)
def test_readonly_guard_blocks_all_mutations_and_non_allowlisted_commands(bad_args: list[str]) -> None:
    with pytest.raises(PermissionError):
        validate_readonly_az_args(bad_args)


def test_readonly_guard_allows_verified_inspection_commands() -> None:
    validate_readonly_az_args(["resource", "list", "-g", "rg-azsuite-free"])
    validate_readonly_az_args(["keyvault", "show", "-g", "rg-azsuite-free", "-n", "kv-azsuite-rs04"])
    validate_readonly_az_args(["policy", "assignment", "list", "-g", "rg-azsuite-free"])


def test_compliance_evaluator_passes_compliant_free_track_and_catches_drift() -> None:
    compliant_snap = {
        "resources": [
            {"name": "law-azsuite-free", "type": "Microsoft.OperationalInsights/workspaces"},
            {"name": "kv-azsuite-rs04", "type": "Microsoft.KeyVault/vaults"},
        ],
        "law": {"name": "law-azsuite-free", "workspaceCapping": {"dailyQuotaGb": 0.1}},
        "keyvault": {"name": "kv-azsuite-rs04", "properties": {"enableRbacAuthorization": True}},
        "sql_db": {"name": "sqldb-azsuite-analyst", "useFreeLimit": True, "freeLimitExhaustionBehavior": "AutoPause"},
        "search": {"name": "srch-azsuite-rs04", "sku": {"name": "free"}},
        "cosmos": {"name": "cosmos-azsuite-rs04", "enableFreeTier": True},
        "cosmos_throughput_ru": 400,
        "storage": {"name": "stazsuiters04", "minimumTlsVersion": "TLS1_2", "allowBlobPublicAccess": False},
        "container_apps": [],
        "policies": [{"name": "sys.mfa-delete"}],
    }
    ok_report = evaluate_free_track_snapshot(compliant_snap)
    assert ok_report.failed == 0
    assert ok_report.passed == 8

    # Inject drift: paid ACR + Search Basic SKU + SQL BillOverages
    drifted_snap = {
        **compliant_snap,
        "resources": [*compliant_snap["resources"], {"name": "acrunplanned", "type": "Microsoft.ContainerRegistry/registries"}],
        "search": {"name": "srch-azsuite-rs04", "sku": {"name": "basic"}},
        "sql_db": {"name": "sqldb-azsuite-analyst", "useFreeLimit": True, "freeLimitExhaustionBehavior": "BillOverages"},
    }
    bad_report = evaluate_free_track_snapshot(drifted_snap)
    assert bad_report.failed == 3
    failed_ids = {c.control_id for c in bad_report.checks if c.status == "FAIL"}
    assert failed_ids == {"FREE-02", "FREE-03", "ISO-01"}
