# Project F1: `az-llm-gateway` — FastAPI LLM Gateway on Azure Container Apps (Operated via Azure MCP)

**Track:** Free (`rg-azsuite-free`)  
**Roles targeted:** AI Systems Engineer · AI Engineer · Data Scientist (telemetry foundation)  
**Primary objective:** Learn core Azure compute, identity, secrets, observability, AI safety, and MCP operations while emitting the canonical `GatewayEvent` v1 telemetry schema that powers **F2** (SQL Analyst), **F4** (local Kafka/Flink/PySpark), **F5** (Databricks router training), **P1** (cloud lakehouse), and **P2** (GPU vLLM router).

---

## 1. Goal & Scope

Build and deploy a production-style FastAPI (`uv`) LLM gateway on **Azure Container Apps (Consumption plan)** that:

1. Supports a clean provider switch between **GitHub Models** (free developer tier, OpenAI-compatible SDK) and **Microsoft Foundry / Azure OpenAI** (pay-as-you-go / model catalog) via config—zero code changes to switch providers or routes (`fast` vs. `strong`).
2. Serves both **non-streaming** (`POST /v1/chat`) and **SSE streaming** (`POST /v1/chat/stream`) completions, measuring **TTFT** (time to first token) and **TPOT** (time per output token)—the exact latency metrics needed for P2's vLLM vs. Foundry benchmark.
3. Enforces gateway reliability & safety primitives:
   - Server-side input length + `max_output_tokens` caps
   - In-memory token-bucket rate limiter
   - Upstream timeout + circuit-breaker / secondary-route fallback
   - Optional **Azure AI Content Safety** pre-check (Free F0 tier: 5,000 text records/mo; clean mock/bypass offline)
4. Emits a **versioned `GatewayEvent` v1** record per request to pluggable sinks:
   - Structured JSON stdout (ingested by **Application Insights / Log Analytics** via **OpenTelemetry**)
   - Local JSONL sink (for zero-friction replay into **F4 `streamlab`** and **F5 `lakehouse-router-ds`**)
   - Optional webhook/SQL batch exporter hook (wired cleanly in **F2**)
5. Runs on Azure with **User-Assigned Managed Identity**, **Azure Key Vault** secret references (zero keys in images/env files), **GHCR** (free container registry—avoiding paid ACR on the free track), and **OpenTelemetry → Application Insights**.

**Explicitly out of scope in F1:**
- Text-to-SQL & Azure SQL storage → **F2**
- Vector search / RAG / Cosmos DB → **F3**
- Kafka / Flink / PySpark streaming → **F4**
- Full Bicep IaC + GitHub OIDC automation → **F6** (in F1 we learn the resources first via Azure CLI + `@azure/mcp`, then codify F1–F3 in Bicep in F6)

---

## 2. Learning Objectives

| Azure / Systems Area | What you should be able to explain after F1 |
|---|---|
| Resource Hierarchy | Tenant (Entra ID) → Subscription → Resource Group → Resource, region choice, resource providers |
| Container Apps (ACA) | Managed Environment, Revisions (single vs. multiple), Consumption free grant, `minReplicas: 0` scale-to-zero, ingress (external vs. internal), `/livez` & `/readyz` probes |
| Identity & RBAC | System-Assigned vs. User-Assigned Managed Identity, why RBAC beats legacy Vault Access Policies, `Key Vault Secrets User` role |
| Key Vault | Secret URIs, referencing secrets in Container Apps via Managed Identity without putting secrets in CI/CD or container images |
| Observability | OpenTelemetry (`azure-monitor-opentelemetry`), workspace-based Application Insights, KQL queries in Log Analytics, enforcing a daily ingestion cap |
| LLM Gateway Systems | TTFT vs. TPOT, SSE streaming, token-bucket rate limiting, fallback routing, prompt-privacy logging (hashes/metrics, never raw prompts by default) |
| AI Safety | Azure AI Content Safety (F0 free tier) severity thresholds and fail-open vs. fail-closed trade-offs |
| Azure MCP Control Plane | Using `@azure/mcp` (read-only vs. scoped write) + `microsoft-learn` MCP for inspection, pricing checks, log queries, and deployment verification |

