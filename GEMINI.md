# Azure Project Suite — Workspace Instructions

## Mission
Hands-on Azure learning suite (**6 Free + 2 Paid** projects) targeting **AI Engineer**, **AI Systems Engineer**, and **Data Scientist** roles, built **MCP-first** using Microsoft's official `azure` (`@azure/mcp`) and `microsoft-learn` MCP servers.

## Azure Context & Safety Guardrails
- **Default Subscription:** `Azure subscription 1` (`fd001dfd-4d41-4c8f-8339-db0fe8e21bc0`)
- **Free Track Resource Group:** `rg-azsuite-free` (strictly isolated from Paid Track `rg-azsuite-paid`)
- **MCP Default:** `azure` MCP is configured in `--read-only` + `--mode namespace` in `C:\Users\Rituraj Singh\.gemini\config\mcp_config.json`. Use `azure` MCP for discovery, pricing, quotas, Bicep schemas, RBAC audits, and KQL log queries; use `microsoft-learn` MCP for live Azure docs.
- **Hard Free-Tier Caps (never skip):**
  - Container Apps: Consumption plan, `minReplicas: 0`, `maxReplicas: 2`, pull from **GHCR** on Free track (avoid paid ACR).
  - Log Analytics / App Insights: daily ingestion cap `0.1 GB/day`.
  - Azure SQL Free: set limit behavior to **auto-pause until next month**.
  - Azure AI Content Safety: SKU `F0` (5,000 text records/mo free) with keyless Entra Managed Identity (`Cognitive Services User`).
- **Probes:** Use `/livez` and `/readyz` on all HTTP services.
- **Shared Event Contract:** Never break `shared/schemas/gateway_event.py` (`GatewayEvent` v1)—F1, F2, F4, F5, P1, and P2 all depend on it.
- **Local Hardware Constraint:** Host has 16 GB RAM and `C:` is near full. Store Docker volumes, F4 Parquet/Delta data, and large caches on `D:\`, and never run Flink and PySpark containers simultaneously.

## Current State
See [HANDOFF.md](HANDOFF.md) and [README.md](README.md) for current progress and next steps.
