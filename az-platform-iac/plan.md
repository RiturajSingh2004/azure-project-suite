# Project F6: `az-platform-iac` — Bicep Platform IaC, GitHub OIDC (`what-if`), Azure Policy Guardrails, Drift Detection & Read-Only Ops Agent

**Track:** Free (`rg-azsuite-free`, **\$0**)  
**Roles targeted:** AI Systems Engineer · Cloud/Platform Engineer · AI Engineer  
**Primary objective:** Codify the entire **F1–F3 Free-Track cloud infrastructure** (`law-azsuite-free`, `appi-azsuite-free`, `uami-llm-gateway`, `kv-azsuite-rs04`, `cae-azsuite-free`, `sql-azsuite-cus-rs04`/`sqldb-azsuite-analyst`, `stazsuiters04`, `srch-azsuite-rs04`, `cosmos-azsuite-rs04`) in modular, lint-clean **Bicep**, validate it live via **`az deployment group what-if`** against `rg-azsuite-free`, automate PR `what-if` & weekly drift checks via **GitHub Actions OIDC (zero stored Azure secrets)**, define **Azure Policy** free-tier/security guardrails, ship a **Read-Only Platform Ops & Drift Compliance Agent**, and document JIT elevation in an **Entra PIM vs. OIDC Approval Gate ADR**.

---

## 1. Architecture & Zero-Secret Governance Model

1. **Modular Bicep (`infra/`):**
   - `infra/main.bicep` + `infra/parameters/free.bicepparam`
   - `infra/modules/observability.bicep`: Log Analytics (`dailyQuotaGb: 0.1`, 30d retention) + Workspace-based App Insights
   - `infra/modules/security_identity.bicep`: UAMI (`uami-llm-gateway`) + RBAC-only Key Vault (`kv-azsuite-rs04`) + least-privilege `Key Vault Secrets User` role assignment
   - `infra/modules/aca_environment.bicep`: Consumption Container Apps Environment (`cae-azsuite-free`)
   - `infra/modules/sql_free.bicep`: Always-Free Azure SQL Serverless (`centralus`, `useFreeLimit: true`, `freeLimitExhaustionBehavior: 'AutoPause'`, `autoPauseDelay: 60`)
   - `infra/modules/rag_free.bicep`: Blob Storage (`Standard_LRS`, TLS 1.2, `allowBlobPublicAccess: false`), Azure AI Search Free (`centralus`, `sku: free`), Cosmos DB NoSQL Free (`eastus2`, `enableFreeTier: true`, DiskANN + Full-Text)
   - `infra/policies/free_track_guardrails.bicep`: Custom Azure Policy definitions (Allowed Regions, Deny Public Blob, Audit Non-RBAC Key Vault, Enforce Free Search SKU)
2. **Dual-Identity GitHub OIDC CI/CD (`.github/workflows/f6-bicep-whatif-drift.yml` + `scripts/setup_github_oidc.ps1`):**
   - **CI Identity (Read-Only):** `Reader` + `Microsoft.Resources/deployments/whatIf/action` on `rg-azsuite-free` running `azure/bicep-deploy@v2` with `operation: whatIf` and `validation-level: providerNoRbac` on PRs & weekly `cron` drift checks.
   - **CD Identity (Approval-Gated):** Scoped solely to `rg-azsuite-free` behind GitHub Environment `free-track-prod` required reviewers (zero stored client secrets).
3. **Read-Only Ops & Drift Compliance Agent (`ops_agent/`):**
   - Strictly read-only allowlisted operations (mutation commands rejected by unit tests).
   - Evaluates **8 live Free-Track compliance controls** directly against `rg-azsuite-free` and writes `docs/live_ops_audit_report.md`.
4. **ADR (`docs/adr-001-entra-pim-vs-oidc-approval.md`):**
   - Explains why we avoid paid Entra ID P2 licenses (PIM) on the Free Track by pairing GitHub Environment required approvals + scoped OIDC federated credentials + time-bound RBAC scripts.
