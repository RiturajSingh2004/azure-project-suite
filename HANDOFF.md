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
5. **F1 (`az-llm-gateway`) Phases B, D, & E COMPLETE & Verified Live via `azure` MCP:**
   - **GitHub Repo & CI/GHCR:** https://github.com/RiturajSingh2004/azure-project-suite (`.github/workflows/f1-build-push.yml` runs `ruff`, `pytest` **12 passed**, Docker build, container smoke test, and publishes public `ghcr.io/riturajsingh2004/az-llm-gateway:v1`, `:latest`, `:sha-9993ba7`).
   - **Azure Foundations (`rg-azsuite-free`, `eastus2`):** [az-llm-gateway/scripts/setup_azure_free.ps1](az-llm-gateway/scripts/setup_azure_free.ps1)
     - Log Analytics: `law-azsuite-free` (`customerId: acdf8d43-eaff-49b4-8c78-3c0cfcfa9c51`, **`dailyQuotaGb: 0.1`**, 30-day retention)
     - Application Insights: `appi-azsuite-free` (`appId: 2aeaad9c-276f-4017-819a-e8de1051ceb3`, workspace-based)
     - User-Assigned Managed Identity: `uami-llm-gateway` (`clientId: b69d7aeb-10cc-4aaa-b124-e6cd662c1d84`, `principalId: 9b6542a5-a38d-4425-84d4-eab78d9cfe59`)
     - Key Vault: `kv-azsuite-rs04` (RBAC-only; `Key Vault Secrets User` → UAMI, `Key Vault Secrets Officer` → operator; secrets `appinsights-conn`, `gateway-api-key`, `github-models-token`)
     - Azure AI Content Safety: `cs-azsuite-free` (`F0`, `https://cs-azsuite-free-rs04.cognitiveservices.azure.com/`, `Cognitive Services User` → UAMI, keyless Entra auth verified live)
     - Container Apps Environment: `cae-azsuite-free` (Consumption, linked to `law-azsuite-free`)
   - **Live Container App (`az-llm-gateway`):** [az-llm-gateway/scripts/deploy_aca.ps1](az-llm-gateway/scripts/deploy_aca.ps1)
     - URL: `https://az-llm-gateway.thankfulground-1dae4c90.eastus2.azurecontainerapps.io`
     - Scale: Consumption plan, **`minReplicas: 0`**, **`maxReplicas: 2`**, pinned to `ghcr.io/riturajsingh2004/az-llm-gateway:sha-9993ba7`
     - Verified live: `401` API key guard, `/livez`, `/readyz`, `/v1/routes`, `POST /v1/chat`, SSE `POST /v1/chat/stream` (`ttft_ms=5`, `tpot_ms=5.265`), live keyless Content Safety `F0` (`safety_verdict=allow`), and KQL telemetry in both `ContainerAppConsoleLogs_CL` & `AppTraces` via `@azure/mcp`.
     - **Important 2026 note:** GitHub Models (`models.github.ai`) was sunsetted on July 30, 2026; currently deployed with `LLM_PROVIDER=mock` + live Content Safety `F0` (can be pointed to any free OpenAI-compatible provider like Gemini AI Studio, Groq, OpenRouter, or Microsoft Foundry via `LLM_PROVIDER=foundry` + `FOUNDRY_ENDPOINT` + `FOUNDRY_API_KEY` with zero code changes).

---

## Exact Next Steps (Resume Here in `d:\azure-project-suite`)

1. **(Optional F1 polish — ~5 min):**
   - Verify **scale-to-zero** (`az containerapp replica list -n az-llm-gateway -g rg-azsuite-free` after ~5 min idle → 0 replicas) and time one cold-start request in `az-llm-gateway/docs/mcp-session-log.md`.
   - Optionally swap `LLM_PROVIDER=mock` → a live free OpenAI-compatible endpoint (e.g., Groq, Gemini OpenAI-compatible API, or Microsoft Foundry) via `FOUNDRY_ENDPOINT` + Key Vault `foundry-api-key`.
2. **Start F2 (`az-sql-analyst`) — Guarded Text-to-SQL + Custom Read-Only SQL MCP Server:**
   - Provision Always-Free **Azure SQL Database** (Serverless Gen5 in `eastus2`, limit behavior = **auto-pause until next month**), load public dataset + F1 `GatewayEvent` v1 table, build `sqlglot`-guarded Text-to-SQL + custom Streamable HTTP MCP server, and run statistical evals (bootstrap CIs + McNemar).
