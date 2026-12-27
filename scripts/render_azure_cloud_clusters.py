r"""
Renders all 6 Free-Track Style 2 Cloud Icon Cluster diagrams (F1-F6) using official
Microsoft Azure Architecture Icons & clean dashed pastel zones.

Run with:
  D:\azure-project-suite\.cache\icons-venv\Scripts\python.exe scripts\render_azure_cloud_clusters.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.diagrams.azure_icon_kit import (
    draw_azure_service,
    draw_clean_arrow,
    draw_dashed_zone,
    draw_header,
    draw_metric_pill,
    new_canvas,
    save_azure_cluster_outputs,
)


# =====================================================================
#  F1: az-llm-gateway
# =====================================================================
def render_f1() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")
    draw_header(
        ax,
        "Project F1: az-llm-gateway — Keyless LLM Gateway & Telemetry Spine",
        "Azure Free Track (rg-azsuite-free · eastus2) · ACA Consumption (min=0, max=2) · Keyless Content Safety F0 · 0.1 GB/day Cap",
    )

    # Top-left teal zone: Online Request & Keyless Security Path
    draw_dashed_zone(ax, 0.50, 4.15, 11.75, 3.85, "Online Inference & Keyless Security Path (eastus2)", "teal")
    # Bottom-left blue zone: CI/CD Supply Chain & Observability
    draw_dashed_zone(ax, 0.50, 0.65, 11.75, 3.15, "CI/CD ($0 GHCR) & Observability", "blue")
    # Right slate panel: Governance & Shared Spine
    draw_dashed_zone(ax, 12.65, 0.65, 3.45, 7.35, "Governance &\nShared Spine", "slate", title_align="center")

    # Top zone icons
    cli = draw_azure_service(ax, 1.55, 6.55, "client", "HTTPS Client", "X-API-Key · SSE")
    aca = draw_azure_service(
        ax,
        4.65,
        6.55,
        "container_apps",
        "Container Apps: az-llm-gateway",
        "cae-azsuite-free · min=0, max=2",
        callout="401 Auth · 422 Prompt Cap · 429 Token Bucket\nSSE Streaming (TTFT=5ms, TPOT=5.2ms)",
        callout_w=3.20,
        callout_h=0.58,
    )
    cs = draw_azure_service(
        ax,
        8.25,
        6.55,
        "content_safety",
        "AI Content Safety (F0)",
        "cs-azsuite-free · 5k/mo\n5 RPS · Fail-Open",
    )
    llm = draw_azure_service(
        ax,
        11.05,
        6.55,
        "openai_foundry",
        "Foundry / OpenAI-Compat",
        "fast / strong + fallback\nMock CI mode",
    )

    # Bottom zone icons
    gh = draw_azure_service(ax, 1.65, 2.55, "github_actions", "GitHub Actions", "ruff + 12 pytest\nContainer Smoke")
    ghcr = draw_azure_service(ax, 4.15, 2.55, "docker", "GHCR Public ($0)", "No paid ACR\n:sha-9993ba7")
    uami = draw_azure_service(ax, 6.70, 2.55, "managed_identity", "Entra Managed ID", "uami-llm-gateway\nKeyless OAuth")
    kv = draw_azure_service(ax, 9.05, 2.55, "key_vault", "Azure Key Vault", "kv-azsuite-rs04\nRBAC Secrets User")
    draw_azure_service(ax, 11.20, 2.55, "log_analytics", "Log Analytics + AppIns", "law-azsuite-free\n0.1 GB/day Hard Cap")

    # Right Governance & Spine panel
    draw_azure_service(
        ax,
        14.38,
        6.10,
        "azure_monitor",
        "@azure/mcp Control Plane",
        "Read-only KQL queries\nRBAC · KV · ACA audits",
    )
    ax.plot([13.15, 15.60], [4.45, 4.45], color="#CBD5E1", linewidth=1.1)
    draw_azure_service(
        ax,
        14.38,
        3.25,
        "event_grid_topics",
        "GatewayEvent v1 Spine",
        "40 Real Live Azure Events\nFeeds F2 SQL · F4 · F5",
    )
    draw_metric_pill(
        ax,
        12.92,
        0.92,
        2.92,
        0.74,
        "Live Verified ($0 Idle)",
        "401 · 422 · 429 burst (13/5)\nF0 fail-open · endpoints cleaned",
        border="#0D9488",
        title_color="#0F766E",
    )

    # Arrows
    draw_clean_arrow(ax, [cli["right"], aca["left"]], label="HTTPS + Key", label_pos=(3.05, 6.76))
    draw_clean_arrow(ax, [aca["right"], cs["left"]], label="Entra Token", label_pos=(6.45, 6.76), color="#0F766E")
    draw_clean_arrow(ax, [cs["right"], llm["left"]], label="allow / bypass", label_pos=(9.65, 6.76), color="#2563EB")

    draw_clean_arrow(ax, [gh["right"], ghcr["left"]], label="push", label_pos=(2.90, 2.75))
    draw_clean_arrow(ax, [(4.35, 3.08), (4.35, 4.86)], label="image pull", label_pos=(3.60, 3.98), color="#2563EB", dashed=True, label_bg=True)
    draw_clean_arrow(ax, [uami["right"], kv["left"]], label="RBAC", label_pos=(7.88, 2.75), color="#0F766E")
    draw_clean_arrow(ax, [(6.70, 3.08), (6.70, 4.90), (8.25, 4.90), (8.25, 5.25)], label="Cognitive User", label_pos=(7.52, 4.65), color="#0F766E", dashed=True)
    draw_clean_arrow(ax, [(5.45, 4.86), (5.45, 3.98), (11.20, 3.98), (11.20, 3.08)], label="OTel + JSON Logs", label_pos=(9.40, 3.98), color="#7C3AED", label_bg=True)
    draw_clean_arrow(ax, [(11.80, 2.55), (12.42, 2.55), (12.42, 6.10), (13.82, 6.10)], color="#64748B", dashed=True)

    nodes_meta = [
        {"id": "aca", "title": "az-llm-gateway (Container Apps)", "source_file": "az-llm-gateway/app/main.py", "explanation": "Consumption scale-to-zero FastAPI LLM gateway."},
        {"id": "cs", "title": "Azure AI Content Safety (F0)", "source_file": "az-llm-gateway/app/services/safety.py", "explanation": "Keyless Entra Managed Identity safety check with 5 RPS fail-open."},
        {"id": "kv", "title": "Azure Key Vault (RBAC)", "source_file": "az-llm-gateway/scripts/setup_azure_free.ps1", "explanation": "RBAC-only Key Vault storing gateway-api-key and appinsights-conn."},
        {"id": "law", "title": "Log Analytics (0.1 GB/day Cap)", "source_file": "az-llm-gateway/app/core/logging.py", "explanation": "Hard daily ingestion cap protecting the 5 GB/mo free allowance."},
    ]
    save_azure_cluster_outputs(
        fig,
        REPO_ROOT / "az-llm-gateway" / "docs" / "diagrams",
        "f1_cloud_icon_clusters",
        html_title="F1: az-llm-gateway — Azure Official Icon Topology",
        html_subtitle="ACA Consumption + Keyless Entra Content Safety F0 + Key Vault RBAC + 0.1 GB/day Log Analytics",
        nodes=nodes_meta,
    )


# =====================================================================
#  F2: az-sql-analyst
# =====================================================================
def render_f2() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")
    draw_header(
        ax,
        "Project F2: az-sql-analyst — Guarded Text-to-SQL & Custom Read-Only MCP Server",
        "Azure Free Track (rg-azsuite-free · centralus SQL + eastus2 KV) · Serverless AutoPause ($0) · sqlglot AST Guard · db_datareader",
    )

    draw_dashed_zone(ax, 0.50, 4.15, 11.75, 3.85, "Live Guarded Text-to-SQL & Always-Free Azure SQL Path", "teal")
    draw_dashed_zone(ax, 0.50, 0.65, 11.75, 3.15, "Local CI Spine & RBAC Key Vault", "blue")
    draw_dashed_zone(ax, 12.65, 0.65, 3.45, 7.35, "Statistical Evals &\nMCP Operations", "slate", title_align="center")

    # Top zone icons
    cli = draw_azure_service(ax, 1.55, 6.55, "client", "AI Client / F3 Agent", "Streamable HTTP\n/mcp & /v1/ask")
    svc = draw_azure_service(
        ax,
        4.65,
        6.55,
        "python",
        "FastAPI + MCP v2 Server",
        "az-sql-analyst (/livez, /readyz)",
        callout="SQLGuard (sqlglot T-SQL AST)\nSingle SELECT/WITH · Allowlist · TOP(N) Cap",
        callout_w=3.20,
        callout_h=0.58,
    )
    sqls = draw_azure_service(
        ax,
        8.20,
        6.55,
        "sql_server",
        "Azure SQL Server",
        "sql-azsuite-cus-rs04\nTLS 1.2 · db_datareader RO",
    )
    sqldb = draw_azure_service(
        ax,
        11.00,
        6.55,
        "sql_db",
        "Azure SQL Free Serverless",
        "sqldb-azsuite-analyst\nGP_S_Gen5_2 · AutoPause",
        callout="100 F1 Events + 3 Dims\nDELETE Verified Denied",
        callout_w=2.15,
        callout_h=0.52,
    )

    # Bottom zone icons
    f1 = draw_azure_service(ax, 1.75, 2.55, "event_grid_topics", "F1 Live JSONL", "40 Live Azure Events\n+ 60 Replay Rows")
    sqli = draw_azure_service(ax, 4.55, 2.55, "sql_generic", "SQLite Dev / CI", "T-SQL -> SQLite\n30q Eval & 24 pytest")
    kv = draw_azure_service(ax, 7.80, 2.55, "key_vault", "Azure Key Vault (eastus2)", "kv-azsuite-rs04 (RBAC)\nazsql-ro-password")
    entra = draw_azure_service(ax, 10.65, 2.55, "rbac_roles", "Least-Privilege Auth", "sql_analyst_ro\ndb_datareader ONLY")

    # Right Governance & Evals panel
    draw_azure_service(
        ax,
        14.38,
        6.10,
        "azure_ml",
        "30-Query Paired Evals",
        "schema_linked_repair: 95.8% EX\nvs baseline 41.7% (+54.2 pp)",
    )
    ax.plot([13.15, 15.60], [4.45, 4.45], color="#CBD5E1", linewidth=1.1)
    draw_azure_service(
        ax,
        14.38,
        3.25,
        "azure_monitor",
        "@azure/mcp & Learn MCP",
        "Verified AutoPause Free Limit\n& SQL Capabilities API (centralus)",
    )
    draw_metric_pill(
        ax,
        12.92,
        0.92,
        2.92,
        0.74,
        "McNemar p = 0.000244",
        "100% (6/6) Injection Block\nAuto-resume retry 40613/40197",
        border="#2563EB",
        title_color="#1D4ED8",
    )

    # Arrows
    draw_clean_arrow(ax, [cli["right"], svc["left"]], label="MCP / HTTP", label_pos=(3.05, 6.76))
    draw_clean_arrow(ax, [svc["right"], sqls["left"]], label="TLS 1.2 (1433)", label_pos=(6.45, 6.76), color="#0F766E")
    draw_clean_arrow(ax, [sqls["right"], sqldb["left"]], label="SELECT", label_pos=(9.60, 6.76), color="#2563EB")

    draw_clean_arrow(ax, [f1["right"], sqli["left"]], label="seed", label_pos=(3.15, 2.75))
    draw_clean_arrow(ax, [(4.55, 3.08), (4.55, 4.86)], label="local CI", label_pos=(3.82, 3.98), color="#0F766E", dashed=True, label_bg=True)
    draw_clean_arrow(ax, [(7.80, 3.08), (7.80, 3.98), (5.30, 3.98), (5.30, 4.86)], label="RO creds", label_pos=(6.55, 3.98), color="#16A34A", dashed=True, label_bg=True)
    draw_clean_arrow(ax, [kv["right"], entra["left"]], label="grants", label_pos=(9.22, 2.75), color="#16A34A")
    draw_clean_arrow(ax, [(10.65, 3.08), (10.65, 4.82)], label="RO Auth", label_pos=(9.95, 3.98), color="#16A34A", dashed=True, label_bg=True)

    nodes_meta = [
        {"id": "mcp", "title": "FastAPI + Custom MCP v2 Server", "source_file": "az-sql-analyst/app/mcp_server.py", "explanation": "Read-only MCP tools guarded by sqlglot T-SQL AST validator."},
        {"id": "sqldb", "title": "sqldb-azsuite-analyst (Always-Free)", "source_file": "az-sql-analyst/scripts/setup_azure_sql_free.ps1", "explanation": "GP_S_Gen5_2 with useFreeLimit=true and AutoPause exhaustion behavior."},
        {"id": "kv", "title": "kv-azsuite-rs04 (RBAC Key Vault)", "source_file": "az-sql-analyst/scripts/load_azure_sql.py", "explanation": "Holds azsql-ro-password for db_datareader least-privilege access."},
    ]
    save_azure_cluster_outputs(
        fig,
        REPO_ROOT / "az-sql-analyst" / "docs" / "diagrams",
        "f2_cloud_icon_clusters",
        html_title="F2: az-sql-analyst — Azure Official Icon Topology",
        html_subtitle="Guarded Text-to-SQL + Custom MCP v2 + Always-Free Azure SQL Serverless AutoPause",
        nodes=nodes_meta,
    )


# =====================================================================
#  F3: az-rag-agent
# =====================================================================
def render_f3() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")
    draw_header(
        ax,
        "Project F3: az-rag-agent — $0 2-Way Vector Benchmark & Multi-Tool Agent",
        "Azure Free Track (rg-azsuite-free) · AI Search Free (HNSW+BM25) vs Cosmos DB Free (DiskANN+BM25) · Live F2 Azure SQL MCP",
    )

    draw_dashed_zone(ax, 0.50, 4.15, 11.75, 3.85, "Blob Lineage & Dual Free-Tier Vector Indexing ($0)", "teal")
    draw_dashed_zone(ax, 0.50, 0.65, 11.75, 3.15, "Multi-Tool Hybrid Agent (F3 + F2)", "blue")
    draw_dashed_zone(ax, 12.65, 0.65, 3.45, 7.35, "Paired Benchmark &\nMCP Governance", "slate", title_align="center")

    # Top zone icons
    blob = draw_azure_service(ax, 1.55, 6.55, "blob_storage", "Azure Blob Storage", "stazsuiters04 / rag-corpus\n48 Chunks (32 KB)")
    emb = draw_azure_service(
        ax,
        4.55,
        6.55,
        "python",
        "BGE-Small ONNX ($0)",
        "BAAI/bge-small-en-v1.5\n384-dim · D:\\ Cache",
        callout="Dual-Index Ingestion · Same 384-dim Vectors\nZero Embedding API Cost",
        callout_w=2.95,
        callout_h=0.54,
    )
    srch = draw_azure_service(
        ax,
        8.05,
        6.55,
        "ai_search",
        "Azure AI Search Free",
        "srch-azsuite-rs04 (centralus)\nSKU: free · 50 MB cap",
        callout="HNSW + BM25 Native RRF\n91.3% nDCG@5 · 281 ms p95",
        callout_w=2.35,
        callout_h=0.54,
    )
    draw_azure_service(
        ax,
        10.90,
        6.55,
        "cosmos_db",
        "Azure Cosmos DB Free",
        "cosmos-azsuite-rs04 (eastus2)\n1,000 RU/s · 25 GB · 400 RU",
        callout="DiskANN + FullText RRF\n89.8% nDCG@5 · 4.59/20.9 RU",
        callout_w=2.35,
        callout_h=0.54,
    )

    # Bottom zone icons
    usr = draw_azure_service(ax, 1.55, 2.55, "user", "SRE / Operator", "POST /v1/agent/ask\n/v1/retrieve")
    agent = draw_azure_service(
        ax,
        4.65,
        2.55,
        "api_connections",
        "F3 Multi-Tool Agent",
        "Intent Router · Citations",
        callout="hybrid_sql_and_rag -> [F2-SQL] + [gw-01..07]\nGroundedness: 1.00 · Citation Precision: 1.00",
        callout_w=3.20,
        callout_h=0.54,
    )
    f2sql = draw_azure_service(ax, 8.20, 2.55, "sql_db", "Live F2 Azure SQL", "sqldb-azsuite-analyst\nvia F2 SQLGuard /mcp")
    draw_azure_service(ax, 10.90, 2.55, "key_vault", "Azure Key Vault", "kv-azsuite-rs04 (RBAC)\nsearch-key · cosmos-key")

    # Right panel
    draw_azure_service(
        ax,
        14.38,
        6.10,
        "azure_ml",
        "36-Query 2-Way Evals",
        "10k Paired Permutations\nVector Parity: 88.5% exact",
    )
    ax.plot([13.15, 15.60], [4.45, 4.45], color="#CBD5E1", linewidth=1.1)
    draw_azure_service(
        ax,
        14.38,
        3.25,
        "azure_monitor",
        "@azure/mcp Verification",
        "search_index_get (8 fields)\nstorage_blob_container_get",
    )
    draw_metric_pill(
        ax,
        12.92,
        0.92,
        2.92,
        0.74,
        "Search 9x Faster (p<0.0001)",
        "281ms vs 2,674ms hybrid RRF\nCosmos: 500x storage (25 GB)",
        border="#7C3AED",
        title_color="#6D28D9",
    )

    # Arrows
    draw_clean_arrow(ax, [blob["right"], emb["left"]], label="JSONL", label_pos=(3.05, 6.76))
    draw_clean_arrow(ax, [emb["right"], srch["left"]], label="index 48", label_pos=(6.30, 6.76), color="#0F766E")
    draw_clean_arrow(ax, [(4.55, 7.08), (4.55, 7.52), (10.90, 7.52), (10.90, 7.08)], label="upsert 48 (400 RU/s)", label_pos=(7.75, 7.66), color="#7C3AED")

    draw_clean_arrow(ax, [usr["right"], agent["left"]], label="Question", label_pos=(3.05, 2.76))
    draw_clean_arrow(ax, [agent["right"], f2sql["left"]], label="Live SQL Tool", label_pos=(6.45, 2.76), color="#0F766E")
    draw_clean_arrow(ax, [(4.65, 3.08), (4.65, 3.98), (8.05, 3.98), (8.05, 4.82)], label="Hybrid RRF", label_pos=(6.35, 3.98), color="#2563EB", label_bg=True)
    draw_clean_arrow(ax, [(8.05, 3.98), (10.90, 3.98), (10.90, 4.82)], color="#7C3AED", dashed=True)
    draw_clean_arrow(ax, [(10.90, 3.08), (10.90, 3.48), (5.38, 3.48), (5.38, 2.95)], label="KV API Keys", label_pos=(8.20, 3.62), color="#16A34A", dashed=True)

    nodes_meta = [
        {"id": "srch", "title": "srch-azsuite-rs04 (AI Search Free)", "source_file": "az-rag-agent/app/services/retrievers.py", "explanation": "HNSW + BM25 native RRF (91.3% nDCG@5, 281 ms p95, 50 MB Free cap)."},
        {"id": "cos", "title": "cosmos-azsuite-rs04 (Cosmos DB Free)", "source_file": "az-rag-agent/app/services/retrievers.py", "explanation": "DiskANN + FullTextScore RRF (89.8% nDCG@5, 4.59 RU vector / 20.86 RU hybrid)."},
        {"id": "agent", "title": "F3 Multi-Tool Agent", "source_file": "az-rag-agent/app/services/agent.py", "explanation": "Joins live F2 Always-Free Azure SQL rows with cited F3 RAG runbooks."},
    ]
    save_azure_cluster_outputs(
        fig,
        REPO_ROOT / "az-rag-agent" / "docs" / "diagrams",
        "f3_cloud_icon_clusters",
        html_title="F3: az-rag-agent — Azure Official Icon Topology",
        html_subtitle="Azure Blob + AI Search Free (HNSW) vs Cosmos DB Free (DiskANN) + Live F2 SQL Agent",
        nodes=nodes_meta,
    )


# =====================================================================
#  F4: streamlab
# =====================================================================
def render_f4() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")
    draw_header(
        ax,
        "Project F4: streamlab — Local Streaming & Delta Lakehouse Primitives (D:\\)",
        "Free Local Track ($0) · Redpanda Kafka API · Per-Partition 30s Watermarks · Delta ACID Time-Travel · 0-Drift Reconciliation",
    )

    draw_dashed_zone(ax, 0.50, 4.15, 11.75, 3.85, "Profile 'broker' / 'stream': Redpanda & Event-Time Processing", "teal")
    draw_dashed_zone(ax, 0.50, 0.65, 11.75, 3.15, "Profile 'batch': Bronze -> Silver -> Gold Delta (D:\\)", "blue", title_x=2.35)
    draw_dashed_zone(ax, 12.65, 0.65, 3.45, 7.35, "Reconciliation &\nCloud Parity", "slate", title_align="center")

    # Top zone icons
    src = draw_azure_service(ax, 1.55, 6.55, "event_grid_topics", "F1 Live Replay", "40 Real F1 Events\n+ 536 Burst/Late/Dup")
    rp = draw_azure_service(ax, 4.35, 6.55, "kafka", "Redpanda Broker", "localhost:19092 (Docker)\n3 Route Partitions")
    flk = draw_azure_service(
        ax,
        7.75,
        6.55,
        "flink",
        "Event-Time Stream Engine",
        "Flink 1.20 Semantics + SQL DDL",
        callout="Per-Partition 30s Watermark · 26 1m Windows\nCrash Checkpoint Recovery · 30/30 Deduped",
        callout_w=3.20,
        callout_h=0.58,
    )
    dlq = draw_azure_service(ax, 11.00, 6.55, "api_connections", "KPIs & Late DLQ", "gateway.kpis.1m (26)\ngateway.events.late (16)")

    # Bottom zone icons
    brz = draw_azure_service(ax, 1.65, 2.55, "adls", "Bronze Delta (D:\\)", "576 Validated Rows\nPartitioned (date, route)")
    slv = draw_azure_service(
        ax,
        4.85,
        2.55,
        "spark",
        "Silver Delta (ACID)",
        "556 Deduplicated Rows\nv0=444 -> v3=556",
        callout="DuckDB + deltalake Rust + PySpark Job\nTPS & TTFT SLO Breach Enrichment",
        callout_w=2.95,
        callout_h=0.52,
    )
    gld = draw_azure_service(ax, 8.25, 2.55, "azure_workbooks", "Gold KPIs & FinOps", "26 1m KPI Windows\n13 Dataset Rollups")
    f5s = draw_azure_service(ax, 11.00, 2.55, "azure_ml", "F5 Feature Spine", "router_training_features\n556 ML Rows -> F5")

    # Right panel
    draw_azure_service(
        ax,
        14.38,
        6.10,
        "azure_monitor",
        "Stream-vs-Batch Proof",
        "540 == 540 On-Time Events\nUSD 0.511522 Exact Match",
    )
    ax.plot([13.15, 15.60], [4.45, 4.45], color="#CBD5E1", linewidth=1.1)
    draw_azure_service(
        ax,
        14.38,
        3.25,
        "event_hubs",
        "P1 Azure Cloud Parity",
        "Event Hubs Kafka Endpoint\n+ ADLS Gen2 + Databricks",
    )
    draw_metric_pill(
        ax,
        12.92,
        0.92,
        2.92,
        0.74,
        "Zero-Drift Verified (D:\\)",
        "0 Event Drift · USD 0.000000\nRedpanda torn down (0 idle RAM)",
        border="#0D9488",
        title_color="#0F766E",
    )

    # Arrows
    draw_clean_arrow(ax, [src["right"], rp["left"]], label="576 evt", label_pos=(2.95, 6.76))
    draw_clean_arrow(ax, [rp["right"], flk["left"]], label="consume", label_pos=(6.00, 6.76), color="#0F766E")
    draw_clean_arrow(ax, [flk["right"], dlq["left"]], label="emit", label_pos=(9.40, 6.76), color="#2563EB")

    draw_clean_arrow(ax, [(4.35, 5.18), (4.35, 3.98), (1.65, 3.98), (1.65, 3.08)], label="Bronze ingest", label_pos=(3.00, 3.98), color="#7C3AED", label_bg=True)
    draw_clean_arrow(ax, [brz["right"], slv["left"]], label="dedup", label_pos=(3.20, 2.75), color="#2563EB")
    draw_clean_arrow(ax, [slv["right"], gld["left"]], label="rollup", label_pos=(6.55, 2.75), color="#2563EB")
    draw_clean_arrow(ax, [gld["right"], f5s["left"]], label="export", label_pos=(9.62, 2.75), color="#0F766E")
    draw_clean_arrow(ax, [(11.55, 6.55), (12.42, 6.55), (12.42, 6.10), (13.82, 6.10)], color="#16A34A", dashed=True)
    draw_clean_arrow(ax, [(8.25, 3.08), (8.25, 3.98), (12.42, 3.98), (12.42, 6.10)], color="#16A34A", dashed=True, head=False)

    nodes_meta = [
        {"id": "rp", "title": "Redpanda Kafka Broker", "source_file": "streamlab/docker-compose.yml", "explanation": "Single-node Kafka broker on localhost:19092 with WAL on D:\\."},
        {"id": "flk", "title": "Stateful Event-Time Processor", "source_file": "streamlab/app/stream_processor.py", "explanation": "Per-partition 30s watermarks, crash-recovery checkpoints, and late side output."},
        {"id": "slv", "title": "Delta Lake Medallion", "source_file": "streamlab/app/lakehouse_batch.py", "explanation": "Bronze/Silver/Gold Delta ACID tables with 0-drift reconciliation."},
    ]
    save_azure_cluster_outputs(
        fig,
        REPO_ROOT / "streamlab" / "docs" / "diagrams",
        "f4_cloud_icon_clusters",
        html_title="F4: streamlab — Official Icon Streaming & Lakehouse Topology",
        html_subtitle="Redpanda + Flink Watermark Semantics + Delta Lake ACID Medallion on D:\\",
        nodes=nodes_meta,
    )


# =====================================================================
#  F5: lakehouse-router-ds
# =====================================================================
def render_f5() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")
    draw_header(
        ax,
        "Project F5: lakehouse-router-ds — Calibrated Cost-Sensitive LLM Router & Databricks Pack",
        "Free Track ($0) · F4 Gold Spine -> LogReg / LightGBM / BGE-MLP + Platt Calibration + SHAP + MLflow -> P2 Serving",
    )

    draw_dashed_zone(ax, 0.50, 4.15, 11.75, 3.85, "Lakehouse Feature Engineering & 3-Family Calibrated Training", "teal")
    draw_dashed_zone(ax, 0.50, 0.65, 11.75, 3.15, "Databricks Free Pack & P2 Serving Handoff", "blue", title_align="right")
    draw_dashed_zone(ax, 12.65, 0.65, 3.45, 7.35, "SHAP & Cost-Quality\nPareto Frontier", "slate", title_align="center")

    # Top zone icons
    f4in = draw_azure_service(ax, 1.75, 6.55, "adls", "F4 Gold +\n1,200 Prompts", "556 Spine Priors\n60/20/20 Group Split")
    ml = draw_azure_service(
        ax,
        4.75,
        6.55,
        "azure_ml",
        "3-Family Router Trainer",
        "LogReg · LightGBM · BGE MLP",
        callout="Zero sha256 Leakage · 384-dim BGE-Small\nAUC: 0.836 · Brier: 0.1555",
        callout_w=3.05,
        callout_h=0.56,
    )
    cal = draw_azure_service(
        ax,
        8.15,
        6.55,
        "python",
        "Platt vs Isotonic Calib",
        "240-Row Held-Out Fold\nLightGBM ECE: 0.0388",
    )
    mlf = draw_azure_service(ax, 11.00, 6.55, "mlflow", "MLflow 3.19 Tracking", "D:\\mlruns Experiment Store\nParams · Metrics · Manifest", icon_bg="#0F172A")

    # Bottom zone icons
    draw_azure_service(
        ax,
        2.05,
        2.55,
        "databricks",
        "Databricks Free Pack",
        "Serverless PySpark\nLakeflow SQL + 2XS WH",
        callout="f5_router_lakehouse_notebook.py\nlakeflow_medallion.sql",
        callout_w=2.70,
        callout_h=0.50,
    )
    art = draw_azure_service(ax, 5.55, 2.55, "blob_container", "Router Model Artifact", "calibrated_router.joblib\nLightGBM + Platt (tau=0.46)")
    aks = draw_azure_service(ax, 8.65, 2.55, "aks", "P2 AKS vLLM / Foundry", "Sub-1ms CPU Router\nShadow & A/B Serving")
    oai = draw_azure_service(ax, 11.15, 2.55, "openai_foundry", "Fast vs Strong Tiers", "gpt-4o-mini (49%)\ngpt-4o (51%)")

    # Right panel
    draw_azure_service(
        ax,
        14.38,
        6.10,
        "azure_monitor",
        "SHAP TreeExplainer",
        "#1 constraint_count (1.273)\n#2 prompt_chars · code_ratio",
    )
    ax.plot([13.15, 15.60], [4.45, 4.45], color="#CBD5E1", linewidth=1.1)
    draw_azure_service(
        ax,
        14.38,
        3.25,
        "azure_workbooks",
        "Pareto Operating Point",
        "95.1% Quality Retained\nUSD 1.06 vs 1.91 / 1k reqs",
    )
    draw_metric_pill(
        ax,
        12.92,
        0.92,
        2.92,
        0.74,
        "-44.4% Cost Savings",
        "Platt cut ECE 48% (0.074->0.039)\n3 high-DPI DS plots verified",
        border="#2563EB",
        title_color="#1D4ED8",
    )

    # Arrows
    draw_clean_arrow(ax, [f4in["right"], ml["left"]], label="features", label_pos=(3.20, 6.76))
    draw_clean_arrow(ax, [ml["right"], cal["left"]], label="calib fold", label_pos=(6.45, 6.76), color="#0F766E")
    draw_clean_arrow(ax, [cal["right"], mlf["left"]], label="log runs", label_pos=(9.58, 6.76), color="#2563EB")

    draw_clean_arrow(ax, [(1.75, 5.05), (1.75, 3.98), (2.05, 3.98), (2.05, 3.08)], label="UC Volume", label_pos=(1.10, 3.98), color="#7C3AED", dashed=True, label_bg=True)
    draw_clean_arrow(ax, [(8.15, 5.18), (8.15, 3.98), (5.55, 3.98), (5.55, 3.08)], label="export joblib", label_pos=(6.85, 3.98), color="#0F766E", label_bg=True)
    draw_clean_arrow(ax, [art["right"], aks["left"]], label="load <1ms", label_pos=(7.10, 2.75), color="#2563EB")
    draw_clean_arrow(ax, [aks["right"], oai["left"]], label="route", label_pos=(9.90, 2.75), color="#0F766E")
    draw_clean_arrow(ax, [(11.58, 6.55), (12.42, 6.55), (12.42, 6.10), (13.82, 6.10)], color="#64748B", dashed=True)

    nodes_meta = [
        {"id": "ml", "title": "3-Family Calibrated Router Trainer", "source_file": "lakehouse-router-ds/app/train_and_eval.py", "explanation": "LogReg, LightGBM, and 384-dim BGE-Small MLP with Platt/Isotonic calibration."},
        {"id": "dbx", "title": "Databricks Free Edition Export Pack", "source_file": "lakehouse-router-ds/databricks/f5_router_lakehouse_notebook.py", "explanation": "Serverless PySpark + Lakeflow SQL + 2X-Small SQL Warehouse queries."},
        {"id": "art", "title": "Calibrated Router Artifact", "source_file": "lakehouse-router-ds/app/router_inference.py", "explanation": "LightGBM + Platt (tau=0.46) retaining 95.1% quality at -44.4% cost."},
    ]
    save_azure_cluster_outputs(
        fig,
        REPO_ROOT / "lakehouse-router-ds" / "docs" / "diagrams",
        "f5_cloud_icon_clusters",
        html_title="F5: lakehouse-router-ds — Azure & Databricks Official Icon Topology",
        html_subtitle="Calibrated Cost-Sensitive LLM Router + SHAP + Pareto Frontier + Databricks Free Export",
        nodes=nodes_meta,
    )


# =====================================================================
#  F6: az-platform-iac
# =====================================================================
def render_f6() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")
    draw_header(
        ax,
        "Project F6: az-platform-iac — Modular Bicep IaC, OIDC what-if & Read-Only Ops",
        "Azure Free Track (rg-azsuite-free) · Bicep v0.50.24 (5 Modules) · Zero-Secret GitHub OIDC · Azure Policy · 8/8 Live Audit PASS",
    )

    draw_dashed_zone(ax, 0.50, 4.15, 11.75, 3.85, "Passwordless GitHub OIDC CI/CD & Modular Bicep Deployment Path", "teal")
    draw_dashed_zone(ax, 0.50, 0.65, 11.75, 3.15, "Codified Free-Track Stack (rg-azsuite-free)", "blue")
    draw_dashed_zone(ax, 12.65, 0.65, 3.45, 7.35, "Policy Guardrails &\nRead-Only Ops", "slate", title_align="center")

    # Top zone icons
    gha = draw_azure_service(
        ax,
        1.65,
        6.55,
        "github_actions",
        "GitHub Actions OIDC",
        "PR what-if & Mon Cron\nid-token: write ($0)",
    )
    entra = draw_azure_service(
        ax,
        4.60,
        6.55,
        "entra_id",
        "Microsoft Entra ID",
        "uami-gh-oidc-ci (Reader)\nZero Stored Secrets",
        callout="ADR-001: OIDC + GitHub Env Approval Gate\nReplaces Paid Entra P2 PIM on Free Track",
        callout_w=3.15,
        callout_h=0.54,
    )
    bicep = draw_azure_service(
        ax,
        8.15,
        6.55,
        "bicep_arm",
        "Modular Bicep (5 Mods)",
        "main.bicep · v0.50.24\n0 Errors · 0 Warnings",
        callout="Live ARM what-if: Succeeded\nproviderNoRbac · 0 Deletes",
        callout_w=2.45,
        callout_h=0.52,
    )
    rg = draw_azure_service(ax, 11.00, 6.55, "resource_group", "rg-azsuite-free", "12 Live Resources\nStrict Free Isolation")

    # Bottom zone icons (the codified F1-F3 services!)
    draw_azure_service(ax, 1.50, 2.55, "log_analytics", "LAW + AppInsights", "0.1 GB/day Cap\n30d Retention")
    draw_azure_service(ax, 3.70, 2.55, "key_vault", "Key Vault + UAMI", "kv-azsuite-rs04\nRBAC Only")
    draw_azure_service(ax, 5.95, 2.55, "aca_env", "ACA Environment", "cae-azsuite-free\nConsumption $0")
    draw_azure_service(ax, 8.20, 2.55, "sql_db", "Azure SQL Free", "centralus\nAutoPause Cap")
    draw_azure_service(ax, 10.65, 2.55, "ai_search", "Search + Cosmos + Blob", "Free SKU · 400 RU\nTLS 1.2 Private")

    # Right Governance & Read-Only Ops panel
    draw_azure_service(
        ax,
        14.38,
        6.10,
        "azure_policy",
        "Azure Policy Guardrails",
        "Tenant: sys.mfa-delete\nCustom: Deny Blob/Paid SKU",
    )
    ax.plot([13.15, 15.60], [4.45, 4.45], color="#CBD5E1", linewidth=1.1)
    draw_azure_service(
        ax,
        14.38,
        3.25,
        "python",
        "Read-Only Ops Auditor",
        "Allowlisted GET/show only\n10/10 pytest · Writes Blocked",
    )
    draw_metric_pill(
        ax,
        12.92,
        0.92,
        2.92,
        0.74,
        "Live Audit: 8/8 PASS",
        "FREE-01..05 · SEC-01..02 · ISO-01\n0 Paid-Track Leakage",
        border="#16A34A",
        title_color="#15803D",
    )

    # Arrows
    draw_clean_arrow(ax, [gha["right"], entra["left"]], label="JWT OIDC", label_pos=(3.12, 6.76))
    draw_clean_arrow(ax, [entra["right"], bicep["left"]], label="Bearer Token", label_pos=(6.35, 6.76), color="#0F766E")
    draw_clean_arrow(ax, [bicep["right"], rg["left"]], label="what-if", label_pos=(9.58, 6.76), color="#2563EB")

    # RG governs bottom services
    draw_clean_arrow(ax, [(11.00, 5.18), (11.00, 3.98), (5.95, 3.98), (5.95, 3.08)], label="codifies 5 Bicep modules", label_pos=(8.45, 3.98), color="#2563EB", label_bg=True)
    draw_clean_arrow(ax, [(11.55, 6.55), (12.42, 6.55), (12.42, 6.10), (13.82, 6.10)], color="#7C3AED", dashed=True)
    draw_clean_arrow(ax, [(13.82, 3.25), (12.42, 3.25), (12.42, 2.55), (11.25, 2.55)], label="read-only", label_pos=(13.10, 3.45), color="#16A34A", dashed=True, label_bg=True)

    nodes_meta = [
        {"id": "bicep", "title": "Modular Bicep Stack", "source_file": "az-platform-iac/infra/main.bicep", "explanation": "5-module Bicep template verified via live ARM what-if."},
        {"id": "policy", "title": "Azure Policy Guardrails", "source_file": "az-platform-iac/infra/policies/free_track_guardrails.bicep", "explanation": "Denies public blob access & paid Search SKUs; audits non-RBAC Key Vaults."},
        {"id": "ops", "title": "Read-Only Ops Auditor", "source_file": "az-platform-iac/ops_agent/auditor.py", "explanation": "Enforces 8 live Free-Track controls with hard-blocked mutating verbs."},
    ]
    save_azure_cluster_outputs(
        fig,
        REPO_ROOT / "az-platform-iac" / "docs" / "diagrams",
        "f6_cloud_icon_clusters",
        html_title="F6: az-platform-iac — Azure Official Icon Topology",
        html_subtitle="Modular Bicep + GitHub OIDC what-if + Azure Policy + Read-Only Ops Auditor",
        nodes=nodes_meta,
    )


BUILDERS = {
    "f1": render_f1,
    "f2": render_f2,
    "f3": render_f3,
    "f4": render_f4,
    "f5": render_f5,
    "f6": render_f6,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Render official Azure icon Cloud Cluster diagrams for F1-F6")
    parser.add_argument("--projects", nargs="+", default=list(BUILDERS.keys()), choices=list(BUILDERS.keys()))
    args = parser.parse_args()
    for key in args.projects:
        BUILDERS[key]()


if __name__ == "__main__":
    main()
