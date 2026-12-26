"""
Generate all publication-grade architecture diagrams for Project F1 (az-llm-gateway)
using the system-architecture-diagrams skill (diagram_kit.py).

Outputs (under az-llm-gateway/docs/diagrams/):
  1. f1_cloud_icon_clusters.{png,svg,html}  — Style 2: Cloud Icon Clusters
  2. f1_bytebytego_flow.{png,svg,html}      — Style 3: ByteByteGo Illustrated Icon Flow
  3. f1_sequence_lifecycle.{png,svg}        — Style 5: Sequence Diagram (SSE + Keyless Safety)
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

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "docs", "diagrams")
os.makedirs(OUT_DIR, exist_ok=True)


def _save_all(
    fig,
    stem: str,
    *,
    bg: str,
    html_title: str | None = None,
    html_subtitle: str = "",
    nodes: list[dict] | None = None,
    edges: list[dict] | None = None,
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
            edges=edges or [],
            bg=bg,
        )
    save_canvas(fig, png_path, bg=bg, dpi=300)
    print(f"[OK] Saved {png_path} (+ .svg" + (" + .html)" if html_title else ")"))


# =====================================================================
#  1. STYLE 2 — CLOUD ICON CLUSTERS (Azure Infra Topology)
# =====================================================================
def build_cloud_icon_clusters() -> None:
    fig, ax = new_canvas(16.6, 9.6, bg="#FFFFFF")

    # Title banner
    ax.text(
        8.30,
        9.18,
        "F1: az-llm-gateway — Azure Free-Track Infrastructure Topology (eastus2)",
        ha="center",
        va="center",
        fontsize=14.2,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.30,
        8.80,
        "Style 2: Cloud Icon Clusters · Consumption Scale-to-Zero (min=0, max=2) · Keyless Entra RBAC · 0.1 GB/day Cap",
        ha="center",
        va="center",
        fontsize=9.0,
        color="#475569",
    )

    # Outer Azure Resource Group container
    draw_cloud_cluster(
        ax,
        4.15,
        0.75,
        11.95,
        7.60,
        "Azure Resource Group: rg-azsuite-free (eastus2 · Free Track $0)",
        bg="#F8FBFF",
        border="#60A5FA",
    )

    # Left External Clusters (CI/CD + Client Entry)
    draw_cloud_cluster(ax, 0.45, 5.20, 3.15, 2.75, "CI/CD & Public Registry ($0)", bg="#F8FAFC", border="#CBD5E1")
    draw_cloud_cluster(ax, 0.45, 1.45, 3.15, 3.10, "Clients & Ingress Entry", bg="#F8FAFC", border="#CBD5E1")

    # Inner Azure Clusters inside rg-azsuite-free
    draw_cloud_cluster(
        ax,
        4.55,
        2.65,
        4.35,
        5.15,
        "cae-azsuite-free (ACA Consumption)",
        bg="#EBF5FF",
        border="#93C5FD",
    )
    draw_cloud_cluster(
        ax,
        9.60,
        5.35,
        6.10,
        2.45,
        "Security & AI Guardrails (Entra RBAC-Only)",
        bg="#EBF5FF",
        border="#93C5FD",
    )
    draw_cloud_cluster(
        ax,
        9.60,
        2.25,
        6.10,
        2.50,
        "Observability (0.1 GB/day Cap) & Upstream LLM",
        bg="#EBF5FF",
        border="#93C5FD",
    )
    draw_cloud_cluster(
        ax,
        4.55,
        0.92,
        11.15,
        1.04,
        "MCP Control Plane (Read-Only Ops)",
        bg="#F0FDF4",
        border="#86EFAC",
    )

    # ── Left Tiles ──
    draw_cloud_tile(ax, 1.30, 6.55, "GitHub Actions\nruff + pytest", kind="compute", glyph="cube", size=0.88)
    draw_cloud_tile(ax, 2.82, 6.55, "GHCR ($0)\n:sha-9993ba7", kind="storage", glyph="db", size=0.88)

    draw_cloud_tile(ax, 1.30, 3.05, "HTTPS Client\nX-API-Key", kind="network", glyph="dns", size=0.88)
    draw_cloud_tile(ax, 2.82, 3.05, "ACA Ingress\nTLS 1.3", kind="network", glyph="lb", size=0.88)

    # ── Center ACA Consumption Cluster Tiles ──
    draw_cloud_tile(
        ax,
        5.65,
        6.45,
        "az-llm-gateway\nReplica 0..2\nFastAPI + uv",
        kind="compute",
        glyph="cube",
        size=0.94,
    )
    draw_cloud_tile(
        ax,
        7.75,
        6.45,
        "Gateway Core\nRate Limit + SSE\n/livez /readyz",
        kind="compute",
        glyph="lb",
        size=0.94,
    )
    draw_cloud_tile(
        ax,
        6.70,
        3.95,
        "uami-llm-gateway\nUser-Assigned MI\n(Keyless Entra ID)",
        kind="network",
        glyph="dns",
        size=0.92,
    )

    # ── Right Top: Security & AI Guardrails ──
    draw_cloud_tile(
        ax,
        11.15,
        6.62,
        "kv-azsuite-rs04\nKey Vault (RBAC)\nSecrets User",
        kind="storage",
        glyph="cache",
        size=0.92,
    )
    draw_cloud_tile(
        ax,
        14.10,
        6.62,
        "cs-azsuite-free\nContent Safety F0\n5 RPS · Fail-Open",
        kind="ai",
        glyph="dns",
        size=0.92,
    )

    # ── Right Mid: Observability & LLM Upstream ──
    draw_cloud_tile(
        ax,
        10.75,
        3.58,
        "appi-azsuite-free\nApp Insights\nOTel Traces",
        kind="database",
        glyph="cache",
        size=0.90,
    )
    draw_cloud_tile(
        ax,
        12.70,
        3.58,
        "law-azsuite-free\nLog Analytics\n0.1 GB/day Cap",
        kind="database",
        glyph="db",
        size=0.90,
    )
    draw_cloud_tile(
        ax,
        14.65,
        3.58,
        "LLM Upstream\nFoundry / Compat\n/ Mock",
        kind="ai",
        glyph="cube",
        size=0.90,
    )

    # ── Bottom MCP Control Plane pills ──
    for cx, txt, sub in [
        (6.65, "@azure/mcp (--read-only)", "group / role / keyvault / containerapps / monitor KQL"),
        (11.10, "microsoft-learn MCP", "Live Azure CLI, SKU & region docs"),
        (14.35, "GatewayEvent v1 JSONL", "40 live events -> F2 / F4 / F5"),
    ]:
        pill = FancyBboxPatch(
            (cx - 1.78 if cx < 13 else cx - 1.15, 1.04),
            3.56 if cx < 13 else 2.30,
            0.54,
            boxstyle="round,pad=0.02,rounding_size=0.10",
            facecolor="#FFFFFF",
            edgecolor="#16A34A",
            linewidth=1.2,
            zorder=3,
        )
        ax.add_patch(pill)
        ax.text(cx, 1.41, txt, ha="center", va="center", fontsize=8.0, fontweight="bold", color="#14532D", zorder=4)
        ax.text(cx, 1.18, sub, ha="center", va="center", fontsize=6.7, color="#334155", zorder=4)

    # ── Orthogonal Connectors (clean non-overlapping channels) ──
    # Actions -> GHCR -> ACA Replica (pull)
    draw_ortho_connector(ax, [(1.76, 6.55), (2.36, 6.55)], color="#475569")
    draw_ortho_connector(ax, [(3.28, 6.55), (5.16, 6.55)], color="#16A34A", dashed=True)
    ax.text(4.02, 6.72, "image pull", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#15803D")

    # Client -> Ingress -> ACA Replica
    draw_ortho_connector(ax, [(1.76, 3.05), (2.36, 3.05)], color="#475569")
    draw_ortho_connector(ax, [(3.28, 3.05), (4.35, 3.05), (4.35, 6.22), (5.16, 6.22)], color="#2563EB")
    ax.text(4.35, 4.65, "HTTPS", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#1D4ED8",
            bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="#BFDBFE", linewidth=0.8), zorder=6)

    # Replica <-> Gateway Core & UAMI (clean below text labels at y=5.02)
    draw_ortho_connector(ax, [(6.15, 6.45), (7.26, 6.45)], color="#EA580C")
    draw_ortho_connector(ax, [(6.70, 5.02), (6.70, 4.44)], color="#7C3AED", dashed=True)
    ax.plot([5.65, 7.75], [5.02, 5.02], color="#7C3AED", linewidth=1.2, linestyle="--", zorder=2)

    # UAMI -> Key Vault & Content Safety (RBAC channel at x=9.15)
    draw_ortho_connector(ax, [(7.18, 3.95), (9.15, 3.95), (9.15, 6.62), (10.67, 6.62)], color="#16A34A")
    ax.text(9.15, 5.35, "Entra RBAC", ha="center", va="center", fontsize=6.9, fontweight="bold", color="#15803D",
            bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="#86EFAC", linewidth=0.8), zorder=6)
    draw_ortho_connector(ax, [(11.63, 6.62), (13.62, 6.62)], color="#0D9488", dashed=True)
    ax.text(12.62, 6.78, "keyless token", ha="center", va="bottom", fontsize=6.8, color="#0F766E")

    # Gateway Core -> App Insights -> Log Analytics
    draw_ortho_connector(ax, [(8.24, 6.15), (9.38, 6.15), (9.38, 3.58), (10.28, 3.58)], color="#2563EB")
    draw_ortho_connector(ax, [(11.22, 3.58), (12.23, 3.58)], color="#2563EB")
    ax.text(9.38, 4.68, "OTel", ha="center", va="center", fontsize=6.9, fontweight="bold", color="#1D4ED8",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#BFDBFE", linewidth=0.8), zorder=6)

    # Gateway Core -> LLM Upstream (routed cleanly between top/mid right clusters at y=5.04)
    draw_ortho_connector(
        ax,
        [(8.24, 6.45), (8.98, 6.45), (8.98, 5.04), (14.65, 5.04), (14.65, 4.06)],
        color="#0D9488",
    )
    ax.text(
        12.15,
        5.04,
        "OpenAI-Compat HTTPS (fast / strong + fallback)",
        ha="center",
        va="center",
        fontsize=7.0,
        fontweight="bold",
        color="#0F766E",
        bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="#99F6E4", linewidth=0.8),
        zorder=6,
    )

    # Log Analytics -> MCP Control Plane (KQL) & JSONL Spine (route cleanly below label & clear of MCP header text)
    draw_ortho_connector(ax, [(12.70, 2.24), (12.70, 2.04), (8.15, 2.04), (8.15, 1.60)], color="#16A34A", dashed=True)
    draw_ortho_connector(ax, [(12.70, 2.24), (12.70, 2.04), (14.35, 2.04), (14.35, 1.60)], color="#16A34A", dashed=True)
    ax.text(
        10.70,
        2.06,
        "KQL queries (ContainerAppConsoleLogs_CL / AppTraces)",
        ha="center",
        va="center",
        fontsize=6.8,
        fontweight="bold",
        color="#15803D",
        bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#BBF7D0", linewidth=0.8),
        zorder=6,
    )

    # Footer legend caption
    ax.text(
        8.30,
        0.34,
        "F1 Verified Live: 40 GatewayEvent v1 records · 401 Auth · 422 Prompt Cap · 429 Token-Bucket · Keyless Content Safety F0 · 0.1 GB/day Cap",
        ha="center",
        va="center",
        fontsize=8.2,
        color="#475569",
    )

    nodes_meta = [
        {"id": "aca", "title": "az-llm-gateway (ACA Consumption)", "zone": "cae-azsuite-free", "source_file": "az-llm-gateway/app/main.py", "explanation": "FastAPI + uv gateway running on Consumption plan (minReplicas=0, maxReplicas=2)."},
        {"id": "uami", "title": "uami-llm-gateway", "zone": "rg-azsuite-free", "source_file": "az-llm-gateway/docs/rbac-notes.md", "explanation": "User-Assigned Managed Identity holding only Key Vault Secrets User and Cognitive Services User."},
        {"id": "kv", "title": "kv-azsuite-rs04", "zone": "Security & AI Guardrails", "source_file": "az-llm-gateway/scripts/setup_azure_free.ps1", "explanation": "RBAC-only Azure Key Vault storing gateway-api-key and appinsights-conn."},
        {"id": "cs", "title": "cs-azsuite-free (F0)", "zone": "Security & AI Guardrails", "source_file": "az-llm-gateway/app/services/safety.py", "explanation": "Azure AI Content Safety Free F0 (5,000 text records/mo, 5 RPS) authenticated via keyless Entra ID."},
        {"id": "law", "title": "law-azsuite-free + appi-azsuite-free", "zone": "Observability", "source_file": "az-llm-gateway/app/core/logging.py", "explanation": "Workspace-based Application Insights + Log Analytics capped hard at 0.1 GB/day."},
    ]
    _save_all(
        fig,
        "f1_cloud_icon_clusters",
        bg="#FFFFFF",
        html_title="F1: az-llm-gateway — Cloud Icon Clusters (Azure eastus2)",
        html_subtitle="Azure Container Apps Consumption + Key Vault RBAC + Keyless Content Safety F0 + OTel/KQL",
        nodes=nodes_meta,
    )


# =====================================================================
#  2. STYLE 3 — BYTEBYTEGO ILLUSTRATED ICON FLOW
# =====================================================================
def build_bytebytego_flow() -> None:
    fig, ax = new_canvas(13.6, 11.4, bg="#FFFFFF")

    # Header
    ax.text(
        6.80,
        11.02,
        "How F1 (az-llm-gateway) Processes & Observes Every LLM Request",
        ha="center",
        va="center",
        fontsize=14.0,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        6.80,
        10.66,
        "Style 3: ByteByteGo Illustrated Icon Flow · Keyless Entra Auth · SSE TTFT/TPOT · Fail-Open F0 Safety · @azure/mcp KQL",
        ha="center",
        va="center",
        fontsize=8.6,
        color="#475569",
    )

    # ── Top Clients ──
    draw_bbg_node(ax, 2.35, 9.60, 0.88, 0.62, fill="#FEF08A", icon="browser", label_below="CLI / curl")
    draw_bbg_node(ax, 4.75, 9.60, 0.88, 0.62, fill="#FDE047", icon="browser", label_below="F2 / F3 Agents")
    draw_bbg_node(ax, 7.15, 9.56, 0.64, 0.70, fill="#FDE047", icon="mobile", label_below="Smoke Suite")

    # ── ① HTTPS Ingress + Auth + Rate Limit Gateway Box ──
    draw_bbg_node(ax, 4.05, 7.35, 2.30, 1.30, fill="#F3E8FF", icon="code")
    draw_bbg_step_label(ax, 6.65, 8.40, 1, "ACA HTTPS Ingress", badge_fill="#EDE9FE")
    ax.text(6.65, 7.98, "X-API-Key (401 guard)\n+ Prompt Cap (4000 chars)", ha="left", va="center", fontsize=8.0, color="#334155")

    draw_bbg_arrow(ax, (3.15, 9.24), (4.55, 8.70), rad=-0.16)
    draw_bbg_arrow(ax, (5.19, 9.18), (5.19, 8.70))
    draw_bbg_arrow(ax, (7.15, 9.24), (5.85, 8.70), rad=0.16)

    # ── ② Token-Bucket Rate Limiter (Left of Gateway) ──
    draw_brand_logo(ax, 1.75, 8.05, "iso_cubes", scale=1.05)
    draw_bbg_step_label(ax, 0.72, 7.30, 2, "Rate Limiter", badge_fill="#ECFCCB")
    ax.text(1.75, 6.95, "5 rps · burst 10\n-> HTTP 429", ha="center", va="top", fontsize=7.8, color="#334155")
    draw_bbg_arrow(ax, (4.00, 8.05), (2.32, 8.05))

    # ── ⑤ Key Vault + User-Assigned Managed Identity (Top Right) ──
    draw_brand_logo(ax, 11.45, 9.45, "user_avatar", scale=1.05)
    ax.text(11.45, 8.85, "uami-llm-gateway\n(Managed Identity)", ha="center", va="top", fontsize=8.4, color="#1E293B")

    draw_bbg_node(ax, 9.85, 6.75, 3.20, 1.30, fill="#FFEDD5")
    ax.text(11.20, 7.50, "Azure Key Vault\nkv-azsuite-rs04 (RBAC)", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#1E293B")
    ax.text(11.20, 7.00, "gateway-api-key · appinsights-conn", ha="center", va="center", fontsize=7.2, color="#475569")
    draw_bbg_step_label(ax, 10.18, 7.75, 5, "", badge_fill="#FED7AA")
    draw_brand_logo(ax, 12.60, 7.02, "auth_badge", scale=0.92)
    draw_bbg_arrow(ax, (11.45, 8.38), (11.45, 8.08))

    # ── ③ Content Safety F0 & ④ LLM Route Layer (Middle Dotted Group) ──
    draw_bbg_group(ax, 1.05, 4.65, 8.05, 1.75, fill="#FFFFFF", dotted=True)
    ax.text(8.98, 6.56, "Gateway Pipeline (FastAPI + uv)", ha="right", va="center", fontsize=8.9, fontweight="bold", color="#334155", zorder=5)

    draw_bbg_node(ax, 1.32, 5.02, 2.35, 0.88, title="Safety F0\n5 RPS · Entra", fill="#DCFCE7", icon="chip")
    draw_bbg_step_label(ax, 1.55, 4.82, 3, "Content Safety", badge_fill="#DCFCE7")

    draw_bbg_node(ax, 3.95, 5.02, 2.35, 0.88, title="Fast / Strong\n+ Fallback", fill="#DBEAFE", icon="chip")
    draw_bbg_step_label(ax, 4.22, 4.82, 4, "Route & Fallback", badge_fill="#DBEAFE")

    draw_bbg_node(ax, 6.55, 5.02, 2.30, 0.88, title="SSE Stream\nTTFT / TPOT", fill="#DBEAFE", icon="chip")
    draw_bbg_step_label(ax, 6.85, 4.82, 6, "SSE Streaming", badge_fill="#DBEAFE")

    # Arrows into Gateway Pipeline (cleanly into top of each pill, zero text crossing)
    draw_bbg_arrow(ax, (4.55, 7.30), (2.48, 5.95), rad=0.14)
    draw_bbg_arrow(ax, (5.15, 7.30), (5.12, 5.95))
    draw_bbg_arrow(ax, (5.85, 7.30), (7.68, 5.95), rad=-0.14)
    # Key Vault -> Pipeline secret refs
    draw_bbg_arrow(ax, (9.80, 7.18), (9.14, 5.85), rad=0.14)

    # ── Lower Left: GatewayEvent v1 JSONL Spine (⑨) ──
    draw_bbg_group(ax, 0.85, 2.55, 3.55, 1.25, fill="#F7FEE7", dotted=True)
    ax.text(2.12, 3.16, "GatewayEvent v1\nJSONL & OTel Emitter\n(prompt_sha256, cost)", ha="center", va="center", fontsize=8.3, color="#1E293B")
    draw_brand_logo(ax, 3.78, 3.16, "branch_tree", scale=1.0)
    draw_bbg_step_label(ax, 1.05, 3.98, 9, "Shared Spine", badge_fill="#ECFCCB")

    draw_bbg_arrow(ax, (2.65, 4.62), (2.78, 3.84), dashed=True, highlight=False, envelope=True)
    draw_bbg_arrow(ax, (4.85, 4.62), (3.65, 3.84), rad=0.12, dashed=True, highlight=False, envelope=True)

    # Downstream Consumers (F2 SQL, F4 Flink, F5 Databricks)
    draw_brand_logo(ax, 2.62, 1.55, "queue_plus", scale=1.20)
    ax.text(2.62, 1.05, "Downstream Suite\nF2 Azure SQL · F4 Flink · F5 ML", ha="center", va="top", fontsize=8.0, color="#1E293B")
    draw_bbg_arrow(ax, (2.62, 2.50), (2.62, 1.92))

    # ── Lower Center: Upstream LLM Providers + Fail-Open Safety Badge ──
    draw_bbg_group(ax, 5.05, 0.90, 4.15, 2.75, fill="#FFFBEB", dotted=True)
    ax.text(7.12, 3.38, "Upstream Inference Providers", ha="center", va="center", fontsize=9.2, fontweight="bold", color="#1E293B")
    ax.text(7.12, 3.04, "(Zero-code switch via LLM_PROVIDER)", ha="center", va="center", fontsize=7.5, color="#475569")

    draw_bbg_cylinder(ax, 6.00, 2.15, fill="#FDE047")
    ax.text(6.00, 1.62, "Foundry /\nOpenAI-Compat", ha="center", va="top", fontsize=7.6, color="#1E293B")

    draw_bbg_cylinder(ax, 8.25, 2.15, fill="#FEF08A")
    ax.text(8.25, 1.62, "Mock Provider\n(Offline / CI)", ha="center", va="top", fontsize=7.6, color="#1E293B")

    draw_bbg_arrow(ax, (5.65, 4.62), (6.00, 3.70), rad=0.08)
    draw_bbg_arrow(ax, (7.75, 4.62), (8.20, 3.70), rad=-0.08)

    # ── Lower Right: ⑦ Observability & ⑧ @azure/mcp Control Plane ──
    draw_bbg_group(ax, 9.85, 1.78, 3.20, 4.22, fill="#FAF5FF", dotted=True)
    draw_bbg_step_label(ax, 10.18, 5.70, 7, "Azure Monitor", badge_fill="#EDE9FE")

    draw_brand_logo(ax, 11.45, 5.00, "prometheus", scale=0.90)
    ax.text(11.45, 4.60, "OpenTelemetry SDK\n(appi-azsuite-free)", ha="center", va="top", fontsize=7.9, color="#1E293B")

    draw_brand_logo(ax, 11.45, 3.68, "elasticsearch", scale=0.90)
    ax.text(11.45, 3.30, "Log Analytics\n0.1 GB/day Hard Cap", ha="center", va="top", fontsize=7.9, color="#1E293B")

    draw_brand_logo(ax, 11.45, 2.48, "pie_chart", scale=0.80)
    ax.text(11.45, 2.12, "KQL Analytics", ha="center", va="top", fontsize=7.8, color="#1E293B")

    draw_bbg_arrow(ax, (8.88, 5.38), (9.82, 5.05))
    draw_bbg_arrow(ax, (11.45, 4.22), (11.45, 3.98))

    # ⑧ @azure/mcp Control Plane (Bottom Right)
    draw_brand_logo(ax, 11.45, 0.96, "clipboard_log", scale=0.95)
    draw_bbg_step_label(ax, 10.10, 1.05, 8, "", badge_fill="#DCFCE7")
    ax.text(11.45, 0.45, "@azure/mcp (--read-only)\nKQL · RBAC · Resource Audits", ha="center", va="top", fontsize=8.1, fontweight="bold", color="#1E293B")
    draw_bbg_arrow(ax, (11.45, 1.32), (11.45, 1.74))

    nodes_meta = [
        {"id": "ingress", "step": 1, "title": "ACA HTTPS Ingress & Auth", "source_file": "az-llm-gateway/app/core/auth.py", "explanation": "Enforces X-API-Key auth (401) and 4000-char prompt limit (422)."},
        {"id": "ratelimit", "step": 2, "title": "Token-Bucket Rate Limiter", "source_file": "az-llm-gateway/app/services/ratelimit.py", "explanation": "In-memory token bucket (5 rps, burst 10) rejecting excess load with HTTP 429 before burning upstream quota."},
        {"id": "safety", "step": 3, "title": "Azure AI Content Safety F0", "source_file": "az-llm-gateway/app/services/safety.py", "explanation": "Keyless Entra Managed Identity check (5 RPS cap) with configurable fail-open error_bypass."},
        {"id": "router", "step": 4, "title": "LLM Router & Fallback", "source_file": "az-llm-gateway/app/services/llm.py", "explanation": "Routes fast/strong requests with automatic secondary fallback and malformed payload 502 guard."},
        {"id": "kv", "step": 5, "title": "Azure Key Vault (RBAC)", "source_file": "az-llm-gateway/scripts/setup_azure_free.ps1", "explanation": "Stores secrets accessed read-only by uami-llm-gateway via Key Vault Secrets User role."},
        {"id": "sse", "step": 6, "title": "SSE Streaming Engine", "source_file": "az-llm-gateway/app/api/chat.py", "explanation": "Streams delta tokens over SSE while measuring exact TTFT and TPOT latency metrics."},
        {"id": "otel", "step": 7, "title": "OpenTelemetry & Log Analytics", "source_file": "az-llm-gateway/app/core/logging.py", "explanation": "Exports structured GatewayEvent v1 JSON logs and AppTraces under a hard 0.1 GB/day cap."},
        {"id": "mcp", "step": 8, "title": "@azure/mcp Control Plane", "source_file": "az-llm-gateway/docs/mcp-session-log.md", "explanation": "Inspects Container Apps, RBAC, Key Vault metadata, and runs KQL queries via MCP."},
        {"id": "spine", "step": 9, "title": "GatewayEvent v1 JSONL Spine", "source_file": "shared/schemas/gateway_event.py", "explanation": "Canonical event contract feeding F2 Azure SQL, F4 Kafka/Flink, and F5 Databricks router training."},
    ]
    _save_all(
        fig,
        "f1_bytebytego_flow",
        bg="#FFFFFF",
        html_title="F1: az-llm-gateway — ByteByteGo Illustrated Icon Flow",
        html_subtitle="Numbered end-to-end request, safety, streaming, and Azure MCP observability flow",
        nodes=nodes_meta,
    )


# =====================================================================
#  3. STYLE 5 — SEQUENCE DIAGRAM (Live POST /v1/chat/stream Trace)
# =====================================================================
def build_sequence_lifecycle() -> None:
    fig, ax = new_canvas(17.2, 10.6, bg="#FAFBFD")

    ax.text(
        8.60,
        10.16,
        "F1: az-llm-gateway — Live SSE Request, Keyless Safety & OTel Sequence Trace",
        ha="center",
        va="center",
        fontsize=14.5,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.60,
        9.76,
        "Style 5: Sequence Diagram · Verified on Azure Container Apps (eastus2) with UAMI, Content Safety F0, and App Insights",
        ha="center",
        va="center",
        fontsize=9.0,
        color="#475569",
    )

    xs = [1.55, 4.40, 7.25, 10.10, 12.95, 15.70]
    y_top, y_bot = 9.25, 0.55

    draw_lifeline(ax, xs[0], y_top, y_bot, "Client", "curl / Agent", "slate", w=2.05)
    draw_lifeline(ax, xs[1], y_top, y_bot, "ACA Gateway", "FastAPI + uv", "blue", w=2.15)
    draw_lifeline(ax, xs[2], y_top, y_bot, "Entra UAMI", "uami-llm-gateway", "purple", w=2.20)
    draw_lifeline(ax, xs[3], y_top, y_bot, "Content Safety", "F0 (5 RPS Free)", "green", w=2.15)
    draw_lifeline(ax, xs[4], y_top, y_bot, "LLM Upstream", "Foundry / Mock", "amber", w=2.15)
    draw_lifeline(ax, xs[5], y_top, y_bot, "Azure Monitor", "AppInsights + LAW", "teal", w=2.20)

    # Activation bars
    draw_activation_bar(ax, xs[1], 8.05, 1.15, "blue")
    draw_activation_bar(ax, xs[2], 6.45, 5.75, "purple")
    draw_activation_bar(ax, xs[3], 5.65, 4.45, "green")
    draw_activation_bar(ax, xs[4], 4.00, 2.35, "amber")
    draw_activation_bar(ax, xs[5], 2.05, 1.25, "teal")

    # Frame 1: Rate-Limit Rejection Branch
    draw_seq_frame(ax, 0.70, 6.72, 4.70, 0.92, kind="alt", condition="Token Bucket Empty (burst > 10)")
    # Frame 2: Content Safety F0 Fail-Open Branch
    draw_seq_frame(ax, 3.65, 4.35, 7.25, 1.05, kind="alt", condition="F0 > 5 RPS (429) -> SAFETY_FAIL_CLOSED=false")
    # Frame 3: SSE Streaming Loop
    draw_seq_frame(ax, 0.70, 2.22, 13.05, 1.98, kind="loop", condition="SSE token deltas (measure TTFT & TPOT)")

    # Sequence messages
    draw_seq_message(ax, xs[0], xs[1], 8.04, "POST /v1/chat/stream (X-API-Key)", step=1, color="#1E3A8A")
    draw_seq_message(ax, xs[1], xs[1], 7.82, "Verify Key Vault secret ref + Prompt <= 4000", step=2, color="#2563EB")
    draw_seq_message(ax, xs[1], xs[0], 6.96, "429 Too Many Requests (outcome=rate_limited)", step="2b", is_return=True, color="#DC2626")

    draw_seq_message(ax, xs[1], xs[2], 6.38, "DefaultAzureCredential(AZURE_CLIENT_ID)", step=3, color="#6D28D9")
    draw_seq_message(ax, xs[2], xs[1], 5.88, "Entra Bearer Token (cognitiveservices)", step=4, is_return=True, color="#6D28D9")

    draw_seq_message(ax, xs[1], xs[3], 5.55, "POST /contentsafety/text:analyze", step=5, color="#15803D")
    draw_seq_message(ax, xs[3], xs[1], 4.62, "allow (sev < 4) OR error_bypass (on 429)", step=6, is_return=True, color="#15803D")

    draw_seq_message(ax, xs[1], xs[4], 3.64, "chat.completions.create(stream=True)", step=7, color="#B45309")
    draw_seq_message(ax, xs[4], xs[1], 3.04, "token delta chunks", step=8, is_return=True, color="#B45309")
    draw_seq_message(ax, xs[1], xs[0], 2.46, "SSE event: delta ... + event: done (ttft_ms, tpot_ms)", step=9, is_return=True, color="#1E3A8A")

    draw_seq_message(ax, xs[1], xs[5], 1.72, "Emit GatewayEvent v1 JSON + OTel Span (0.1 GB/day cap)", step=10, is_async=True, color="#0F766E")
    draw_seq_message(ax, xs[5], xs[1], 1.28, "Indexed in ContainerAppConsoleLogs_CL & AppTraces", step=11, is_return=True, color="#0F766E")

    _save_all(fig, "f1_sequence_lifecycle", bg="#FAFBFD")


if __name__ == "__main__":
    build_cloud_icon_clusters()
    build_bytebytego_flow()
    build_sequence_lifecycle()
