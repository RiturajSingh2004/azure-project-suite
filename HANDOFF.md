# Workspace Handoff — `d:\azure-project-suite`

**Origin conversation:** [Planning, F1 local build & Azure MCP setup](conversation://7799dcc3-8b09-4ac7-861a-651d7b884684)  
**Last updated:** 2026-12-26

---

## What Is Already Completed & Verified

1. **Master Architecture (6 Free + 2 Paid):** [README.md](README.md)
   - Free track: `F1 az-llm-gateway`, `F2 az-sql-analyst`, `F3 az-rag-agent`, `F4 streamlab`, `F5 lakehouse-router-ds`, `F6 az-platform-iac`
   - Paid track: `P1 az-lakehouse-cloud`, `P2 az-mlops-router-gpu`
2. **Canonical Spine Contract:** [shared/schemas/gateway_event.py](shared/schemas/gateway_event.py) (`GatewayEvent` v1 with `ttft_ms`, `tpot_ms`, `prompt_sha256`, `cost_estimate_usd`, `safety_verdict`, `dataset_tag`).
3. **F1 (`az-llm-gateway`) Phase A Built & Tested:** [az-llm-gateway/plan.md](az-llm-gateway/plan.md)
   - `uv sync`, `uv run pytest -v` (**11 passed, 0 warnings**), `uv run ruff check . ../shared` (**All checks passed**).
4. **Azure CLI & MCP Control Plane Live & Verified:**
   - `azure-cli 2.94.1` + extensions `containerapp` (`1.3.0b6`) and `application-insights` installed and authenticated (`az login`).
   - Subscription pinned: `Azure subscription 1` (`fd001dfd-4d41-4c8f-8339-db0fe8e21bc0`, `Enabled`).
   - Region locked: **`eastus2`** (verified via `microsoft-learn` MCP + live `az` CLI SKU checks: full Content Safety `F0`, ACA Consumption, Key Vault, Azure SQL Free, Cosmos DB Free, AI Search Free).
   - \$5/mo budget alert created in Azure Portal.
   - Both **`azure`** (`@azure/mcp`, `--read-only`, `--mode namespace`) and **`microsoft-learn`** (`https://learn.microsoft.com/api/mcp`) are verified live.
5. **F1 Phase D — Free-Tier Foundations Provisioned & Verified via `azure` MCP:** [az-llm-gateway/scripts/setup_azure_free.ps1](az-llm-gateway/scripts/setup_azure_free.ps1)
   - Resource Group: `rg-azsuite-free` (`eastus2`)
   - Log Analytics: `law-azsuite-free` (`customerId: acdf8d43-eaff-49b4-8c78-3c0cfcfa9c51`, **`dailyQuotaGb: 0.1`**, 30-day retention)
   - Application Insights: `appi-azsuite-free` (`appId: 2aeaad9c-276f-4017-819a-e8de1051ceb3`, workspace-based)
   - User-Assigned Managed Identity: `uami-llm-gateway` (`clientId: b69d7aeb-10cc-4aaa-b124-e6cd662c1d84`, `principalId: 9b6542a5-a38d-4425-84d4-eab78d9cfe59`)
   - Key Vault: `kv-azsuite-rs04` (RBAC-only; `Key Vault Secrets User` → UAMI, `Key Vault Secrets Officer` → operator; secrets `appinsights-conn` and `gateway-api-key` seeded)
   - Azure AI Content Safety: `cs-azsuite-free` (`F0`, `https://cs-azsuite-free-rs04.cognitiveservices.azure.com/`, `Cognitive Services User` → UAMI)
   - Container Apps Environment: `cae-azsuite-free` (Consumption, `thankfulground-1dae4c90.eastus2.azurecontainerapps.io`, linked to `law-azsuite-free`)

---

## Exact Next Steps (Resume Here in `d:\azure-project-suite`)

1. **F1 Phase B — Containerize & Push to GHCR (Free):**
   - Build `az-llm-gateway/Dockerfile` from `d:\azure-project-suite`, verify locally, push `ghcr.io/riturajsingh2004/az-llm-gateway:v1` (either via local Docker Desktop or GitHub Actions).
2. **Seed `github-models-token` in Key Vault (optional if testing `github_models` right away):**
   - Run `az keyvault secret set --vault-name kv-azsuite-rs04 --name github-models-token --value "<PAT-with-models:read>"` directly in your terminal.
3. **F1 Phase E — Deploy Container App & Query Telemetry via `azure` MCP:**
   - Run `az-llm-gateway/scripts/deploy_aca.ps1 -Image ghcr.io/riturajsingh2004/az-llm-gateway:v1` (`minReplicas=0`, `maxReplicas=2`, Key Vault secret refs), smoke-test `/livez`, `/readyz`, `/v1/chat`, `/v1/chat/stream`, run KQL queries via `azure` MCP `monitor`, verify scale-to-zero, and record in `az-llm-gateway/docs/mcp-session-log.md`.
