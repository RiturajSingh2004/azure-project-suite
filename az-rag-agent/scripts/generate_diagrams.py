"""
Generate publication-grade architecture & sequence diagrams for Project F3 (az-rag-agent)
using the system-architecture-diagrams skill (diagram_kit.py).

Outputs (under az-rag-agent/docs/diagrams/):
  1. f3_cloud_icon_clusters.{png,svg,html} — Style 2: Cloud Icon Clusters
  2. f3_bytebytego_flow.{png,svg,html}     — Style 3: ByteByteGo Illustrated Icon Flow
  3. f3_multitool_sequence.{png,svg}       — Style 5: Sequence Diagram (F3 RAG + F2 SQL MCP)
"""

from __future__ import annotations

import os
import sys

from matplotlib.patches import FancyBboxPatch

SKILL_SCRIPTS = (
    r"C:\Users\Rituraj Singh\.gemini\antigravity\brain"
    r"\53148de5-f841-451e-a774-ba9a9658bd26\scratch\push-diagrams"
    r"\skills\skills\system-architecture-diagrams\scripts"
)
if os.path.isdir(SKILL_SCRIPTS):
    sys.path.insert(0, SKILL_SCRIPTS)

from diagram_kit import (  # noqa: E402
    draw_activation_bar,
    draw_bbg_arrow,
    draw_bbg_cylinder,
    draw_bbg_group,
    draw_bbg_node,
    draw_bbg_step_label,
    draw_brand_logo,
    draw_cloud_cluster,
    draw_cloud_tile,
    draw_lifeline,
    draw_ortho_connector,
    draw_seq_frame,
    draw_seq_message,
    export_interactive_html,
    new_canvas,
    save_canvas,
)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT_ROOT, "docs", "diagrams")
os.makedirs(OUT_DIR, exist_ok=True)


def _save_all(
    fig,
    stem: str,
    *,
    bg: str,
    html_title: str | None = None,
    html_subtitle: str = "",
    nodes: list[dict] | None = None,
) -> None:
    png_path = os.path.join(OUT_DIR, f"{stem}.png")
    svg_path = os.path.join(OUT_DIR, f"{stem}.svg")
    fig.savefig(svg_path, format="svg", facecolor=bg, bbox_inches="tight", pad_inches=0.18)
    if html_title:
        html_path = os.path.join(OUT_DIR, f"{stem}.html")
        export_interactive_html(
            fig,
            html_path,
            title=html_title,
            subtitle=html_subtitle,
            nodes=nodes or [],
            bg=bg,
        )
    save_canvas(fig, png_path, bg=bg, dpi=300)
    print(f"[OK] Saved {png_path} (+ .svg" + (" + .html)" if html_title else ")"))


