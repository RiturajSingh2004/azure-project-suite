# Project F6 (`az-platform-iac`) — Azure MCP & Live Bicep Verification Log

**Date:** 2026-12-26  
**Resource Group:** `rg-azsuite-free` (`Azure subscription 1`, `fd001dfd-4d41-4c8f-8339-db0fe8e21bc0`)

---

## 1. MCP Discovery & Documentation Grounding
- **`microsoft-learn` MCP (`microsoft_docs_search`):** Verified 2026 GitHub Actions Bicep OIDC best practices — dual CI/CD identity separation (`azure/login@v3` + `azure/bicep-deploy@v2` with `operation: whatIf` and `validation-level: providerNoRbac` for read-only CI `Reader` identities).
- **`@azure/mcp` (`policy` → `policy_assignment_list` on `rg-azsuite-free`):** Discovered two live inherited management-group policies active on tenant `f6601def-9976-458d-a767-401f2e150063`:
  - `sys.mfa-delete`: *Microsoft Azure Multi Factor Authentication Enforcement for Resource Delete Actions*
  - `sys.blockwesteurope`: *Microsoft Azure region access restriction blocking West Europe region*

## 2. Live Bicep Build, Lint & ARM `what-if` Verification
- Installed `Bicep CLI v0.50.24`.
- `az bicep build` + `az bicep lint` on `infra/main.bicep` (5 modules) and `infra/policies/free_track_guardrails.bicep`: **0 errors, 0 warnings**.
- Executed live `az deployment group what-if --resource-group rg-azsuite-free --parameters infra/parameters/free.bicepparam`: returned **`status: Succeeded`**, **`error: null`**, and **0 destructive resource deletes** across all codified live Free-Track resources.

## 3. Live Read-Only Ops & Drift Compliance Audit
- Executed `uv run python -m ops_agent.auditor` (strictly allowlisted read-only CLI wrapper; mutation verbs hard-blocked and verified by 10/10 `pytest` unit tests).
- Verified **8/8 live Free-Track & Security controls PASS** in [live_ops_audit_report.md](live_ops_audit_report.md).