---

## 3. System Architecture

```
                        CONTROL PLANE (MCP-Driven Learning & Ops)
   You -> Antigravity -> azure MCP (@azure/mcp) + microsoft-learn MCP
                         (inspect RG, Key Vault, ACA revisions, App Insights KQL, pricing)
                                           |
                                           v
 +==================== Azure Resource Group: rg-azsuite-free ====================+
 |                                                                               |
 |  GHCR (ghcr.io/<user>/az-llm-gateway:v1)  [Free public image]                 |
 |          | pull                                                               |
 |          v                                                                    |
 |  Azure Container Apps Environment (Consumption, minReplicas=0, maxReplicas=2) |
 |    +-- App: az-llm-gateway (FastAPI + uv + OTel)                              |
 |    |     Identity: uami-llm-gateway (User-Assigned Managed Identity)          |
 |    |     Probes:   GET /livez, GET /readyz                                    |
 |    |     API:      POST /v1/chat, POST /v1/chat/stream, GET /v1/routes        |
 |    |                                                                          |
 |    |---(RBAC: Key Vault Secrets User)---> Azure Key Vault (kv-azsuite-free)   |
 |    |                                        - github-models-token             |
 |    |                                        - foundry-api-key (optional)      |
 |    |                                        - gateway-api-key (client auth)   |
 |    |                                                                          |
 |    |---(OTel SDK)-----------------------> Application Insights                |
 |    |                                        -> Log Analytics (0.1 GB/day cap) |
 |    |                                                                          |
 |    |---(optional pre-check)-------------> Azure AI Content Safety (F0 Free)   |
 +=============================================|=================================+
                                               | HTTPS (OpenAI-compatible client)
                                               v
                      GitHub Models (Free Tier)  <-- switch -->  Microsoft Foundry
```

---

## 4. Canonical `GatewayEvent` v1 Schema (Shared Spine Contract)

Every request through F1 emits one JSON record conforming to `schema_version = "1.0"`. **Do not break field names downstream**—F2 (SQL table), F4 (Flink windowing), F5 (Databricks Bronze/Silver/Gold + router training), and P1/P2 all consume this exact contract.

```json
{
  "schema_version": "1.0",
  "event_id": "01J...",
  "timestamp_utc": "2026-12-26T08:30:00.123Z",
  "request_id": "req_...",
  "route": "fast",
  "provider": "github_models",
  "model": "gpt-4o-mini",
  "fallback_used": false,
  "stream": true,
  "prompt_chars": 184,
  "prompt_sha256": "9f86d081...",
  "input_tokens": 42,
  "output_tokens": 128,
  "latency_ms": 640,
  "ttft_ms": 185,
  "tpot_ms": 3.55,
  "cost_estimate_usd": 0.000083,
  "safety_verdict": "allow",
  "outcome": "ok",
  "http_status": 200,
  "error_code": null,
  "dataset_tag": null
}
```

**Why these fields matter downstream:**
- `prompt_sha256` + `prompt_chars` (never raw prompt text in logs by default) preserves privacy while letting F4/F5 detect duplicate/cacheable prompts and prompt-length distributions.
- `ttft_ms` + `tpot_ms` enable real streaming SLO monitoring in F4 and vLLM vs. Foundry latency benchmarking in P2.
- `dataset_tag` (optional string like `"gsm8k"`, `"mbpp"`, `"manual"`) lets F1 generate real benchmark traces cleanly for F5's routing classifier without polluting ad-hoc traffic.

---

## 5. Directory Structure