# =====================================================================
#  1. STYLE 2 — CLOUD ICON CLUSTERS (Dual Free-Tier Vector Topology)
# =====================================================================
def build_cloud_icon_clusters() -> None:
    fig, ax = new_canvas(16.6, 9.5, bg="#FFFFFF")

    ax.text(
        8.30,
        9.08,
        "F3: az-rag-agent — $0 2-Way Vector Benchmark & Multi-Tool Agent Topology",
        ha="center",
        va="center",
        fontsize=14.2,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.30,
        8.70,
        "Style 2: Cloud Icon Clusters · AI Search Free (HNSW+BM25) vs Cosmos DB Free (DiskANN+BM25) · Live F2 Azure SQL MCP",
        ha="center",
        va="center",
        fontsize=8.7,
        color="#475569",
    )

    # Left External: Local ONNX Embeddings & Multi-Tool Agent
    draw_cloud_cluster(ax, 0.45, 4.95, 3.30, 2.85, "F3 Runtime & Local ONNX ($0)", bg="#F8FAFC", border="#CBD5E1")
    draw_cloud_cluster(ax, 0.45, 1.25, 3.30, 3.20, "F2 Live SQL MCP Spine", bg="#F8FAFC", border="#CBD5E1")

    # Right Outer: Azure Resource Group rg-azsuite-free
    draw_cloud_cluster(
        ax,
        4.20,
        0.75,
        11.95,
        7.15,
        "Azure Resource Group: rg-azsuite-free (Free Track $0 · Multi-Region Capacity Placement)",
        bg="#F8FBFF",
        border="#60A5FA",
    )

    # Inner Azure Clusters
    draw_cloud_cluster(ax, 4.55, 4.55, 5.45, 2.85, "Backend A: Azure AI Search Free (centralus)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.45, 4.55, 5.35, 2.85, "Backend B: Cosmos DB Free (eastus2)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 4.55, 1.25, 5.45, 2.75, "Corpus Storage & Key Vault RBAC (eastus2)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.45, 1.25, 5.35, 2.75, "Live 36-Query 2-Way Benchmark Findings", bg="#F0FDF4", border="#86EFAC")

    # Left tiles
    draw_cloud_tile(ax, 1.32, 6.32, "bge-small-en\n384-dim ONNX\n(D:\\ cache)", kind="ai", glyph="cube", size=0.86)
    draw_cloud_tile(ax, 2.92, 6.32, "Multi-Tool Agent\nFastAPI + Router\n/v1/agent/ask", kind="compute", glyph="cube", size=0.86)

    draw_cloud_tile(ax, 1.32, 2.85, "az-sql-analyst\nSQLGuard + /mcp\n(db_datareader)", kind="network", glyph="dns", size=0.86)
    draw_cloud_tile(ax, 2.92, 2.85, "sqldb-analyst\nAzure SQL Free\n(centralus)", kind="database", glyph="db", size=0.86)

    # Backend A: Azure AI Search Free
    draw_cloud_tile(ax, 5.95, 5.98, "srch-azsuite-rs04\nSKU: free (50 MB)\nEntra + API Key", kind="network", glyph="lb", size=0.90)
    draw_cloud_tile(ax, 8.60, 5.98, "azsuite-rag-hnsw\nHNSW + BM25 RRF\np95: 281 ms", kind="database", glyph="db", size=0.90)

    # Backend B: Cosmos DB Free
    draw_cloud_tile(ax, 11.85, 5.98, "cosmos-azsuite-rs04\nFree (1k RU/s, 25 GB)\n400 RU/s cap", kind="network", glyph="lb", size=0.90)
    draw_cloud_tile(ax, 14.45, 5.98, "ragdb / chunks\nDiskANN + FullText\n4.59 / 20.86 RU", kind="database", glyph="db", size=0.90)

    # Storage & Key Vault
    draw_cloud_tile(ax, 5.95, 2.60, "stazsuiters04\nBlob: rag-corpus\n48 chunks JSONL", kind="storage", glyph="db", size=0.88)
    draw_cloud_tile(ax, 8.60, 2.60, "kv-azsuite-rs04\nsearch-api-key\ncosmos-key", kind="storage", glyph="cache", size=0.88)

    # Benchmark Findings Pills
    for y_p, txt, sub in [
        (2.96, "Hybrid RRF nDCG@5: 91.3% (Search) vs 89.8% (Cosmos)", "Both beat single-modality; vector parity = 88.5% exact match (p=0.15)"),
        (2.18, "Hybrid Latency: 281 ms vs 2,674 ms p95 (p < 0.0001)", "Search F0 ~9x faster on cross-partition hybrid RRF; 50 MB hard cap"),
        (1.40, "Cosmos RU Cost: 4.59 RU (DiskANN) vs 20.86 RU (Hybrid)", "500x more free storage (25 GB) + co-located operational JSON state"),
    ]:
        pill = FancyBboxPatch(
            (10.70, y_p),
            4.86,
            0.58,
            boxstyle="round,pad=0.02,rounding_size=0.09",
            facecolor="#FFFFFF",
            edgecolor="#16A34A",
            linewidth=1.1,
            zorder=3,
        )
        ax.add_patch(pill)
        ax.text(13.13, y_p + 0.38, txt, ha="center", va="center", fontsize=7.2, fontweight="bold", color="#14532D", zorder=4)
        ax.text(13.13, y_p + 0.16, sub, ha="center", va="center", fontsize=6.3, color="#334155", zorder=4)

    # Orthogonal Connectors
    draw_ortho_connector(ax, [(1.78, 6.32), (2.46, 6.32)], color="#475569")
    # Agent -> Backend A (Search)
    draw_ortho_connector(ax, [(3.38, 6.32), (4.38, 6.32), (4.38, 5.98), (5.47, 5.98)], color="#2563EB")
    ax.text(4.00, 6.46, "Hybrid", ha="center", va="bottom", fontsize=6.8, fontweight="bold", color="#1D4ED8")
    # Search internal
    draw_ortho_connector(ax, [(6.43, 5.98), (8.12, 5.98)], color="#2563EB")
    # Agent -> Backend B (Cosmos) routed cleanly ABOVE outer RG border at y=8.16 (zero overlap!)
    draw_ortho_connector(ax, [(3.45, 7.80), (3.45, 8.18), (13.12, 8.18), (13.12, 7.42)], color="#7C3AED")
    ax.text(
        8.45,
        8.26,
        "2-Way Paired Benchmark (identical 384-dim BGE-small query vector)",
        ha="center",
        va="bottom",
        fontsize=7.0,
        fontweight="bold",
        color="#6D28D9",
        bbox=dict(boxstyle="round,pad=0.10", facecolor="#FFFFFF", edgecolor="#DDD6FE", linewidth=0.8),
        zorder=6,
    )
    # Cosmos internal
    draw_ortho_connector(ax, [(12.33, 5.98), (13.97, 5.98)], color="#7C3AED")

    # Agent <-> F2 SQL MCP
    draw_ortho_connector(ax, [(2.92, 4.95), (2.92, 4.45)], color="#0D9488", dashed=True)
    ax.text(2.92, 4.70, "F2 SQL MCP", ha="center", va="center", fontsize=6.6, fontweight="bold", color="#0F766E",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#99F6E4", linewidth=0.8), zorder=6)
    draw_ortho_connector(ax, [(1.78, 2.85), (2.46, 2.85)], color="#0D9488")

    # Blob + KV -> Indexing / Secrets (between bottom & top inner clusters)
    draw_ortho_connector(ax, [(5.95, 4.00), (5.95, 4.55)], color="#16A34A", dashed=True)
    ax.text(5.95, 4.28, "Corpus + KV", ha="center", va="center", fontsize=6.5, fontweight="bold", color="#15803D",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#BBF7D0", linewidth=0.8), zorder=6)
    draw_ortho_connector(ax, [(8.60, 4.00), (8.60, 4.28), (11.85, 4.28), (11.85, 4.55)], color="#16A34A", dashed=True)

    ax.text(
        8.30,
        0.34,
        "F3 Verified Live: 48/48 docs indexed on both Azure AI Search Free & Cosmos DB Free · 100% Groundedness & Citation Precision · 7/7 pytest passed",
        ha="center",
        va="center",
        fontsize=8.0,
        color="#475569",
    )

    nodes_meta = [
        {"id": "search", "title": "srch-azsuite-rs04 (AI Search Free)", "source_file": "az-rag-agent/app/services/retrievers.py", "explanation": "SKU free (50 MB cap, centralus), HNSW cosine + BM25 + RRF (91.3% nDCG@5, 281 ms p95)."},
        {"id": "cosmos", "title": "cosmos-azsuite-rs04 (Cosmos DB Free)", "source_file": "az-rag-agent/app/services/retrievers.py", "explanation": "1,000 RU/s & 25 GB lifetime free (eastus2), DiskANN + FullTextScore RRF (89.8% nDCG@5, 4.59 RU vector / 20.86 RU hybrid)."},
        {"id": "agent", "title": "F3 Multi-Tool Agent", "source_file": "az-rag-agent/app/services/agent.py", "explanation": "Routes queries across F3 RAG and live F2 Always-Free Azure SQL MCP with inline [chunk_id] & [F2-SQL] citations."},
        {"id": "eval", "title": "36-Query Paired Benchmark", "source_file": "az-rag-agent/evals/run_benchmark.py", "explanation": "10,000-resample bootstrap 95% CIs + paired permutation tests across 6 retrieval configurations."},
    ]
    _save_all(
        fig,
        "f3_cloud_icon_clusters",
        bg="#FFFFFF",
        html_title="F3: az-rag-agent — Cloud Icon Clusters (AI Search Free vs Cosmos DiskANN)",
        html_subtitle="$0 2-way hybrid retrieval benchmark + Blob corpus + Multi-Tool Agent over live F2 Azure SQL",
        nodes=nodes_meta,
    )


# =====================================================================
#  2. STYLE 3 — BYTEBYTEGO ILLUSTRATED ICON FLOW
# =====================================================================
def build_bytebytego_flow() -> None:
    fig, ax = new_canvas(13.6, 11.4, bg="#FFFFFF")

    ax.text(
        6.80,
        11.02,
        "How F3 (az-rag-agent) Benchmarks Dual Vector Engines & Orchestrates F2 SQL",
        ha="center",
        va="center",
        fontsize=13.6,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        6.80,
        10.66,
        "Style 3: ByteByteGo Illustrated Icon Flow · Blob Corpus -> BGE-Small ONNX -> Dual RRF -> Multi-Tool Agent -> Paired Evals",
        ha="center",
        va="center",
        fontsize=8.4,
        color="#475569",
    )

    # Top Clients
    draw_bbg_node(ax, 2.35, 9.55, 0.88, 0.60, fill="#FEF08A", icon="browser", label_below="/v1/agent/ask")
    draw_bbg_node(ax, 4.75, 9.55, 0.88, 0.60, fill="#FDE047", icon="browser", label_below="/v1/retrieve")
    draw_bbg_node(ax, 7.15, 9.51, 0.64, 0.68, fill="#FDE047", icon="mobile", label_below="36q Benchmark")

    # ① Intent Router & Multi-Tool Orchestrator
    draw_bbg_node(ax, 4.05, 7.30, 2.30, 1.28, fill="#F3E8FF", icon="code")
    draw_bbg_step_label(ax, 6.62, 8.34, 1, "Multi-Tool Router", badge_fill="#EDE9FE")
    ax.text(6.62, 7.86, "rag_only · sql_only\nhybrid_sql_and_rag", ha="left", va="center", fontsize=8.0, color="#334155")

    draw_bbg_arrow(ax, (3.15, 9.18), (4.55, 8.62), rad=-0.16)
    draw_bbg_arrow(ax, (5.19, 9.12), (5.19, 8.62))
    draw_bbg_arrow(ax, (7.15, 9.18), (5.85, 8.62), rad=0.16)

    # ② Local Neural Embedder (Left)
    draw_brand_logo(ax, 1.75, 7.96, "iso_cubes", scale=1.05)
    draw_bbg_step_label(ax, 0.55, 7.22, 2, "BGE-Small ONNX", badge_fill="#ECFCCB")
    ax.text(1.75, 6.88, "384-dim · $0 API\nCached on D:\\", ha="center", va="top", fontsize=7.8, color="#334155")
    draw_bbg_arrow(ax, (4.00, 7.96), (2.32, 7.96))

    # ⑤ Key Vault & Blob Lineage (Top Right)
    draw_brand_logo(ax, 11.45, 9.42, "user_avatar", scale=1.02)
    ax.text(11.45, 8.82, "Entra RBAC + KV\nkv-azsuite-rs04", ha="center", va="top", fontsize=8.2, color="#1E293B")

    draw_bbg_node(ax, 9.85, 6.72, 3.20, 1.28, fill="#FFEDD5")
    ax.text(11.62, 7.50, "Azure Blob Storage\nstazsuiters04", ha="center", va="center", fontsize=8.6, fontweight="bold", color="#1E293B")
    ax.text(11.15, 6.96, "rag-corpus (48 chunks, 32 KB)", ha="center", va="center", fontsize=7.2, color="#475569")
    draw_bbg_step_label(ax, 10.18, 7.66, 5, "", badge_fill="#FED7AA")
    draw_brand_logo(ax, 12.64, 7.00, "auth_badge", scale=0.84)
    draw_bbg_arrow(ax, (11.45, 8.34), (11.45, 8.04))

    # ③④⑥ Dual-Backend Hybrid Retrieval Pipeline (Middle Dotted Group)
    draw_bbg_group(ax, 1.05, 4.45, 8.05, 2.02, fill="#FFFFFF", dotted=True)
    ax.text(
        5.08,
        6.20,
        "2-Way Hybrid Retrieval Layer (BM25 + Vector + Reciprocal Rank Fusion)",
        ha="center",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color="#334155",
        zorder=5,
    )

    draw_bbg_node(ax, 1.26, 4.94, 2.18, 0.88, title="AI Search\nHNSW+BM25", fill="#DBEAFE", icon="chip")
    draw_bbg_step_label(ax, 1.48, 4.68, 3, "p95: 281 ms", badge_fill="#DBEAFE")

    draw_bbg_node(ax, 3.96, 4.94, 2.18, 0.88, title="Cosmos DB\nDiskANN", fill="#EDE9FE", icon="chip")
    draw_bbg_step_label(ax, 4.18, 4.68, 4, "4.6 / 20.9 RU", badge_fill="#EDE9FE")

    draw_bbg_node(ax, 6.66, 4.94, 2.18, 0.88, title="Grounded\nCitations", fill="#DCFCE7", icon="chip")
    draw_bbg_step_label(ax, 6.90, 4.68, 6, "100% Grounded", badge_fill="#DCFCE7")

    draw_bbg_arrow(ax, (5.15, 7.26), (5.15, 6.50))
    draw_bbg_arrow(ax, (3.46, 5.38), (3.94, 5.38))
    draw_bbg_arrow(ax, (6.16, 5.38), (6.64, 5.38))
    draw_bbg_arrow(ax, (9.80, 7.15), (9.14, 5.88), rad=0.14)

    # ⑨ Live F2 SQL MCP Integration (Bottom Left)
    draw_bbg_group(ax, 0.85, 2.38, 3.60, 1.32, fill="#F7FEE7", dotted=True)
    ax.text(2.14, 3.04, "F2 az-sql-analyst\nSQLGuard + /mcp\n(Live Telemetry)", ha="center", va="center", fontsize=8.2, color="#1E293B")
    draw_brand_logo(ax, 3.84, 3.04, "branch_tree", scale=1.0)
    draw_bbg_step_label(ax, 1.05, 3.88, 9, "F2 Live Tool", badge_fill="#ECFCCB")

    draw_bbg_arrow(ax, (2.65, 4.42), (2.78, 3.74), dashed=True, highlight=False, envelope=True)

    draw_brand_logo(ax, 2.65, 1.44, "queue_plus", scale=1.15)
    ax.text(2.65, 0.94, "Always-Free Azure SQL\nsqldb-azsuite-analyst (100 rows)", ha="center", va="top", fontsize=7.8, color="#1E293B")
    draw_bbg_arrow(ax, (2.65, 1.82), (2.65, 2.34))

    # ⑦ Dual Managed Vector Stores (Bottom Center)
    draw_bbg_group(ax, 5.05, 0.85, 4.15, 2.85, fill="#FFFBEB", dotted=True)
    draw_bbg_step_label(ax, 5.36, 3.42, 7, "", badge_fill="#FEF3C7")
    ax.text(5.68, 3.42, "Managed Free Vector Backends", ha="left", va="center", fontsize=8.6, fontweight="bold", color="#1E293B")
    ax.text(7.12, 3.08, "Zero-cost paired benchmark on identical 48 chunks", ha="center", va="center", fontsize=7.1, color="#475569")

    draw_bbg_cylinder(ax, 6.00, 2.15, fill="#93C5FD")
    ax.text(6.00, 1.62, "srch-azsuite-rs04\nHNSW (centralus)\n50 MB Free Cap", ha="center", va="top", fontsize=7.4, color="#1E293B")

    draw_bbg_cylinder(ax, 8.25, 2.15, fill="#C4B5FD")
    ax.text(8.25, 1.62, "cosmos-azsuite-rs04\nDiskANN (eastus2)\n25 GB / 1k RU Free", ha="center", va="top", fontsize=7.4, color="#1E293B")

    draw_bbg_arrow(ax, (5.65, 4.42), (6.00, 3.72), rad=0.08)
    draw_bbg_arrow(ax, (7.75, 4.42), (8.20, 3.72), rad=-0.08)

    # ⑧ Statistical Evaluation Suite (Bottom Right)
    draw_bbg_group(ax, 9.85, 1.44, 3.20, 4.46, fill="#FAF5FF", dotted=True)
    draw_bbg_step_label(ax, 10.18, 5.60, 8, "DS Eval Suite", badge_fill="#EDE9FE")

    draw_brand_logo(ax, 11.45, 4.92, "pie_chart", scale=0.88)
    ax.text(11.45, 4.52, "nDCG@5 (Hybrid RRF)\n91.3% vs 89.8% (p=0.15)", ha="center", va="top", fontsize=7.8, color="#1E293B")

    draw_brand_logo(ax, 11.45, 3.62, "prometheus", scale=0.86)
    ax.text(11.45, 3.24, "Latency Delta (p<0.0001)\nSearch 9x faster hybrid", ha="center", va="top", fontsize=7.8, color="#1E293B")

    draw_brand_logo(ax, 11.45, 2.40, "clipboard_log", scale=0.82)
    ax.text(11.45, 2.02, "10k Paired Permutations\nGroundedness: 100.0%", ha="center", va="top", fontsize=7.6, fontweight="bold", color="#1E293B")

    draw_bbg_arrow(ax, (8.88, 5.38), (9.82, 5.02))

    ax.text(
        11.45,
        0.90,
        "F1 -> F2 -> F3 Closed Loop\nVerified Live on Azure ($0)",
        ha="center",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.2),
    )

    _save_all(
        fig,
        "f3_bytebytego_flow",
        bg="#FFFFFF",
        html_title="F3: az-rag-agent — ByteByteGo Illustrated Icon Flow",
        html_subtitle="End-to-end Blob ingestion, dual vector indexing, F2 SQL MCP orchestration, and paired statistical evals",
    )


# =====================================================================
#  3. STYLE 5 — SEQUENCE DIAGRAM (Live F3 + F2 Multi-Tool Agent Trace)
# =====================================================================
def build_multitool_sequence() -> None:
    fig, ax = new_canvas(17.2, 10.6, bg="#FAFBFD")

    ax.text(
        8.60,
        10.16,
        "F3: az-rag-agent — Live Multi-Tool Hybrid RAG + F2 SQL MCP Sequence Trace",
        ha="center",
        va="center",
        fontsize=14.3,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.60,
        9.76,
        "Style 5: Sequence Diagram · Verified Live Across Always-Free Azure SQL (F2) + AI Search Free / Cosmos DB DiskANN (F3)",
        ha="center",
        va="center",
        fontsize=8.9,
        color="#475569",
    )

    xs = [1.55, 4.35, 7.20, 10.05, 12.90, 15.70]
    y_top, y_bot = 9.25, 0.55

    draw_lifeline(ax, xs[0], y_top, y_bot, "User / SRE", "POST /v1/agent/ask", "slate", w=2.05)
    draw_lifeline(ax, xs[1], y_top, y_bot, "F3 Agent", "Intent Router", "blue", w=2.10)
    draw_lifeline(ax, xs[2], y_top, y_bot, "F2 SQL MCP", "SQLGuard + /mcp", "teal", w=2.15)
    draw_lifeline(ax, xs[3], y_top, y_bot, "Azure SQL Free", "sqldb-analyst", "amber", w=2.15)
    draw_lifeline(ax, xs[4], y_top, y_bot, "AI Search Free", "HNSW + BM25", "purple", w=2.15)
    draw_lifeline(ax, xs[5], y_top, y_bot, "Cosmos Free", "DiskANN + RRF", "green", w=2.15)

    # Activation bars
    draw_activation_bar(ax, xs[1], 8.04, 1.02, "blue")
    draw_activation_bar(ax, xs[2], 6.90, 5.48, "teal")
    draw_activation_bar(ax, xs[3], 6.42, 5.82, "amber")
    draw_activation_bar(ax, xs[4], 4.62, 3.80, "purple")
    draw_activation_bar(ax, xs[5], 3.30, 2.40, "green")

    # UML Frames (clean separation from headers & message labels)
    draw_seq_frame(ax, 3.65, 5.34, 7.20, 2.02, kind="opt", condition="Intent requires live telemetry (hybrid_sql_and_rag)")
    draw_seq_frame(ax, 3.65, 2.14, 12.90, 3.00, kind="alt", condition="Selected Vector Backend (2-Way Benchmark)")

    # Sequence messages
    draw_seq_message(ax, xs[0], xs[1], 8.02, "Ask: 'Compare actual TTFT vs SLO & remediation'", step=1, color="#1E3A8A")
    draw_seq_message(ax, xs[1], xs[1], 7.68, "classify_intent() -> hybrid_sql_and_rag", step=2, color="#2563EB")

    # F2 SQL branch (well below OPT header at y=7.36)
    draw_seq_message(ax, xs[1], xs[2], 6.80, "ask_analyst(question, strategy='schema_linked_repair')", step=3, color="#0F766E")
    draw_seq_message(ax, xs[2], xs[3], 6.36, "SELECT TOP 100 e.route, AVG(ttft_ms) ... JOIN service_slos", step=4, color="#B45309")
    draw_seq_message(ax, xs[3], xs[2], 5.92, "rows: [fast: 168.33ms within_slo, strong: 171.5ms]", step=5, is_return=True, color="#B45309")
    draw_seq_message(ax, xs[2], xs[1], 5.52, "Validated SQLResult [F2-SQL] (db_datareader TLS 1.2)", step=6, is_return=True, color="#0F766E")

    # Vector Retrieval Alt Branch A: Azure AI Search Free
    draw_seq_message(ax, xs[1], xs[4], 4.52, "[azure_search] search(text, VectorizedQuery(bge_small))", step=7, color="#6D28D9")
    draw_seq_message(ax, xs[4], xs[1], 3.92, "Top-3 RRF hits [gw-01, gw-02, gw-07] (p95: 281 ms)", step=8, is_return=True, color="#6D28D9")

    # Vector Retrieval Alt Branch B: Cosmos DB Free DiskANN
    draw_seq_message(ax, xs[1], xs[5], 3.16, "[cosmos_diskann] ORDER BY RANK RRF(VectorDistance, FullTextScore)", step=9, color="#15803D")
    draw_seq_message(ax, xs[5], xs[1], 2.50, "Top-3 RRF hits + x-ms-request-charge: 20.86 RU (4.59 RU vec)", step=10, is_return=True, color="#15803D")

    # Synthesis & Return
    draw_seq_message(ax, xs[1], xs[1], 1.66, "Synthesize grounded answer + score Groundedness (1.00)", step=11, color="#2563EB")
    draw_seq_message(ax, xs[1], xs[0], 1.08, "200 OK: Answer + [F2-SQL, gw-01, gw-02, gw-07] + ToolTrace", step=12, is_return=True, color="#1E3A8A")

    _save_all(fig, "f3_multitool_sequence", bg="#FAFBFD")


if __name__ == "__main__":
    build_cloud_icon_clusters()
    build_bytebytego_flow()
    build_multitool_sequence()
