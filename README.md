# Azure Project Suite — Master Roadmap (Free Track F1–F6 vs. Paid Track P1–P2)

Parallel to `gcp-project-suite`, tailored for **AI Engineer**, **AI Systems Engineer**, and **Data Scientist** roles—with an **MCP-first Azure control plane** (`@azure/mcp` + `microsoft-learn` MCP) so every cloud service is learned hands-on through both CLI fundamentals and agentic MCP operations.

**Strict track isolation:** Free-track projects (`rg-azsuite-free`) and Paid-track projects (`rg-azsuite-paid`, or a separate Pay-As-You-Go subscription) share **zero live cross-track IAM, Bicep state, or network references**. They reuse **code patterns, the canonical `GatewayEvent` v1 schema, and evaluation methodology**.

---

## End-to-End Spine (Why These 8 Projects Connect)

Unlike isolated toy demos, the entire suite forms one production AI Systems telemetry-and-routing loop:

1. **F1 (`az-llm-gateway`)** serves chat/streaming completions (GitHub Models / Microsoft Foundry) and emits structured `GatewayEvent` v1 records (route, TTFT, TPOT, tokens, cost estimate, safety verdict, outcome).
2. **F2 (`az-sql-analyst`)** exposes a guarded Text-to-SQL engine + **custom read-only MCP server** over a public dataset and F1's event table on Always-Free Azure SQL.
3. **F3 (`az-rag-agent`)** runs a **\$0 2-way retrieval benchmark** (**Azure AI Search Free** HNSW+BM25 vs. **Cosmos DB NoSQL Free** DiskANN+BM25) with **Azure AI Evaluation SDK** and a multi-tool agent over F2 + F3.
4. **F4 (`streamlab`)** replays real F1 events locally through **Redpanda/Kafka KRaft + Flink + PySpark** (split Docker Compose profiles to stay comfortable inside 16 GB RAM), proving windowed latency/cost aggregation, late-data watermarks, checkpointing, and Parquet/Delta sinks.
5. **F5 (`lakehouse-router-ds`)** builds Bronze/Silver/Gold + Lakeflow + SQL Warehouse + MLflow on **Databricks Free Edition**, then trains a **calibrated cost-sensitive routing classifier** (LogReg vs. LightGBM vs. embedding MLP + SHAP + cost-quality Pareto frontier) using real public benchmark prompts scored through F1.
6. **F6 (`az-platform-iac`)** codifies F1–F3 in **Bicep** with GitHub Actions **OIDC** (zero stored secrets), `what-if` on PRs, Azure Policy guardrails, weekly drift checks, a read-only Ops Agent, and approval-gated time-bound elevation.
7. **P1 (`az-lakehouse-cloud`)** moves the F4/F5 streaming & batch pipeline onto Azure (**Event Hubs Standard Kafka endpoint → ADLS Gen2 → Azure Databricks Auto Loader / Unity Catalog + Data Factory**), run in bounded windows and torn down cleanly.
8. **P2 (`az-mlops-router-gpu`)** builds the private enterprise serving stack (**VNet + Private Link + ACR + AKS Workload Identity + GPU/vLLM + Azure ML Pipelines/Registry/Managed Endpoint/Drift Monitoring**), serves the F5 calibrated router in front of Foundry vs. self-hosted vLLM with shadow/A-B routing, and outputs a quantitative **self-hosted vs. managed API break-even curve**.

---

## Complete 8-Project Map