```
azure-project-suite/
├── README.md
├── .gitignore
├── docs/
│   └── azure-mcp-setup.md
├── shared/
│   └── schemas/
│       └── gateway_event.py        # Canonical Pydantic v2 GatewayEvent v1 + cost calculator
└── az-llm-gateway/
    ├── plan.md                     # this file
    ├── README.md                   # quickstart, env vars, curl examples, Azure commands
    ├── .dockerignore
    ├── .env.example
    ├── .python-version             # 3.12
    ├── Dockerfile                  # multi-stage uv build, non-root user, $PORT
    ├── pyproject.toml              # fastapi, uvicorn, openai, pydantic-settings, opentelemetry, azure-monitor-opentelemetry, httpx; dev: pytest, ruff
    ├── uv.lock
    ├── app/
    │   ├── __init__.py
    │   ├── main.py                 # FastAPI app factory, lifespan, middleware, OTel init
    │   ├── config.py               # pydantic-settings (provider switch, route map, caps, safety)
    │   ├── schemas.py              # API request/response models + re-exported GatewayEvent
    │   ├── api/
    │   │   ├── __init__.py
    │   │   ├── health.py           # GET /livez, GET /readyz
    │   │   └── chat.py             # POST /v1/chat, POST /v1/chat/stream, GET /v1/routes
    │   ├── services/
    │   │   ├── __init__.py
    │   │   ├── llm.py              # OpenAI-compatible client for GitHub Models / Foundry + fallback
    │   │   ├── safety.py           # Azure AI Content Safety (F0) client + local noop/heuristic mode
    │   │   ├── ratelimit.py        # Token-bucket rate limiter
    │   │   └── telemetry.py        # Pluggable GatewayEvent emitter (stdout JSON + JSONL file)
    │   └── core/
    │       ├── __init__.py
    │       ├── auth.py             # X-API-Key verification (bypassable in local dev)
    │       └── logging.py          # Structured JSON logging + OpenTelemetry bootstrap
    ├── tests/
    │   ├── test_health.py
    │   ├── test_chat.py            # Non-streaming + SSE streaming + fallback + rate limit (mocked)
    │   ├── test_safety.py          # Content Safety allow/block + fail-mode tests
    │   └── test_event_schema.py    # Validates GatewayEvent v1 contract & cost calculation
    ├── scripts/
    │   ├── setup_azure_free.ps1    # One-time RG, UAMI, Key Vault, Log Analytics (0.1GB cap), App Insights, ACA Env
    │   ├── deploy_aca.ps1          # Build/push GHCR + deploy Container App revision
    │   ├── smoke_test.ps1          # Hit /livez, /readyz, /v1/chat, /v1/chat/stream
    │   └── audit_azure_resources.ps1 # Zero-idle cost check across resource groups
    └── docs/
        ├── mcp-session-log.md      # Every Azure MCP prompt, tool call, and lesson learned
        └── rbac-notes.md           # Every Entra RBAC role granted and why
```

---

## 6. Configuration & Cost Guardrails

| Env Var | Prod Source | Notes |
|---|---|---|
| `LLM_PROVIDER` | Plain env var | `github_models` (default, free) or `foundry` or `mock` (offline tests) |
| `GITHUB_MODELS_TOKEN` | Key Vault secret ref | Personal access token with `models:read` scope |
| `FOUNDRY_ENDPOINT` | Plain env var | Optional Microsoft Foundry endpoint URL |
| `FOUNDRY_API_KEY` | Key Vault secret ref | Optional; never committed |
| `GATEWAY_API_KEY` | Key Vault secret ref | Required in prod via `X-API-Key` header |
| `FAST_MODEL` / `STRONG_MODEL` | Plain env var | e.g. `openai/gpt-4o-mini` and `openai/gpt-4o` (or Phi-4 / Llama) |
| `SAFETY_MODE` | Plain env var | `off`, `heuristic`, or `azure_content_safety` (F0 free tier) |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Key Vault secret ref | Enables OTel export to App Insights when set |
| `EVENT_JSONL_PATH` | Plain env var | Local dev path (e.g. `D:\azure-project-suite\data\f1_events.jsonl`) for F4 replay |
| `PORT` | Set by Container Apps | Default `8080` |

---

## 7. Build Phases

