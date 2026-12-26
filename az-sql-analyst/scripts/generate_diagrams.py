"""
Generate publication-grade architecture & schema diagrams for Project F2 (az-sql-analyst)
using the system-architecture-diagrams skill (diagram_kit.py).

Outputs (under az-sql-analyst/docs/diagrams/):
  1. f2_cloud_icon_clusters.{png,svg,html} — Style 2: Cloud Icon Clusters
  2. f2_bytebytego_flow.{png,svg,html}     — Style 3: ByteByteGo Illustrated Icon Flow
  3. f2_erd_schema.{png,svg}               — Style 7: ERD / Database Schema (4-table Azure SQL)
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
    draw_bbg_arrow,
    draw_bbg_cylinder,
    draw_bbg_group,
    draw_bbg_node,
    draw_bbg_step_label,
    draw_brand_logo,
    draw_cloud_cluster,
    draw_cloud_tile,
    draw_erd_relation,
    draw_erd_table,
    draw_ortho_connector,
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
#  1. STYLE 2 — CLOUD ICON CLUSTERS (Always-Free Azure SQL Topology)
# =====================================================================
def build_cloud_icon_clusters() -> None:
    fig, ax = new_canvas(16.4, 9.2, bg="#FFFFFF")

    ax.text(
        8.20,
        8.78,
        "F2: az-sql-analyst — Always-Free Azure SQL & Custom MCP Topology",
        ha="center",
        va="center",
        fontsize=14.2,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.20,
        8.42,
        "Style 2: Cloud Icon Clusters · Serverless Gen5 AutoPause ($0) · db_datareader Defense-in-Depth · Streamable HTTP MCP",
        ha="center",
        va="center",
        fontsize=8.8,
        color="#475569",
    )

    # Left: Clients & F1 Spine Input
    draw_cloud_cluster(ax, 0.45, 5.05, 3.25, 2.85, "AI Clients & F3 Agent", bg="#F8FAFC", border="#CBD5E1")
    draw_cloud_cluster(ax, 0.45, 1.35, 3.25, 3.15, "F1 Spine & Offline Evals", bg="#F8FAFC", border="#CBD5E1")

    # Right Outer: Azure Resource Group rg-azsuite-free
    draw_cloud_cluster(
        ax,
        4.20,
        0.75,
        11.75,
        7.25,
        "Azure Resource Group: rg-azsuite-free (Free Track $0 · Shared Foundations + Always-Free SQL)",
        bg="#F8FBFF",
        border="#60A5FA",
    )

    # Inner Azure Clusters
    draw_cloud_cluster(ax, 4.60, 4.45, 4.85, 3.05, "az-sql-analyst Service (FastAPI + MCP v2)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.15, 4.45, 5.40, 3.05, "Always-Free Azure SQL (centralus · AutoPause)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 4.60, 1.25, 4.85, 2.55, "Key Vault RBAC (eastus2)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.15, 1.25, 5.40, 2.55, "Statistical Evals & MCP Ops", bg="#F0FDF4", border="#86EFAC")

    # Left tiles
    draw_cloud_tile(ax, 1.32, 6.42, "Antigravity /\nF3 Agent", kind="ai", glyph="cube", size=0.88)
    draw_cloud_tile(ax, 2.88, 6.42, "MCP Client\nStreamable HTTP", kind="network", glyph="lb", size=0.88)

    draw_cloud_tile(ax, 1.32, 2.95, "F1 JSONL\n40 Live Events", kind="storage", glyph="db", size=0.88)
    draw_cloud_tile(ax, 2.88, 2.95, "SQLite Local\nCI + 30q Evals", kind="database", glyph="db", size=0.88)

    # Center Top: Service + SQL Guard
    draw_cloud_tile(ax, 5.75, 5.95, "FastAPI + /mcp\nlist / query / ask\n/livez /readyz", kind="compute", glyph="cube", size=0.92)
    draw_cloud_tile(ax, 8.15, 5.95, "SQLGuard (sqlglot)\nSELECT/WITH Only\nAllowlist + TOP(N)", kind="network", glyph="dns", size=0.92)

    # Right Top: Always-Free Azure SQL
    draw_cloud_tile(ax, 11.45, 5.95, "sql-azsuite-cus-rs04\nTLS 1.2 Firewall\ndb_datareader RO", kind="network", glyph="lb", size=0.92)
    draw_cloud_tile(ax, 14.15, 5.95, "sqldb-azsuite-analyst\nGP_S_Gen5_2 Free\nAutoPause (100k/mo)", kind="database", glyph="db", size=0.92)

    # Center Bottom: Key Vault
    draw_cloud_tile(ax, 5.75, 2.50, "kv-azsuite-rs04\nRBAC-Only Vault\n(eastus2)", kind="storage", glyph="cache", size=0.90)
    draw_cloud_tile(ax, 8.15, 2.50, "SQL Secrets\nazsql-ro-password\n(Zero hardcoded)", kind="storage", glyph="dns", size=0.90)

    # Right Bottom: Evals & MCP Ops pills
    for y_p, txt, sub in [
        (2.86, "30-Query Benchmark (McNemar p = 0.000244)", "schema_linked_repair: 95.8% EX (+54.2 pp) · 100% (6/6) Injection Block"),
        (2.08, "Azure MCP + microsoft-learn MCP", "Verified useFreeLimit=True, AutoPause, & SQL capabilities API"),
        (1.40, "Auto-Resume Resilience (python-tds + pyodbc)", "Exponential backoff on 40613/40197/40501 serverless resume"),
    ]:
        pill = FancyBboxPatch(
            (10.42, y_p),
            4.86,
            0.54,
            boxstyle="round,pad=0.02,rounding_size=0.09",
            facecolor="#FFFFFF",
            edgecolor="#16A34A",
            linewidth=1.1,
            zorder=3,
        )
        ax.add_patch(pill)
        ax.text(12.85, y_p + 0.36, txt, ha="center", va="center", fontsize=7.5, fontweight="bold", color="#14532D", zorder=4)
        ax.text(12.85, y_p + 0.14, sub, ha="center", va="center", fontsize=6.4, color="#334155", zorder=4)

    # Orthogonal Connectors
    draw_ortho_connector(ax, [(1.78, 6.42), (2.42, 6.42)], color="#475569")
    draw_ortho_connector(ax, [(3.34, 6.42), (4.42, 6.42), (4.42, 6.10), (5.26, 6.10)], color="#2563EB")
    ax.text(3.96, 6.60, "MCP / HTTP", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color="#1D4ED8")

    draw_ortho_connector(ax, [(1.78, 2.95), (2.42, 2.95)], color="#16A34A")
    draw_ortho_connector(ax, [(3.34, 2.95), (3.95, 2.95), (3.95, 5.75), (5.26, 5.75)], color="#0D9488", dashed=True)
    ax.text(3.95, 4.45, "local\ndev", ha="center", va="center", fontsize=6.6, fontweight="bold", color="#0F766E",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#99F6E4", linewidth=0.8), zorder=6)

    draw_ortho_connector(ax, [(6.23, 5.95), (7.67, 5.95)], color="#EA580C")
    draw_ortho_connector(ax, [(8.63, 5.95), (10.97, 5.95)], color="#2563EB")
    ax.text(9.80, 6.12, "TLS 1.2 (1433)", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color="#1D4ED8")

    draw_ortho_connector(ax, [(11.93, 5.95), (13.67, 5.95)], color="#2563EB")

    # Key Vault -> Service & SQL
    draw_ortho_connector(ax, [(6.23, 2.50), (7.67, 2.50)], color="#16A34A")
    draw_ortho_connector(ax, [(5.75, 3.80), (5.75, 4.45)], color="#16A34A", dashed=True)
    ax.text(5.75, 4.12, "RO creds", ha="center", va="center", fontsize=6.7, fontweight="bold", color="#15803D",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#BBF7D0", linewidth=0.8), zorder=6)

    ax.text(
        8.20,
        0.34,
        "F2 Live Verified: 100 GatewayEvent v1 rows loaded · sql_analyst_ro SELECT OK · DB-level DELETE DENIED · 24/24 pytest passed",
        ha="center",
        va="center",
        fontsize=8.1,
        color="#475569",
    )

    nodes_meta = [
        {"id": "mcp", "title": "Custom SQL MCP Server", "source_file": "az-sql-analyst/app/mcp_server.py", "explanation": "MCP SDK v2 MCPServer exposing list_tables, describe_table, validate_sql, run_readonly_sql, ask_analyst."},
        {"id": "guard", "title": "SQLGuard (sqlglot T-SQL AST)", "source_file": "az-sql-analyst/app/services/sql_guard.py", "explanation": "Blocks multi-statement, DDL/DML, EXEC/xp_, SELECT INTO, and injects TOP(N) cap."},
        {"id": "azsql", "title": "sqldb-azsuite-analyst (Always-Free)", "source_file": "az-sql-analyst/scripts/setup_azure_sql_free.ps1", "explanation": "Serverless Gen5 2 vCore max with useFreeLimit=true and AutoPause exhaustion behavior."},
        {"id": "evals", "title": "Statistical Eval Harness", "source_file": "az-sql-analyst/evals/run_eval.py", "explanation": "30-question benchmark with 10k bootstrap 95% CIs and exact paired McNemar's test (p=0.000244)."},
    ]
    _save_all(
        fig,
        "f2_cloud_icon_clusters",
        bg="#FFFFFF",
        html_title="F2: az-sql-analyst — Cloud Icon Clusters (Always-Free Azure SQL)",
        html_subtitle="Guarded Text-to-SQL + Custom Streamable HTTP MCP Server + Always-Free Azure SQL AutoPause",
        nodes=nodes_meta,
    )


# =====================================================================
#  2. STYLE 3 — BYTEBYTEGO ILLUSTRATED ICON FLOW
# =====================================================================
def build_bytebytego_flow() -> None:
    fig, ax = new_canvas(13.6, 11.2, bg="#FFFFFF")

    ax.text(
        6.80,
        10.82,
        "How F2 (az-sql-analyst) Guards Every Natural-Language SQL Query",
        ha="center",
        va="center",
        fontsize=14.0,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        6.80,
        10.46,
        "Style 3: ByteByteGo Illustrated Icon Flow · Schema Linking · sqlglot AST Guard · db_datareader · Bootstrap + McNemar Evals",
        ha="center",
        va="center",
        fontsize=8.5,
        color="#475569",
    )

    # Top Clients
    draw_bbg_node(ax, 2.35, 9.40, 0.88, 0.60, fill="#FEF08A", icon="browser", label_below="FastAPI /v1/ask")
    draw_bbg_node(ax, 4.75, 9.40, 0.88, 0.60, fill="#FDE047", icon="browser", label_below="MCP /mcp Tool")
    draw_bbg_node(ax, 7.15, 9.36, 0.64, 0.68, fill="#FDE047", icon="mobile", label_below="Eval Runner")

    # ① Question Router & Schema Linker
    draw_bbg_node(ax, 4.05, 7.20, 2.30, 1.28, fill="#F3E8FF", icon="code")
    draw_bbg_step_label(ax, 6.62, 8.24, 1, "Text-to-SQL Planner", badge_fill="#EDE9FE")
    ax.text(6.62, 7.78, "baseline_rule vs\nschema_linked_repair / LLM", ha="left", va="center", fontsize=8.0, color="#334155")

    draw_bbg_arrow(ax, (3.15, 9.04), (4.55, 8.52), rad=-0.16)
    draw_bbg_arrow(ax, (5.19, 8.98), (5.19, 8.52))
    draw_bbg_arrow(ax, (7.15, 9.04), (5.85, 8.52), rad=0.16)

    # ② Schema Registry (4 Allowlisted Tables)
    draw_brand_logo(ax, 1.75, 7.86, "iso_cubes", scale=1.05)
    draw_bbg_step_label(ax, 0.62, 7.12, 2, "Schema Linker", badge_fill="#ECFCCB")
    ax.text(1.75, 6.78, "4 Allowlisted Tables\n(dbo.* only)", ha="center", va="top", fontsize=7.8, color="#334155")
    draw_bbg_arrow(ax, (4.00, 7.86), (2.32, 7.86))

    # ⑤ Least-Privilege Identity & Key Vault (Top Right)
    draw_brand_logo(ax, 11.45, 9.25, "user_avatar", scale=1.02)
    ax.text(11.45, 8.66, "sql_analyst_ro\n(db_datareader ONLY)", ha="center", va="top", fontsize=8.3, color="#1E293B")

    draw_bbg_node(ax, 9.85, 6.62, 3.20, 1.28, fill="#FFEDD5")
    ax.text(11.20, 7.36, "Azure Key Vault\nkv-azsuite-rs04", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#1E293B")
    ax.text(11.20, 6.86, "azsql-ro-password (TLS 1.2)", ha="center", va="center", fontsize=7.3, color="#475569")
    draw_bbg_step_label(ax, 10.18, 7.60, 5, "", badge_fill="#FED7AA")
    draw_brand_logo(ax, 12.60, 6.90, "auth_badge", scale=0.90)
    draw_bbg_arrow(ax, (11.45, 8.18), (11.45, 7.94))

    # ③④⑥ SQLGuard Defense Pipeline (Middle Dotted Group)
    draw_bbg_group(ax, 1.05, 4.45, 8.05, 2.00, fill="#FFFFFF", dotted=True)
    ax.text(
        5.08,
        6.18,
        "SQLGuard Pipeline (sqlglot T-SQL AST — 100% Injection Block)",
        ha="center",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color="#334155",
        zorder=5,
    )

    draw_bbg_node(ax, 1.26, 4.94, 2.18, 0.88, title="AST Parse &\nSELECT Only", fill="#FFE4E6", icon="chip")
    draw_bbg_step_label(ax, 1.50, 4.68, 3, "Block DDL/DML", badge_fill="#FFE4E6")

    draw_bbg_node(ax, 3.96, 4.94, 2.18, 0.88, title="Table Allowlist\n& TOP(N) Cap", fill="#DBEAFE", icon="chip")
    draw_bbg_step_label(ax, 4.20, 4.68, 4, "Rewrite T-SQL", badge_fill="#DBEAFE")

    draw_bbg_node(ax, 6.66, 4.94, 2.18, 0.88, title="1-Shot Error\nRepair Loop", fill="#DCFCE7", icon="chip")
    draw_bbg_step_label(ax, 6.92, 4.68, 6, "Dialect Repair", badge_fill="#DCFCE7")

    # Single clean entry arrow from Planner into top border of SQLGuard + sequential stage arrows
    draw_bbg_arrow(ax, (5.15, 7.16), (5.15, 6.48))
    draw_bbg_arrow(ax, (3.46, 5.38), (3.94, 5.38))
    draw_bbg_arrow(ax, (6.16, 5.38), (6.64, 5.38))
    draw_bbg_arrow(ax, (9.80, 7.05), (9.14, 5.85), rad=0.14)

    # ⑨ Local SQLite Transpiler (Bottom Left)
    draw_bbg_group(ax, 0.85, 2.45, 3.55, 1.25, fill="#F7FEE7", dotted=True)
    ax.text(2.12, 3.06, "SQLite Dev / CI\nT-SQL -> SQLite\n(sqlglot transpile)", ha="center", va="center", fontsize=8.3, color="#1E293B")
    draw_brand_logo(ax, 3.78, 3.06, "branch_tree", scale=1.0)
    draw_bbg_step_label(ax, 1.05, 3.88, 9, "Zero-Cost CI", badge_fill="#ECFCCB")

    draw_bbg_arrow(ax, (2.65, 4.42), (2.78, 3.74), dashed=True, highlight=False, envelope=True)

    draw_brand_logo(ax, 2.62, 1.48, "queue_plus", scale=1.18)
    ax.text(2.62, 0.98, "F1 JSONL Seed\n40 Live + 60 Replay Rows", ha="center", va="top", fontsize=8.0, color="#1E293B")
    draw_bbg_arrow(ax, (2.62, 1.86), (2.62, 2.40))

    # ⑦ Always-Free Azure SQL Serverless (Bottom Center)
    draw_bbg_group(ax, 5.05, 0.85, 4.15, 2.80, fill="#FFFBEB", dotted=True)
    draw_bbg_step_label(ax, 5.36, 3.38, 7, "", badge_fill="#FEF3C7")
    ax.text(5.68, 3.38, "Always-Free Azure SQL Serverless", ha="left", va="center", fontsize=8.6, fontweight="bold", color="#1E293B")
    ax.text(7.12, 3.04, "sqldb-azsuite-analyst (AutoPause · 100k vCore-s/mo)", ha="center", va="center", fontsize=7.2, color="#475569")

    draw_bbg_cylinder(ax, 6.00, 2.12, fill="#FDE047")
    ax.text(6.00, 1.60, "gateway_events\n(100 F1 Rows)", ha="center", va="top", fontsize=7.5, color="#1E293B")

    draw_bbg_cylinder(ax, 8.25, 2.12, fill="#FEF08A")
    ax.text(8.25, 1.60, "Pricing / SLOs /\nCost Budgets", ha="center", va="top", fontsize=7.5, color="#1E293B")

    draw_bbg_arrow(ax, (5.65, 4.42), (6.00, 3.68), rad=0.08)
    draw_bbg_arrow(ax, (7.75, 4.42), (8.20, 3.68), rad=-0.08)

    # ⑧ Statistical Evaluation & F3 Consumer (Bottom Right)
    draw_bbg_group(ax, 9.85, 1.44, 3.20, 4.46, fill="#FAF5FF", dotted=True)
    draw_bbg_step_label(ax, 10.18, 5.60, 8, "DS Eval Suite", badge_fill="#EDE9FE")

    draw_brand_logo(ax, 11.45, 4.92, "pie_chart", scale=0.88)
    ax.text(11.45, 4.52, "30-Query Benchmark\nEX: 95.8% vs 41.7%", ha="center", va="top", fontsize=7.9, color="#1E293B")

    draw_brand_logo(ax, 11.45, 3.62, "prometheus", scale=0.86)
    ax.text(11.45, 3.24, "10k Bootstrap 95% CI\nDelta: +54.2 pp", ha="center", va="top", fontsize=7.9, color="#1E293B")

    draw_brand_logo(ax, 11.45, 2.40, "clipboard_log", scale=0.82)
    ax.text(11.45, 2.02, "Exact McNemar Test\np = 0.000244 (b=0, c=13)", ha="center", va="top", fontsize=7.6, fontweight="bold", color="#1E293B")

    draw_bbg_arrow(ax, (8.88, 5.28), (9.82, 4.95))

    ax.text(
        11.45,
        0.90,
        "Exposed to F3 (az-rag-agent)\nvia Streamable HTTP /mcp",
        ha="center",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.2),
    )

    _save_all(
        fig,
        "f2_bytebytego_flow",
        bg="#FFFFFF",
        html_title="F2: az-sql-analyst — ByteByteGo Illustrated Icon Flow",
        html_subtitle="Guarded Text-to-SQL lifecycle from natural language to Always-Free Azure SQL & statistical evals",
    )


# =====================================================================
#  3. STYLE 7 — ERD / DATABASE SCHEMA (Always-Free Azure SQL 4 Tables)
# =====================================================================
def build_erd_schema() -> None:
    fig, ax = new_canvas(16.2, 9.6, bg="#FAFBFD")

    ax.text(
        8.10,
        9.18,
        "F2: sqldb-azsuite-analyst — Always-Free Azure SQL Relational Schema (ERD)",
        ha="center",
        va="center",
        fontsize=14.4,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.10,
        8.80,
        "Style 7: Entity-Relationship Diagram · Canonical F1 GatewayEvent v1 Fact Table + 3 Analytical Reference Dimensions",
        ha="center",
        va="center",
        fontsize=9.0,
        color="#475569",
    )

    # Central Fact Table: dbo.gateway_events
    gw_cols = [
        ("PK", "event_id", "NVARCHAR(64)"),
        ("", "schema_version", "NVARCHAR(16)"),
        ("", "timestamp_utc", "NVARCHAR(64)"),
        ("", "request_id", "NVARCHAR(64)"),
        ("FK", "route", "NVARCHAR(16)"),
        ("", "provider", "NVARCHAR(32)"),
        ("FK", "model", "NVARCHAR(64)"),
        ("", "fallback_used", "INT (0/1)"),
        ("", "stream", "INT (0/1)"),
        ("", "prompt_chars", "INT"),
        ("", "prompt_sha256", "NVARCHAR(64)"),
        ("", "input_tokens", "INT"),
        ("", "output_tokens", "INT"),
        ("", "latency_ms", "INT"),
        ("", "ttft_ms", "INT NULL"),
        ("", "tpot_ms", "FLOAT NULL"),
        ("", "cost_estimate_usd", "FLOAT"),
        ("", "safety_verdict", "NVARCHAR(32)"),
        ("", "outcome", "NVARCHAR(32)"),
        ("", "http_status", "INT"),
        ("FK", "dataset_tag", "NVARCHAR(64)"),
    ]
    gw_anchors = draw_erd_table(
        ax, 5.75, 1.35, 4.55, "dbo.gateway_events (100 rows · F1 Spine)", gw_cols, header_color="#1E3A8A", row_h=0.30
    )

    # Left Top Dimension: dbo.service_slos
    slo_cols = [
        ("PK", "route", "NVARCHAR(16)"),
        ("", "p95_latency_ms_target", "INT"),
        ("", "p95_ttft_ms_target", "INT"),
        ("", "max_tpot_ms_target", "FLOAT"),
        ("", "max_error_rate_pct", "FLOAT"),
        ("", "owner_team", "NVARCHAR(64)"),
    ]
    slo_anchors = draw_erd_table(
        ax, 0.55, 5.65, 3.85, "dbo.service_slos (2 rows)", slo_cols, header_color="#0F766E", row_h=0.33
    )

    # Left Bottom Dimension: dbo.daily_cost_budgets
    bgt_cols = [
        ("PK", "dataset_tag", "NVARCHAR(64)"),
        ("", "environment", "NVARCHAR(32)"),
        ("", "daily_budget_usd", "FLOAT"),
        ("", "alert_threshold_pct", "INT"),
        ("", "cost_center", "NVARCHAR(32)"),
    ]
    bgt_anchors = draw_erd_table(
        ax, 0.55, 1.45, 3.85, "dbo.daily_cost_budgets (10 rows)", bgt_cols, header_color="#B45309", row_h=0.34
    )

    # Right Dimension: dbo.model_pricing_catalog
    prc_cols = [
        ("PK", "model", "NVARCHAR(64)"),
        ("", "provider_family", "NVARCHAR(32)"),
        ("", "tier", "NVARCHAR(16)"),
        ("", "input_per_1m_usd", "FLOAT"),
        ("", "output_per_1m_usd", "FLOAT"),
        ("", "context_window", "INT"),
        ("", "supports_streaming", "INT (0/1)"),
    ]
    prc_anchors = draw_erd_table(
        ax, 11.75, 4.35, 3.90, "dbo.model_pricing_catalog (7 rows)", prc_cols, header_color="#6D28D9", row_h=0.33
    )

    # Security & Guardrail Note Card (Bottom Right)
    note = FancyBboxPatch(
        (11.75, 1.45),
        3.90,
        2.15,
        boxstyle="round,pad=0.04,rounding_size=0.14",
        facecolor="#F0FDF4",
        edgecolor="#16A34A",
        linewidth=1.4,
        zorder=3,
    )
    ax.add_patch(note)
    ax.text(13.70, 3.30, "Read-Only Security & Free-Tier Caps", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#14532D", zorder=4)
    ax.text(
        11.95,
        2.32,
        "• Server: sql-azsuite-cus-rs04 (centralus)\n"
        "• SKU: GP_S_Gen5_2 Serverless (Free)\n"
        "• Monthly limit: AutoPause ($0 overages)\n"
        "• Role: sql_analyst_ro = db_datareader\n"
        "• AST Guard: single SELECT/WITH + TOP(N)\n"
        "• Verified: DELETE denied at DB layer",
        ha="left",
        va="center",
        fontsize=7.3,
        color="#1E293B",
        linespacing=1.42,
        zorder=4,
    )

    # Orthogonal ERD Relationships
    draw_erd_relation(
        ax,
        slo_anchors["route"]["right"],
        gw_anchors["route"]["left"],
        cardinality="1:N",
        label="route",
        color="#0F766E",
        mid_x=5.05,
    )
    draw_erd_relation(
        ax,
        bgt_anchors["dataset_tag"]["right"],
        gw_anchors["dataset_tag"]["left"],
        cardinality="1:N",
        label="dataset_tag",
        color="#B45309",
        mid_x=5.05,
    )
    draw_erd_relation(
        ax,
        prc_anchors["model"]["left"],
        gw_anchors["model"]["right"],
        cardinality="1:N",
        label="model",
        color="#6D28D9",
        mid_x=11.02,
    )

    _save_all(fig, "f2_erd_schema", bg="#FAFBFD")


if __name__ == "__main__":
    build_cloud_icon_clusters()
    build_bytebytego_flow()
    build_erd_schema()