| # | Project | Track | Primary Focus | Key Azure & Open-Source Services | Cost Profile (Verified 2026) |
|---|---|---|---|---|---|
| **F1** | [az-llm-gateway/plan.md](az-llm-gateway/plan.md) *(done)* | Free | FastAPI LLM Gateway + Telemetry + Azure MCP Ops | Container Apps (Consumption), GHCR, Key Vault, Managed Identity, App Insights + OTel, Azure AI Content Safety (Free), GitHub Models / Foundry, `@azure/mcp` | **\$0** (180k vCPU-s, 360k GiB-s, 2M reqs/mo; 5 GB/mo logs w/ daily cap; 5k safety reqs/mo; GHCR free) |
| **F2** | [az-sql-analyst/plan.md](az-sql-analyst/plan.md) *(done)* | Free | Guarded Text-to-SQL + Custom SQL MCP Server | Azure SQL Always-Free Serverless (`centralus`, `AutoPause`), T-SQL, `sqlglot`, custom Streamable HTTP MCP v2 server, statistical evals (bootstrap CIs, McNemar) | **\$0** (100k vCore-s/mo, 32 GB data + 32 GB backup; auto-pause on limit) |
| **F3** | [az-rag-agent/plan.md](az-rag-agent/plan.md) *(done)* | Free | \$0 2-Way Vector Benchmark + Multi-Tool F2/F3 Agent | Azure AI Search Free (`centralus`, 50 MB, HNSW+BM25), Cosmos DB NoSQL Free (`eastus2`, 1,000 RU/s, 25 GB, DiskANN+BM25), Blob Storage, `bge-small-en-v1.5` ONNX, paired bootstrap/permutation evals | **\$0** (strict 50 MB AI Search cap; 400 RU/s <= 1,000 RU/s Cosmos Free cap) |
| **F4** | [streamlab/plan.md](streamlab/plan.md) *(done)* | Free (Local) | Streaming & Batch Lakehouse Primitives | Redpanda (`localhost:19092`), per-partition 30s event-time watermarks, Flink SQL DDL, Bronze/Silver/Gold Delta Lake (`deltalake` + DuckDB + PySpark) on `D:\` (split compose profiles for 16 GB RAM) | **\$0** (local) |
| **F5** | [lakehouse-router-ds/plan.md](lakehouse-router-ds/plan.md) *(done)* | Free (SaaS + Local) | Medallion Lakehouse + Calibrated Routing DS | LogReg vs LightGBM vs BGE-Small MLP, Platt/Isotonic calibration (`ECE=0.039`), SHAP, Cost-Quality Pareto (`-44.4%` cost @ `95.1%` qual), MLflow 3.19, Databricks Free Edition notebooks & Lakeflow SQL | **\$0** (local MLflow + Databricks Free export) |
| **F6** | [az-platform-iac/plan.md](az-platform-iac/plan.md) *(done)* | Free | Bicep Platform IaC, Policy, Drift & Ops Agent | Modular Bicep (5 modules, `v0.50.24`), live ARM `what-if`, GitHub OIDC (`azure/login@v3` + `bicep-deploy@v2`), Azure Policy guardrails, Read-Only Ops Auditor (`8/8 PASS`), Entra PIM ADR | **\$0** (Bicep/Policy/OIDC free; ADR-001 avoids Entra P2 PIM) |
| **P1** | `az-lakehouse-cloud` *(plan next)* | **Paid** | Cloud Streaming & Lakehouse Pipeline | Event Hubs Standard (Kafka endpoint), ADLS Gen2, Azure Databricks (14-day trial or PAYG, Auto Loader, Unity Catalog), Azure Data Factory | **Paid, bounded** (run in windows, teardown script at session end) |
| **P2** | `az-mlops-router-gpu` *(plan next)* | **Paid** | Private GPU Serving (vLLM) + Azure ML MLOps + Router | Private VNet, Private Link, ACR, AKS (Workload Identity + T4/A10 GPU node pool), vLLM, Azure ML (Pipelines, Registry, Endpoint, Drift), Foundry | **Paid, highest cost** (request NCasT4_v3 / NVadsA10_v5 quota 2–3 wks early; GPU-hr cap + budget alert + teardown) |

---

## MCP Control Plane Setup

Before touching Azure resources, follow [docs/azure-mcp-setup.md](docs/azure-mcp-setup.md) to install Azure CLI and wire two official MCP servers into Antigravity:

1. **`azure`** (`@azure/mcp`) — official Microsoft Azure MCP Server (Container Apps, Key Vault, SQL, Cosmos DB, AI Search, Foundry, AKS, Monitor, RBAC, Bicep schemas, Pricing, Resource Graph), started in **scoped namespace mode** (`--mode namespace`) and toggled between `--read-only` (default) and scoped write sessions.
2. **`microsoft-learn`** (`https://learn.microsoft.com/api/mcp`) — official unauthenticated Streamable HTTP MCP server for live Microsoft Learn docs and code samples.

---

## Guardrails Carried Forward from `gcp-project-suite`

1. **Free-tier caps are hard-configured, not assumed:**
   - Azure SQL Free: set behavior at monthly limit to **auto-pause until next month**.
   - Log Analytics / App Insights: set a **daily volume cap** (`0.1 GB/day`).
   - Container Apps: `minReplicas: 0`, `maxReplicas: 2`, Consumption plan only.
   - ACR avoided on Free track (unless on a brand-new 12-month Azure Free Account); use **GHCR** for F1–F3.
2. **Probes:** Use `/livez` and `/readyz` across every service.
3. **Zero-idle habit:** Run `scripts/audit_azure_resources.ps1` (or ask `@azure/mcp` Resource Graph) at the end of every session so nothing paid runs overnight.
4. **Hardware hygiene (Windows 16 GB RAM, `C:` near full):** Keep Docker/WSL2 volumes and F4 Parquet/Delta data on `D:\`, and never run Flink and PySpark containers simultaneously.