### Phase A: Local App & Canonical Event Schema (No Cloud Yet)
1. Create `shared/schemas/gateway_event.py` and initialize `az-llm-gateway` with `uv`.
2. Build `config.py`, `schemas.py`, `services/llm.py` (supporting `mock`, `github_models`, and `foundry` + fallback + SSE streaming with TTFT/TPOT), `services/ratelimit.py`, `services/safety.py`, `services/telemetry.py`.
3. Expose `GET /livez`, `GET /readyz`, `GET /v1/routes`, `POST /v1/chat`, `POST /v1/chat/stream`.
4. Write unit tests (`pytest`) + lint (`ruff check`) with 100% mocked upstream calls.
5. Smoke-test locally with `LLM_PROVIDER=mock` and then with a real `GITHUB_MODELS_TOKEN`.

**Done when:** `pytest` & `ruff` pass, `/v1/chat/stream` streams tokens with real `ttft_ms`/`tpot_ms`, and valid `GatewayEvent` v1 lines land in local JSONL.

### Phase B: Containerize & Push to GHCR
1. Write multi-stage `Dockerfile` (`python:3.12-slim` + `uv`, non-root `appuser`, `uvicorn` on `0.0.0.0:$PORT`).
2. Build and test locally via `docker run -p 8080:8080`.
3. Push tagged image (`v1`) to `ghcr.io/<github-user>/az-llm-gateway:v1` (public or PAT-authenticated, \$0 cost).

**Done when:** Local Docker container passes `/livez`, `/readyz`, and `/v1/chat`, and image is live on GHCR.

### Phase C: Azure CLI + Azure MCP Setup (Control Plane)
1. Install Azure CLI (`winget install --exact --id Microsoft.AzureCLI`), run `az login`, pin subscription.
2. Create the \$5/mo budget alert in Azure Portal.
3. Add `azure` (`@azure/mcp`) and `microsoft-learn` to Antigravity `mcp_config.json` (see `docs/azure-mcp-setup.md`).
4. Run read-only MCP checks: list subscriptions, check Container Apps & Key Vault pricing, verify region availability.

**Done when:** Antigravity can inspect your Azure subscription via `@azure/mcp` and fetch live docs via `microsoft-learn` MCP.

### Phase D: Provision Azure Free-Tier Foundations (CLI + MCP Verification)
Create inside `rg-azsuite-free` (single region, e.g. `eastus` or `centralindia`—verify model/Content Safety availability first):
1. **Log Analytics Workspace** (`law-azsuite-free`) with **daily cap = `0.1 GB`** + **Application Insights** (`appi-azsuite-free`).
2. **User-Assigned Managed Identity** (`uami-llm-gateway`).
3. **Azure Key Vault** (`kv-azsuite-<suffix>`, RBAC authorization enabled) + store `github-models-token`, `gateway-api-key`, `appinsights-conn`.
4. Grant `uami-llm-gateway` **only** `Key Vault Secrets User` scoped to that Key Vault.
5. **Azure AI Content Safety** (`cs-azsuite-free`, SKU `F0` Free) + grant `Cognitive Services User` to `uami-llm-gateway` (keyless Entra auth!).
6. **Azure Container Apps Environment** (`cae-azsuite-free`, Consumption, linked to `law-azsuite-free`).

**Done when:** `@azure/mcp` lists every resource in `rg-azsuite-free` and confirms RBAC assignments + daily log cap.

### Phase E: Deploy Container App & Observe via Azure MCP
1. Deploy `az-llm-gateway` pulling from GHCR, attached to `uami-llm-gateway`, referencing Key Vault secrets via Managed Identity, `minReplicas=0`, `maxReplicas=2`, `cpu=0.5`, `memory=1Gi`.
2. Run `scripts/smoke_test.ps1` against the HTTPS ingress URL (with `X-API-Key`).
3. Using **`@azure/mcp` (`monitor` namespace)**, query Application Insights / Log Analytics with KQL to verify `GatewayEvent` traces, `ttft_ms`, `tpot_ms`, and token counts.
4. Test **scale-to-zero** (wait ~5 min, verify 0 active replicas via MCP, then send one request and record cold-start latency in `docs/mcp-session-log.md`).
5. Document every role in `docs/rbac-notes.md` and run `scripts/audit_azure_resources.ps1`.

**Done when:** Live HTTPS endpoint responds, KQL shows structured `GatewayEvent` telemetry in App Insights, scale-to-zero is verified, and `docs/mcp-session-log.md` captures the full session.
