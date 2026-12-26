from __future__ import annotations

import json
from pathlib import Path

from app.schemas import CorpusChunk

# 48 domain-authentic Azure AI Systems SRE, FinOps, SQL Security, and RAG Architecture chunks
# spanning 6 categories (8 chunks per category) directly tied to the F1 -> F2 -> F3 spine.
_RAW_CHUNKS: list[dict] = [
    # ---- 1. gateway_sre (8 chunks) ----
    {
        "chunk_id": "gw-01",
        "doc_id": "runbook-gateway-sre",
        "title": "Fast Route TTFT & Latency SLO Enforcement",
        "category": "gateway_sre",
        "source_doc": "runbooks/gateway_sre.md",
        "tags": ["ttft", "slo", "fast-route", "latency"],
        "content": (
            "The F1 az-llm-gateway fast route enforces a strict p95 latency target of 900 ms and a p95 "
            "time-to-first-token (TTFT) target of 180 ms, owned by the platform-sre team. When fast-route "
            "TTFT exceeds 180 ms for three consecutive 5-minute windows, operators should first inspect "
            "upstream provider cold-start stalls, verify ACA replica scaling logs in ContainerAppConsoleLogs_CL, "
            "and confirm that prompt_chars distributions have not drifted above the 8,000-character limit."
        ),
    },
    {
        "chunk_id": "gw-02",
        "doc_id": "runbook-gateway-sre",
        "title": "Strong Route Streaming TPOT & Fallback Policy",
        "category": "gateway_sre",
        "source_doc": "runbooks/gateway_sre.md",
        "tags": ["strong-route", "tpot", "fallback", "streaming"],
        "content": (
            "The strong route targets a p95 latency of 2,500 ms, p95 TTFT of 450 ms, and maximum time-per-output-token "
            "(TPOT) of 35.0 ms/token, owned by applied-ai. If the primary strong model returns HTTP 502 or times out "
            "after 25 seconds, the gateway automatically sets fallback_used=true and reroutes the request to the "
            "secondary model while recording outcome=fallback_success in GatewayEvent v1."
        ),
    },
    {
        "chunk_id": "gw-03",
        "doc_id": "runbook-gateway-sre",
        "title": "Handling HTTP 429 Rate Limit Bursts",
        "category": "gateway_sre",
        "source_doc": "runbooks/gateway_sre.md",
        "tags": ["429", "rate-limit", "token-bucket", "burst"],
        "content": (
            "Per-client token-bucket rate limiting protects az-llm-gateway from runaway evaluation loops. "
            "When burst concurrency trips the limiter, the gateway rejects excess calls with HTTP 429 Too Many Requests, "
            "logs outcome=rate_limited, and returns a Retry-After header. Remediation for legitimate batch benchmarks "
            "is to pace clients with jittered exponential backoff and cap in-flight concurrency below 12 simultaneous requests."
        ),
    },
    {
        "chunk_id": "gw-04",
        "doc_id": "runbook-gateway-sre",
        "title": "Azure AI Content Safety F0 5-RPS Cap & Fail-Open Mode",
        "category": "gateway_sre",
        "source_doc": "runbooks/gateway_sre.md",
        "tags": ["content-safety", "f0", "fail-open", "error_bypass"],
        "content": (
            "Azure AI Content Safety on the Free F0 tier provides 5,000 text records per month with a hard throughput "
            "ceiling of 5 requests per second (5 RPS). During load bursts exceeding 5 RPS, Content Safety returns HTTP 429. "
            "With safety_fail_open=true, the gateway records safety_verdict=error_bypass and allows traffic to continue "
            "rather than causing a hard outage; high-sensitivity deployments must flip safety_fail_open=false to fail closed."
        ),
    },
    {
        "chunk_id": "gw-05",
        "doc_id": "runbook-gateway-sre",
        "title": "Keyless Managed Identity for Cognitive Services",
        "category": "gateway_sre",
        "source_doc": "runbooks/gateway_sre.md",
        "tags": ["managed-identity", "entra", "rbac", "cognitive-services"],
        "content": (
            "The gateway authenticates to Azure AI Content Safety without API keys by binding User-Assigned Managed "
            "Identity uami-llm-gateway with the Cognitive Services User RBAC role. DefaultAzureCredential requests an "
            "Entra OAuth token scoped to https://cognitiveservices.azure.com/.default. If HTTP 403 Forbidden occurs after "
            "deployment, verify the UAMI clientId matches AZURE_CLIENT_ID and wait up to 5 minutes for RBAC propagation."
        ),
    },
    {
        "chunk_id": "gw-06",
        "doc_id": "runbook-gateway-sre",
        "title": "Prompt Length Validation & HTTP 422 Guardrails",
        "category": "gateway_sre",
        "source_doc": "runbooks/gateway_sre.md",
        "tags": ["422", "validation", "prompt-chars", "pydantic"],
        "content": (
            "Incoming chat completion payloads are validated by Pydantic before any upstream inference or safety call "
            "executes. Prompts exceeding max_prompt_chars (default 8,000 characters) or missing required message roles "
            "are immediately rejected with HTTP 422 Unprocessable Entity. This pre-flight guardrail prevents excessive "
            "token bills and memory pressure inside Consumption Container Apps."
        ),
    },
    {
        "chunk_id": "gw-07",
        "doc_id": "runbook-gateway-sre",
        "title": "SSE Streaming Telemetry & Backpressure",
        "category": "gateway_sre",
        "source_doc": "runbooks/gateway_sre.md",
        "tags": ["sse", "streaming", "ttft", "tpot", "backpressure"],
        "content": (
            "The POST /v1/chat/stream endpoint emits Server-Sent Events (text/event-stream) with cache-control no-cache "
            "headers. TTFT is measured from request receipt to the first non-empty token delta, while TPOT divides the "
            "remaining generation duration by (output_tokens - 1). If upstream providers return non-streaming plain text "
            "(such as retired endpoints returning HTTP 200 OK strings), LLMUpstreamError converts it cleanly to HTTP 502."
        ),
    },
    {
        "chunk_id": "gw-08",
        "doc_id": "runbook-gateway-sre",
        "title": "Liveness vs Readiness Probe Contract",
        "category": "gateway_sre",
        "source_doc": "runbooks/gateway_sre.md",
        "tags": ["livez", "readyz", "probes", "aca"],
        "content": (
            "Every HTTP microservice in azure-project-suite exposes /livez for lightweight process liveness and /readyz "
            "for dependency readiness verification (such as Key Vault reachability, Azure SQL SELECT 1 health, or vector "
            "index connectivity). Never run external database queries inside /livez, because transient downstream latency "
            "would cause Container Apps to restart healthy replicas unnecessarily."
        ),
    },
    # ---- 2. finops_routing (8 chunks) ----
    {
        "chunk_id": "fin-01",
        "doc_id": "runbook-finops-routing",
        "title": "Canonical GatewayEvent v1 Telemetry Contract",
        "category": "finops_routing",
        "source_doc": "runbooks/finops_routing.md",
        "tags": ["gateway_event", "schema", "telemetry", "spine"],
        "content": (
            "All projects F1 through P2 depend on shared/schemas/gateway_event.py defining GatewayEvent v1. Each event "
            "records event_id, timestamp_utc, request_id, route, provider, model, fallback_used, stream, prompt_chars, "
            "prompt_sha256, input_tokens, output_tokens, latency_ms, ttft_ms, tpot_ms, cost_estimate_usd, safety_verdict, "
            "outcome, http_status, and dataset_tag. Breaking field names or types invalidates downstream SQL, Flink, and Databricks pipelines."
        ),
    },
    {
        "chunk_id": "fin-02",
        "doc_id": "runbook-finops-routing",
        "title": "Fast vs Strong Model Tier Economics",
        "category": "finops_routing",
        "source_doc": "runbooks/finops_routing.md",
        "tags": ["pricing", "gpt-4o", "gpt-4o-mini", "cost-optimization"],
        "content": (
            "In dbo.model_pricing_catalog, fast-tier models like gpt-4o-mini cost $0.15 per 1M input tokens and $0.60 "
            "per 1M output tokens, whereas strong-tier models like gpt-4o cost $2.50 per 1M input tokens and $10.00 per "
            "1M output tokens—a 16.7x cost ratio. Routing routine classification and extraction prompts to fast-tier models "
            "cuts monthly inference spend by over 75% while preserving quality on complex reasoning tasks."
        ),
    },
    {
        "chunk_id": "fin-03",
        "doc_id": "runbook-finops-routing",
        "title": "Prompt Deduplication via SHA-256 Fingerprints",
        "category": "finops_routing",
        "source_doc": "runbooks/finops_routing.md",
        "tags": ["prompt_sha256", "deduplication", "caching", "finops"],
        "content": (
            "To prevent storing raw PII in analytics warehouses while still quantifying cacheability, F1 hashes each "
            "normalized prompt into prompt_sha256. FinOps analysts run a CTE over dbo.gateway_events grouping by "
            "prompt_sha256 HAVING COUNT(*) > 1 to identify high-frequency repeated prompts. Adding a semantic or exact "
            "response cache for prompts with hit_count >= 5 immediately eliminates redundant token charges."
        ),
    },
    {
        "chunk_id": "fin-04",
        "doc_id": "runbook-finops-routing",
        "title": "Dataset Daily Cost Budgets & Alert Thresholds",
        "category": "finops_routing",
        "source_doc": "runbooks/finops_routing.md",
        "tags": ["budgets", "daily_cost_budgets", "alerts", "finops"],
        "content": (
            "Each evaluation or replay workload carries a dataset_tag mapped in dbo.daily_cost_budgets to an environment, "
            "daily_budget_usd, alert_threshold_pct (typically 75% to 85%), and cost_center. For example, mbpp has a "
            "$0.30/day budget under eval and gsm8k has a $0.25/day budget. When cumulative spend exceeds alert_threshold_pct, "
            "FinOps automation throttles non-critical batch sweeps before Azure monthly budgets fire."
        ),
    },
    {
        "chunk_id": "fin-05",
        "doc_id": "runbook-finops-routing",
        "title": "Zero-Cost Container Hosting via GHCR on Free Track",
        "category": "finops_routing",
        "source_doc": "runbooks/finops_routing.md",
        "tags": ["ghcr", "acr", "containers", "free-tier"],
        "content": (
            "Azure Container Registry Basic costs roughly $5/month even when idle. To keep Free Track projects strictly "
            "at $0, container images for F1 through F3 are built in GitHub Actions and pushed as public packages to "
            "GitHub Container Registry (ghcr.io). Azure Container Apps pulls public GHCR tags without registry credentials "
            "or paid ACR SKUs; ACR is reserved strictly for the isolated Paid Track (P2)."
        ),
    },
    {
        "chunk_id": "fin-06",
        "doc_id": "runbook-finops-routing",
        "title": "OpenAI-Compatible Provider Swapping After GitHub Models Sunset",
        "category": "finops_routing",
        "source_doc": "runbooks/finops_routing.md",
        "tags": ["foundry", "openai-compatible", "github-models", "provider"],
        "content": (
            "Because GitHub Models (models.github.ai) was sunsetted on July 30, 2026, az-llm-gateway decouples provider "
            "selection via LLM_PROVIDER=foundry plus FOUNDRY_ENDPOINT and FOUNDRY_API_KEY (loaded from Key Vault). Any "
            "OpenAI-compatible endpoint—Microsoft Foundry, Groq, Gemini OpenAI-compat, or OpenRouter—plugs in with zero "
            "application code changes while keeping deterministic mock mode for zero-cost CI."
        ),
    },
    {
        "chunk_id": "fin-07",
        "doc_id": "runbook-finops-routing",
        "title": "Free vs Paid Track Resource Group Isolation",
        "category": "finops_routing",
        "source_doc": "runbooks/finops_routing.md",
        "tags": ["isolation", "resource-group", "rg-azsuite-free", "rg-azsuite-paid"],
        "content": (
            "Free Track resources live exclusively inside rg-azsuite-free while Paid Track resources (P1 Lakehouse Cloud, "
            "P2 AKS GPU/vLLM) are strictly isolated in rg-azsuite-paid. The two tracks share zero live IAM assignments, "
            "zero Bicep state files, and zero network links—ensuring Paid Track teardown scripts can delete rg-azsuite-paid "
            "completely without disrupting always-free foundations."
        ),
    },
    {
        "chunk_id": "fin-08",
        "doc_id": "runbook-finops-routing",
        "title": "Subscription-Level $5 Budget Alerts & Zero-Idle Audits",
        "category": "finops_routing",
        "source_doc": "runbooks/finops_routing.md",
        "tags": ["budget-alert", "audit", "zero-idle", "cost-governance"],
        "content": (
            "A $5/month Azure Cost Management budget alert guards the subscription alongside an end-of-session audit "
            "script (audit_azure_resources.ps1) that enumerates every resource in rg-azsuite-free, verifies Container Apps "
            "minReplicas=0, checks Log Analytics dailyQuotaGb=0.1, and confirms Azure SQL Free AutoPause behavior before "
            "ending any cloud engineering session."
        ),
    },
    # ---- 3. sql_security (8 chunks) ----
    {
        "chunk_id": "sql-01",
        "doc_id": "runbook-sql-security",
        "title": "sqlglot T-SQL AST Read-Only Validation Pipeline",
        "category": "sql_security",
        "source_doc": "runbooks/sql_security.md",
        "tags": ["sqlglot", "ast", "sql-injection", "tsql"],
        "content": (
            "Project F2 (az-sql-analyst) parses every candidate SQL string with sqlglot using the tsql dialect before "
            "database execution. SQLGuard rejects multi-statement batches, non-SELECT/WITH root expressions (DROP, DELETE, "
            "UPDATE, INSERT, MERGE, TRUNCATE, ALTER, EXEC), SELECT INTO table creation, system stored procedures (xp_*, sp_*), "
            "and cross-database references, achieving a verified 100% (6/6) adversarial injection block rate."
        ),
    },
    {
        "chunk_id": "sql-02",
        "doc_id": "runbook-sql-security",
        "title": "Automatic Table Allowlisting & TOP(N) Row Clamping",
        "category": "sql_security",
        "source_doc": "runbooks/sql_security.md",
        "tags": ["allowlist", "top-n", "row-cap", "sqlguard"],
        "content": (
            "Beyond blocking mutations, SQLGuard walks every exp.Table node in the parsed AST (skipping local CTE aliases) "
            "and verifies every referenced table belongs to the 4-table allowlist: dbo.gateway_events, "
            "dbo.model_pricing_catalog, dbo.service_slos, and dbo.daily_cost_budgets. Any un-capped SELECT automatically "
            "receives TOP (100) (or clamps excessive TOP values) to prevent full-table memory exhaustion."
        ),
    },
    {
        "chunk_id": "sql-03",
        "doc_id": "runbook-sql-security",
        "title": "Defense-in-Depth Least-Privilege db_datareader Login",
        "category": "sql_security",
        "source_doc": "runbooks/sql_security.md",
        "tags": ["db_datareader", "sql_analyst_ro", "least-privilege", "rbac"],
        "content": (
            "Even if an attacker discovered a parser bypass in the application layer, F2 connects to Azure SQL using "
            "dedicated login sql_analyst_ro whose database user holds ONLY the db_datareader role. Admin credentials are "
            "used solely by offline seeding scripts and stored separately in Key Vault kv-azsuite-rs04. Live verification "
            "confirmed that executing DELETE FROM dbo.gateway_events as sql_analyst_ro fails with permission denied."
        ),
    },
    {
        "chunk_id": "sql-04",
        "doc_id": "runbook-sql-security",
        "title": "Always-Free Azure SQL Serverless AutoPause Cap",
        "category": "sql_security",
        "source_doc": "runbooks/sql_security.md",
        "tags": ["azure-sql", "autopause", "free-limit", "serverless"],
        "content": (
            "Azure SQL Always-Free Serverless (GP_S_Gen5_2) grants 100,000 vCore-seconds per month and 32 GB storage at $0. "
            "It MUST be created with --use-free-limit true and --free-limit-exhaustion-behavior AutoPause so the database "
            "automatically pauses until next month if the monthly vCore allowance runs out, guaranteeing zero overage bills. "
            "Idle auto-pause delay is set to 60 minutes (or 15 minutes where supported) to conserve free vCore-seconds."
        ),
    },
    {
        "chunk_id": "sql-05",
        "doc_id": "runbook-sql-security",
        "title": "Serverless Auto-Resume Retry Codes 40613, 40197, 40501",
        "category": "sql_security",
        "source_doc": "runbooks/sql_security.md",
        "tags": ["40613", "40197", "40501", "auto-resume", "retry"],
        "content": (
            "When a paused Azure SQL Serverless database receives its first query, wake-up takes 15 to 45 seconds and "
            "initial login attempts return transient error codes 40613 (database currently unavailable), 40197 (service error), "
            "or 40501 (service busy). The F2 database adapter catches these exact codes and performs exponential backoff "
            "retries (2s, 4s, 8s, 16s) so user requests and MCP tool calls succeed seamlessly without manual intervention."
        ),
    },
    {
        "chunk_id": "sql-06",
        "doc_id": "runbook-sql-security",
        "title": "SQL Region Capacity Fallback via Capabilities API",
        "category": "sql_security",
        "source_doc": "runbooks/sql_security.md",
        "tags": ["centralus", "RegionDoesNotAllowProvisioning", "capabilities-api"],
        "content": (
            "If creating a new Azure SQL logical server in eastus2 or westus2 fails with RegionDoesNotAllowProvisioning, "
            "query Microsoft.Sql/locations/<region>/capabilities?api-version=2023-08-01-preview via az rest to inspect "
            "server versions with status Available. In rg-azsuite-free, sql-azsuite-cus-rs04 was placed in centralus "
            "(closest US region with open serverless capacity) while remaining inside the same resource group."
        ),
    },
    {
        "chunk_id": "sql-07",
        "doc_id": "runbook-sql-security",
        "title": "Custom Read-Only SQL MCP Server Tool Surface",
        "category": "sql_security",
        "source_doc": "runbooks/sql_security.md",
        "tags": ["mcp", "streamable-http", "ask_analyst", "run_readonly_sql"],
        "content": (
            "F2 mounts an MCP Python SDK v2 MCPServer at /mcp exposing five read-only tools: list_tables, describe_table, "
            "validate_sql, run_readonly_sql, and ask_analyst. Every tool funnels queries through SQLGuard before touching "
            "SQLite or Azure SQL, allowing downstream agents like F3 az-rag-agent to inspect schemas and answer live FinOps "
            "and SLO questions safely over Streamable HTTP."
        ),
    },
    {
        "chunk_id": "sql-08",
        "doc_id": "runbook-sql-security",
        "title": "Schema-Linked Repair Text-to-SQL Evaluation Findings",
        "category": "sql_security",
        "source_doc": "runbooks/sql_security.md",
        "tags": ["mcnemar", "bootstrap", "text-to-sql", "eval"],
        "content": (
            "On F2's 30-question gold benchmark (24 analytical + 6 adversarial), the schema_linked_repair strategy achieved "
            "95.8% analytical execution accuracy (95% bootstrap CI [87.5%, 100.0%]) versus 41.7% for baseline_rule—a "
            "+54.2 percentage-point improvement with exact paired McNemar p = 0.000244 (b=0, c=13). Schema linking resolves "
            "multi-table JOIN keys across gateway_events, service_slos, daily_cost_budgets, and model_pricing_catalog."
        ),
    },
    # ---- 4. azure_search_rag (8 chunks) ----
    {
        "chunk_id": "srch-01",
        "doc_id": "runbook-azure-search",
        "title": "Azure AI Search Free Tier F0 Capacity & Quotas",
        "category": "azure_search_rag",
        "source_doc": "runbooks/azure_search_rag.md",
        "tags": ["ai-search", "free-tier", "50mb", "quotas"],
        "content": (
            "Azure AI Search (Foundry IQ) Free tier (SKU free) allows one service per Azure subscription on shared "
            "multi-tenant infrastructure with a strict 50 MB storage limit and up to 3 indexes. Scale-up is unsupported, "
            "inbound private endpoints and IP firewalls are unavailable on Free, and unused free services may be reclaimed "
            "after extended inactivity. Keep chunk payloads compact and prune redundant vector copies to stay well under 50 MB."
        ),
    },
    {
        "chunk_id": "srch-02",
        "doc_id": "runbook-azure-search",
        "title": "HNSW Vector Index Parameters m, efConstruction, and efSearch",
        "category": "azure_search_rag",
        "source_doc": "runbooks/azure_search_rag.md",
        "tags": ["hnsw", "efConstruction", "efSearch", "cosine"],
        "content": (
            "Azure AI Search uses Hierarchical Navigable Small World (HNSW) graphs for approximate nearest neighbor search. "
            "Key tuning parameters are m (bi-directional links per node, default 4, range 4–10), efConstruction (dynamic "
            "candidate list during index build, default 400), and efSearch (candidate list at query time, default 500) with "
            "cosine similarity. Increasing efSearch improves Recall@k at the expense of slightly higher query latency."
        ),
    },
    {
        "chunk_id": "srch-03",
        "doc_id": "runbook-azure-search",
        "title": "Hybrid Search Combining BM25 and HNSW via Native RRF",
        "category": "azure_search_rag",
        "source_doc": "runbooks/azure_search_rag.md",
        "tags": ["hybrid-search", "bm25", "rrf", "fusion"],
        "content": (
            "A single Azure AI Search hybrid request passes both search_text (for Lucene BM25 lexical scoring) and "
            "vector_queries (for HNSW semantic nearest-neighbor retrieval). The engine executes both branches in parallel "
            "and merges ranked lists using Reciprocal Rank Fusion (RRF: sum of 1 / (k + rank_i)). Hybrid RRF eliminates "
            "BM25's vocabulary-mismatch failures on paraphrases while preserving exact matches on error codes and SKUs."
        ),
    },
    {
        "chunk_id": "srch-04",
        "doc_id": "runbook-azure-search",
        "title": "OData Metadata Filtering & Pre-Filter Vector Modes",
        "category": "azure_search_rag",
        "source_doc": "runbooks/azure_search_rag.md",
        "tags": ["odata", "filter", "preFilter", "postFilter"],
        "content": (
            "In Azure AI Search, filterable metadata fields such as category or source_doc accept OData filter expressions "
            "like category eq 'sql_security'. By default, vector queries apply pre-filtering so only matching documents "
            "enter the HNSW candidate pool, ensuring exact top_k counts even on narrow subsets. Post-filtering is reserved "
            "for broad predicates where pre-filtering would skip too many graph edges."
        ),
    },
    {
        "chunk_id": "srch-05",
        "doc_id": "runbook-azure-search",
        "title": "External Embedding Generation & BGE-Small ONNX on D Drive",
        "category": "azure_search_rag",
        "source_doc": "runbooks/azure_search_rag.md",
        "tags": ["embeddings", "bge-small", "fastembed", "onnx"],
        "content": (
            "All vectors uploaded to Azure AI Search must be generated externally unless paid integrated vectorization "
            "skills are provisioned. To maintain $0 API spend and avoid filling the constrained Windows C: drive, F3 "
            "computes 384-dimensional L2-normalized embeddings locally with BAAI/bge-small-en-v1.5 via fastembed ONNX "
            "Runtime, caching the 67 MB quantized weights under D:/azure-project-suite/.cache/fastembed."
        ),
    },
    {
        "chunk_id": "srch-06",
        "doc_id": "runbook-azure-search",
        "title": "Entra RBAC Authentication for Azure AI Search",
        "category": "azure_search_rag",
        "source_doc": "runbooks/azure_search_rag.md",
        "tags": ["rbac", "entra-id", "search-index-data-contributor", "security"],
        "content": (
            "Azure AI Search recommends Microsoft Entra ID authentication over static admin keys by enabling "
            "aadOrApiKey auth options and assigning Search Service Contributor (management plane), Search Index Data "
            "Contributor (ingestion), and Search Index Data Reader (query-only runtime). When API keys are used during "
            "local benchmarking, store them exclusively in Key Vault kv-azsuite-rs04—never in git."
        ),
    },
    {
        "chunk_id": "srch-07",
        "doc_id": "runbook-azure-search",
        "title": "Semantic Ranker vs Native RRF Cost Trade-Off on Free Tier",
        "category": "azure_search_rag",
        "source_doc": "runbooks/azure_search_rag.md",
        "tags": ["semantic-ranker", "rrf", "free-tier", "cost"],
        "content": (
            "Although Azure AI Search offers an L2 cross-encoder Semantic Ranker (free up to 1,000 requests/month on "
            "eligible tiers), F3 intentionally benchmarks native BM25 + HNSW + RRF without Semantic Ranker. Disabling "
            "semantic reranking guarantees a strictly apples-to-apples architectural comparison against Cosmos DB NoSQL "
            "DiskANN + BM25 RRF and avoids unexpected per-1,000-query overage charges."
        ),
    },
    {
        "chunk_id": "srch-08",
        "doc_id": "runbook-azure-search",
        "title": "Azure Blob Storage Corpus Lineage & Chunk Provenance",
        "category": "azure_search_rag",
        "source_doc": "runbooks/azure_search_rag.md",
        "tags": ["blob-storage", "lineage", "chunking", "provenance"],
        "content": (
            "Raw technical runbooks are persisted in Azure Blob Storage (container rag-corpus on Standard_LRS) as "
            "versioned JSONL before dual-indexing into Azure AI Search and Cosmos DB. Every indexed chunk preserves its "
            "immutable chunk_id, doc_id, and source_doc path so RAG answers emit verifiable inline citations like [gw-04] "
            "that trace straight back to the source blob."
        ),
    },
    # ---- 5. cosmos_diskann (8 chunks) ----
    {
        "chunk_id": "cos-01",
        "doc_id": "runbook-cosmos-diskann",
        "title": "Cosmos DB for NoSQL Lifetime Free Tier 1,000 RU/s Guardrail",
        "category": "cosmos_diskann",
        "source_doc": "runbooks/cosmos_diskann.md",
        "tags": ["cosmos-db", "free-tier", "1000-ru", "25gb"],
        "content": (
            "Azure Cosmos DB for NoSQL lifetime free tier (--enable-free-tier true, one account per subscription) "
            "provides 1,000 RU/s of provisioned throughput and 25 GB of storage free forever. To prevent accidental billing, "
            "provision container throughput at 400 RU/s (manual, never autoscale above 1,000 RU/s max) and keep total "
            "provisioned throughput across all containers in the account at or below 1,000 RU/s."
        ),
    },
    {
        "chunk_id": "cos-02",
        "doc_id": "runbook-cosmos-diskann",
        "title": "Enabling Vector Search & Full-Text Search Capabilities",
        "category": "cosmos_diskann",
        "source_doc": "runbooks/cosmos_diskann.md",
        "tags": ["EnableNoSQLVectorSearch", "EnableNoSQLFullTextSearch", "capabilities"],
        "content": (
            "Before creating a hybrid-searchable Cosmos DB NoSQL container, the account must enroll both "
            "EnableNoSQLVectorSearch and EnableNoSQLFullTextSearch capabilities. Container creation then defines four "
            "policies atomically: vectorEmbeddingPolicy (path /embedding, float32, cosine, dimensions 384), fullTextPolicy "
            "(en-US on /content and /title), vectorIndexes (type diskANN), and fullTextIndexes."
        ),
    },
    {
        "chunk_id": "cos-03",
        "doc_id": "runbook-cosmos-diskann",
        "title": "DiskANN vs QuantizedFlat vs Flat Vector Index Trade-Offs",
        "category": "cosmos_diskann",
        "source_doc": "runbooks/cosmos_diskann.md",
        "tags": ["diskann", "quantizedflat", "flat", "vector-index"],
        "content": (
            "Cosmos DB for NoSQL provides three vector index types: flat (exact brute-force kNN, 100% recall, best below "
            "5,000 vectors per partition), quantizedFlat (DiskANN-compressed brute-force, ideal up to ~50,000 vectors), "
            "and diskANN (Microsoft Research graph index delivering sub-10ms latency and low RU cost at million-to-billion "
            "vector scale). Vector policies are immutable on existing containers and require container recreation to modify."
        ),
    },
    {
        "chunk_id": "cos-04",
        "doc_id": "runbook-cosmos-diskann",
        "title": "Cosmos DB Hybrid Search Syntax with ORDER BY RANK RRF",
        "category": "cosmos_diskann",
        "source_doc": "runbooks/cosmos_diskann.md",
        "tags": ["rrf", "VectorDistance", "FullTextScore", "hybrid-query"],
        "content": (
            "Hybrid queries in Cosmos DB for NoSQL fuse vector similarity and BM25 full-text ranking via "
            "SELECT TOP 5 c.id, c.title, c.category, c.content FROM c ORDER BY RANK "
            "RRF(VectorDistance(c.embedding, @vec), FullTextScore(c.content, 'term1', 'term2')). "
            "Crucially, RRF and FullTextScore are valid only inside ORDER BY RANK (never in SELECT projections), "
            "and optional component weights like [2, 1] can bias fusion toward dense vectors over keywords."
        ),
    },
    {
        "chunk_id": "cos-05",
        "doc_id": "runbook-cosmos-diskann",
        "title": "Monitoring x-ms-request-charge RU Cost per Vector Query",
        "category": "cosmos_diskann",
        "source_doc": "runbooks/cosmos_diskann.md",
        "tags": ["x-ms-request-charge", "ru-cost", "finops", "diagnostics"],
        "content": (
            "Every Cosmos DB query response includes the x-ms-request-charge header reporting exact Request Units (RUs) "
            "consumed. Always include a TOP N clause in vector and RRF queries—omitting TOP N causes full fan-out scans "
            "that spike RU consumption and latency. Benchmarking mean and p95 RU/query alongside latency reveals true "
            "throughput headroom on the 1,000 RU/s free tier (roughly 100+ queries/sec at 8–10 RU/query)."
        ),
    },
    {
        "chunk_id": "cos-06",
        "doc_id": "runbook-cosmos-diskann",
        "title": "Partition Key Selection & Cross-Partition Vector Fan-Out",
        "category": "cosmos_diskann",
        "source_doc": "runbooks/cosmos_diskann.md",
        "tags": ["partition-key", "category", "fan-out", "cosmos-design"],
        "content": (
            "The F3 chunks container partitions documents by /category so category-scoped agent lookups execute as "
            "single-partition queries with minimal RU charge. Global cross-category benchmarks set "
            "enable_cross_partition_query=True; for high-scale multi-tenant SaaS workloads, use hierarchical partition keys "
            "such as [/tenant_id, /category] to keep each DiskANN graph localized per tenant."
        ),
    },
    {
        "chunk_id": "cos-07",
        "doc_id": "runbook-cosmos-diskann",
        "title": "Co-Locating Operational State & Embeddings in One Document",
        "category": "cosmos_diskann",
        "source_doc": "runbooks/cosmos_diskann.md",
        "tags": ["colocation", "operational-data", "rag", "cosmos-advantage"],
        "content": (
            "A primary architectural distinction between Cosmos DB NoSQL and Azure AI Search is co-location: Cosmos DB "
            "stores operational JSON state, agent conversation memory, metadata, and 384-dim embeddings in the same "
            "strongly consistent document with immediate write-to-read visibility and zero indexer lag. Azure AI Search "
            "excels at dedicated enterprise search features like linguistic analyzers, facets, and complex Lucene syntax."
        ),
    },
    {
        "chunk_id": "cos-08",
        "doc_id": "runbook-cosmos-diskann",
        "title": "Excluding /embedding/* from Standard Inverted Indexes",
        "category": "cosmos_diskann",
        "source_doc": "runbooks/cosmos_diskann.md",
        "tags": ["excludedPaths", "indexing-policy", "write-ru", "optimization"],
        "content": (
            "Always add {\"path\": \"/embedding/*\"} to excludedPaths in the Cosmos DB container indexingPolicy while "
            "keeping /embedding inside vectorIndexes. Excluding the 384-element float array from the default range index "
            "cuts document write RU cost by over 60% and reduces storage overhead dramatically without affecting DiskANN "
            "vector search accuracy."
        ),
    },
    # ---- 6. platform_observability (8 chunks) ----
    {
        "chunk_id": "obs-01",
        "doc_id": "runbook-platform-observability",
        "title": "Log Analytics 0.1 GB/day Daily Cap Guardrail",
        "category": "platform_observability",
        "source_doc": "runbooks/platform_observability.md",
        "tags": ["log-analytics", "dailyQuotaGb", "0.1gb", "cost-cap"],
        "content": (
            "Azure Monitor Log Analytics grants 5 GB/month free per billing account. To guarantee a runaway debug loop "
            "never triggers $2.76/GB overage charges, law-azsuite-free enforces dailyQuotaGb=0.1 (100 MB/day, ~3 GB/month "
            "ceiling) with 30-day interactive retention. Applications must silence verbose Azure SDK HTTP logging "
            "(azure.core.pipeline.policies.http_logging_policy at WARNING) to preserve daily quota for structured telemetry."
        ),
    },
    {
        "chunk_id": "obs-02",
        "doc_id": "runbook-platform-observability",
        "title": "KQL Queries Over ContainerAppConsoleLogs_CL and AppTraces",
        "category": "platform_observability",
        "source_doc": "runbooks/platform_observability.md",
        "tags": ["kql", "appinsights", "ContainerAppConsoleLogs_CL", "mcp"],
        "content": (
            "Operators inspect live gateway telemetry through the @azure/mcp monitor_workspace_log_query tool without "
            "leaving their IDE. Structured JSON GatewayEvent v1 lines land in ContainerAppConsoleLogs_CL (field Log_s) "
            "and OpenTelemetry spans land in AppTraces/AppRequests. Filtering with parse_json(Log_s) enables instant p95 "
            "TTFT, 429 burst counts, and safety_verdict rollups directly in KQL."
        ),
    },
    {
        "chunk_id": "obs-03",
        "doc_id": "runbook-platform-observability",
        "title": "ACA Consumption Scale-to-Zero & Cold-Start Profiling",
        "category": "platform_observability",
        "source_doc": "runbooks/platform_observability.md",
        "tags": ["aca", "scale-to-zero", "minReplicas", "cold-start"],
        "content": (
            "Azure Container Apps Consumption tier includes 180,000 vCPU-seconds, 360,000 GiB-seconds, and 2 million "
            "requests per month free. Setting minReplicas=0 and maxReplicas=2 guarantees $0 idle consumption. Expect a "
            "3-to-8 second cold start when the first HTTP request wakes a scaled-to-zero replica; keep Docker images slim "
            "(python:3.12-slim + multi-stage uv build) to minimize image pull latency."
        ),
    },
    {
        "chunk_id": "obs-04",
        "doc_id": "runbook-platform-observability",
        "title": "Key Vault RBAC-Only Secret Management & Rotation",
        "category": "platform_observability",
        "source_doc": "runbooks/platform_observability.md",
        "tags": ["key-vault", "rbac", "secrets", "kv-azsuite-rs04"],
        "content": (
            "All cloud credentials—appinsights-conn, gateway-api-key, azsql-ro-password, search-api-key, and cosmos-key—"
            "live in RBAC-only Azure Key Vault kv-azsuite-rs04 (access policies disabled). Runtime managed identities "
            "receive strictly Key Vault Secrets User (read-only), while operators hold Key Vault Secrets Officer for "
            "rotation. Never echo secret values to terminal stdout or commit .env files to git."
        ),
    },
    {
        "chunk_id": "obs-05",
        "doc_id": "runbook-platform-observability",
        "title": "Paired Statistical Significance Testing for AI Evals",
        "category": "platform_observability",
        "source_doc": "runbooks/platform_observability.md",
        "tags": ["bootstrap", "mcnemar", "permutation-test", "evaluation"],
        "content": (
            "Point estimates like '90% accuracy' are insufficient for production AI engineering decisions on 30-to-100 "
            "query eval sets. Every benchmark in azure-project-suite reports 10,000-resample bootstrap 95% confidence "
            "intervals and paired hypothesis tests—exact McNemar's test for binary outcomes (EX, Recall@k) and paired "
            "sign-flip permutation tests for continuous metrics (MRR, nDCG, latency)—to verify real gains over noise."
        ),
    },
    {
        "chunk_id": "obs-06",
        "doc_id": "runbook-platform-observability",
        "title": "RAG Groundedness, Citation Precision & Retrieval Metrics",
        "category": "platform_observability",
        "source_doc": "runbooks/platform_observability.md",
        "tags": ["groundedness", "ndcg", "mrr", "recall", "azure-ai-evaluation"],
        "content": (
            "Evaluating a RAG pipeline requires separating retrieval quality from generation fidelity. Retrieval is "
            "measured with Recall@3, Recall@5, MRR@5 (rank of first relevant hit), and nDCG@5 (graded relevance decay). "
            "Generation is scored for Groundedness (fraction of answer claims supported by retrieved context chunks) and "
            "Citation Precision (whether cited [chunk_id] references actually appear in the retrieved evidence set)."
        ),
    },
    {
        "chunk_id": "obs-07",
        "doc_id": "runbook-platform-observability",
        "title": "Multi-Tool Agent Routing Between RAG Runbooks and Live SQL MCP",
        "category": "platform_observability",
        "source_doc": "runbooks/platform_observability.md",
        "tags": ["multi-tool", "agent", "mcp", "hybrid-routing"],
        "content": (
            "Operational AI questions rarely live in a single data silo. The F3 multi-tool agent inspects intent to route "
            "queries across three paths: rag_only (architecture/runbook lookups), sql_only (live KPI aggregations via F2 "
            "MCP ask_analyst), or hybrid_sql_and_rag (pulling live SLO/cost metrics from Always-Free Azure SQL AND citing "
            "exact remediation procedures from Azure AI Search or Cosmos DB DiskANN)."
        ),
    },
    {
        "chunk_id": "obs-08",
        "doc_id": "runbook-platform-observability",
        "title": "Local 16 GB RAM & D-Drive Storage Hygiene Rules",
        "category": "platform_observability",
        "source_doc": "runbooks/platform_observability.md",
        "tags": ["hardware", "d-drive", "16gb-ram", "docker-profiles"],
        "content": (
            "Because the developer workstation has 16 GB RAM and a nearly full C: drive, all heavy caches (fastembed ONNX "
            "models, uv cache, F4 Parquet/Delta outputs, and Docker volumes) must reside on D:\\. Local streaming and "
            "batch containers in F4 (Redpanda/Flink vs PySpark) run under mutually exclusive Docker Compose profiles so "
            "host memory never exceeds safe bounds."
        ),
    },
]


def get_corpus_chunks() -> list[CorpusChunk]:
    return [CorpusChunk(**item) for item in _RAW_CHUNKS]


def export_corpus_jsonl(output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    chunks = get_corpus_chunks()
    with path.open("w", encoding="utf-8") as fh:
        for chunk in chunks:
            fh.write(json.dumps(chunk.model_dump(), ensure_ascii=False) + "\n")
    return path
