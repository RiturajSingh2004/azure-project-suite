# F1: `az-llm-gateway`

FastAPI (`uv`) LLM gateway targeting **Azure Container Apps (Consumption Free Grant)** with:
- Provider switch: `mock` (offline) | `github_models` (free developer tier) | `foundry` (Microsoft Foundry)
- Non-streaming (`POST /v1/chat`) and SSE streaming (`POST /v1/chat/stream` with TTFT & TPOT metrics)
- Route fallback (`fast` ↔ `strong`), token-bucket rate limiter, prompt length & output token caps
- Optional **Azure AI Content Safety (F0 Free)** pre-check (keyless Entra `DefaultAzureCredential` or key)
- Canonical **`GatewayEvent` v1** structured JSON emission (Application Insights / OpenTelemetry + local JSONL sink for F4/F5)

See [plan.md](plan.md) for the full architecture and phases, and [../docs/azure-mcp-setup.md](../docs/azure-mcp-setup.md) to wire `@azure/mcp` + `microsoft-learn` MCP before cloud phases.

## Quickstart (Local)

```powershell
cd d:\azure-project-suite\az-llm-gateway
uv sync
uv run pytest
uv run ruff check .
uv run uvicorn app.main:app --reload --port 8080
```

Test non-streaming and SSE streaming locally:

```powershell
.\scripts\smoke_test.ps1 -BaseUrl "http://127.0.0.1:8080"
```

## Container Build (from `d:\azure-project-suite`)

```powershell
docker build -f az-llm-gateway/Dockerfile -t az-llm-gateway:local .
docker run --rm -p 8080:8080 -e LLM_PROVIDER=mock az-llm-gateway:local
```
