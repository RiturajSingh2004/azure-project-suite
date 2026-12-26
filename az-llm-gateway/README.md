# F1: `az-llm-gateway`

FastAPI (`uv`) LLM gateway targeting **Azure Container Apps (Consumption Free Grant)** with:
- Provider switch: `mock` (offline) | `github_models` (free developer tier) | `foundry` (Microsoft Foundry)
- Non-streaming (`POST /v1/chat`) and SSE streaming (`POST /v1/chat/stream` with TTFT & TPOT metrics)
- Route fallback (`fast` ↔ `strong`), token-bucket rate limiter, prompt length & output token caps
- Optional **Azure AI Content Safety (F0 Free)** pre-check (keyless Entra `DefaultAzureCredential` or key)
- Canonical **`GatewayEvent` v1** structured JSON emission (Application Insights / OpenTelemetry + local JSONL sink for F4/F5)

See [plan.md](plan.md) for the full architecture and phases, and [../docs/azure-mcp-setup.md](../docs/azure-mcp-setup.md) to wire `@azure/mcp` + `microsoft-learn` MCP before cloud phases.

## System Architecture Diagrams

Generated programmatically via `scripts/generate_diagrams.py` (300-DPI PNG + vector SVG + Interactive HTML):

- **Style 2 — Cloud Icon Clusters (Azure `rg-azsuite-free` Topology):** [PNG](docs/diagrams/f1_cloud_icon_clusters.png) · [SVG](docs/diagrams/f1_cloud_icon_clusters.svg) · [Interactive HTML](docs/diagrams/f1_cloud_icon_clusters.html)
- **Style 3 — ByteByteGo Illustrated Icon Flow (Request & Telemetry Lifecycle):** [PNG](docs/diagrams/f1_bytebytego_flow.png) · [SVG](docs/diagrams/f1_bytebytego_flow.svg) · [Interactive HTML](docs/diagrams/f1_bytebytego_flow.html)
- **Style 5 — Sequence Diagram (Live SSE Streaming, Keyless Safety F0 & OTel Trace):** [PNG](docs/diagrams/f1_sequence_lifecycle.png) · [SVG](docs/diagrams/f1_sequence_lifecycle.svg)

![F1 Azure Cloud Icon Clusters](docs/diagrams/f1_cloud_icon_clusters.png)

![F1 ByteByteGo Illustrated Flow](docs/diagrams/f1_bytebytego_flow.png)

![F1 Sequence Lifecycle](docs/diagrams/f1_sequence_lifecycle.png)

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
