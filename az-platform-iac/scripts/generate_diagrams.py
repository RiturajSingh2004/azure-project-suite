"""
Generate publication-grade architecture & OIDC sequence diagrams for Project F6 (az-platform-iac)
using the system-architecture-diagrams skill (diagram_kit.py).

Outputs (under az-platform-iac/docs/diagrams/):
  1. f6_cloud_icon_clusters.{png,svg,html} — Style 2: Cloud Icon Clusters
  2. f6_bytebytego_flow.{png,svg,html}     — Style 3: ByteByteGo Illustrated Icon Flow
  3. f6_oidc_whatif_sequence.{png,svg}     — Style 5: Sequence Diagram (GitHub OIDC + what-if + Ops Agent)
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
#  1. STYLE 2 — CLOUD ICON CLUSTERS (Bicep IaC + OIDC + Policy + Ops)
# =====================================================================
def build_cloud_icon_clusters() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")

    ax.text(
        8.30,
        9.00,
        "F6: az-platform-iac — Modular Bicep IaC, OIDC Governance & Read-Only Ops Topology",
        ha="center",
        va="center",
        fontsize=14.0,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.30,
        8.62,
        "Style 2: Cloud Icon Clusters · Zero-Secret GitHub OIDC · Live Bicep what-if · Azure Policy · Read-Only Drift Auditor ($0)",
        ha="center",
        va="center",
        fontsize=8.6,
        color="#475569",
    )

    # Left External: GitHub Actions & Local Read-Only Ops Agent
    draw_cloud_cluster(ax, 0.45, 5.05, 3.25, 2.85, "GitHub Actions OIDC (Zero Secrets)", bg="#F8FAFC", border="#CBD5E1")
    draw_cloud_cluster(ax, 0.45, 1.25, 3.25, 3.25, "Read-Only Ops & MCP Audits", bg="#F8FAFC", border="#CBD5E1")

    # Right Outer: Azure Control Plane & rg-azsuite-free
    draw_cloud_cluster(
        ax,
        4.20,
        0.75,
        11.95,
        7.35,
        "Azure Subscription Control Plane + rg-azsuite-free (Codified F1-F3 Free Track $0)",
        bg="#F8FBFF",
        border="#60A5FA",
    )

    # Inner Clusters
    draw_cloud_cluster(ax, 4.55, 4.55, 5.45, 3.00, "Entra OIDC Federation & ARM Governance", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.45, 4.55, 5.35, 3.00, "Modular Bicep Stack (main.bicep · 5 Modules)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 4.55, 1.25, 5.45, 2.75, "Azure Policy Guardrails (Tenant + Custom)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.45, 1.25, 5.35, 2.75, "Live Verification & ADR-001", bg="#F0FDF4", border="#86EFAC")

    # Left tiles
    draw_cloud_tile(ax, 1.30, 6.45, "PR / Weekly Cron\nBicep Lint + Test\nwhat-if Preview", kind="compute", glyph="cube", size=0.86)
    draw_cloud_tile(ax, 2.88, 6.45, "GitHub OIDC\nid-token: write\nZero Secrets", kind="network", glyph="dns", size=0.86)

    draw_cloud_tile(ax, 1.30, 2.88, "Ops Auditor\n8 Controls (PASS)\nMutation Blocked", kind="ai", glyph="cube", size=0.86)
    draw_cloud_tile(ax, 2.88, 2.88, "@azure/mcp\n--read-only\nPolicy & RBAC", kind="network", glyph="lb", size=0.86)

    # Entra OIDC & ARM tiles
    draw_cloud_tile(ax, 5.90, 6.02, "uami-gh-oidc-ci\nReader Only\nrg-azsuite-free", kind="storage", glyph="cache", size=0.90)
    draw_cloud_tile(ax, 8.55, 6.02, "ARM what-if API\nproviderNoRbac\nApproval Gate CD", kind="network", glyph="lb", size=0.90)

    # Modular Bicep Stack tiles
    draw_cloud_tile(ax, 11.85, 6.02, "F1 Foundations\nLAW · AppInsights\nKV · UAMI · ACA", kind="compute", glyph="cube", size=0.90)
    draw_cloud_tile(ax, 14.45, 6.02, "F2 & F3 Data\nSQL AutoPause\nSearch · Cosmos", kind="database", glyph="db", size=0.90)

    # Azure Policy tiles
    draw_cloud_tile(ax, 5.90, 2.60, "Inherited Policies\nsys.mfa-delete\nblockwesteurope", kind="network", glyph="dns", size=0.88)
    draw_cloud_tile(ax, 8.55, 2.60, "Custom Bicep Pol\nDeny Public Blob\nFree Search SKU", kind="storage", glyph="cache", size=0.88)

    # Verification Pills
    for y_p, txt, sub in [
        (2.96, "Live Bicep Build/Lint + ARM what-if: Succeeded", "Bicep v0.50.24 · 0 errors/warnings · 0 destructive deletes"),
        (2.18, "Live Read-Only Ops Audit: 8/8 Controls PASS", "0.1 GB LAW · KV RBAC · SQL AutoPause · Free Search/Cosmos"),
        (1.40, "ADR-001: OIDC Approval Gate vs Entra PIM ($0)", "Replaces paid Entra P2 PIM with GitHub Env reviewers + MFA"),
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

    # Connectors
    draw_ortho_connector(ax, [(1.76, 6.45), (2.42, 6.45)], color="#475569")
    draw_ortho_connector(ax, [(3.34, 6.45), (4.38, 6.45), (4.38, 6.02), (5.42, 6.02)], color="#2563EB")
    ax.text(3.90, 6.60, "JWT OIDC", ha="center", va="bottom", fontsize=6.5, fontweight="bold", color="#1D4ED8")

    draw_ortho_connector(ax, [(6.38, 6.02), (8.07, 6.02)], color="#2563EB")
    draw_ortho_connector(ax, [(9.03, 6.02), (11.37, 6.02)], color="#7C3AED")
    ax.text(10.22, 6.18, "what-if", ha="center", va="bottom", fontsize=6.7, fontweight="bold", color="#6D28D9")
    draw_ortho_connector(ax, [(12.33, 6.02), (13.97, 6.02)], color="#7C3AED")

    # ARM <-> Policies & Verification
    draw_ortho_connector(ax, [(8.55, 4.55), (8.55, 4.00)], color="#EA580C", dashed=True)
    ax.text(8.55, 4.28, "Policy Eval", ha="center", va="center", fontsize=6.4, fontweight="bold", color="#C2410C",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#FED7AA", linewidth=0.8), zorder=6)

    draw_ortho_connector(ax, [(14.45, 4.55), (14.45, 4.00)], color="#16A34A", dashed=True)
    ax.text(14.45, 4.28, "8/8 Audit", ha="center", va="center", fontsize=6.4, fontweight="bold", color="#15803D",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#BBF7D0", linewidth=0.8), zorder=6)

    # Read-Only Ops Agent -> Azure Control Plane
    draw_ortho_connector(ax, [(3.34, 2.88), (4.20, 2.88)], color="#0D9488", dashed=True)
    draw_ortho_connector(ax, [(1.76, 2.88), (2.42, 2.88)], color="#0D9488")

    ax.text(
        8.30,
        0.34,
        "F6 Live Verified: Bicep v0.50.24 build/lint clean · ARM what-if Succeeded · 8/8 Live Free-Track Controls PASS · 10/10 pytest passed",
        ha="center",
        va="center",
        fontsize=8.0,
        color="#475569",
    )

    nodes_meta = [
        {"id": "bicep", "title": "Modular Bicep Stack", "source_file": "az-platform-iac/infra/main.bicep", "explanation": "Codifies F1-F3 (observability, security/KV, ACA env, SQL Free AutoPause, Blob/Search/Cosmos Free)."},
        {"id": "policy", "title": "Azure Policy Free Guardrails", "source_file": "az-platform-iac/infra/policies/free_track_guardrails.bicep", "explanation": "Denies public blob access and paid Search SKUs; audits non-RBAC Key Vaults."},
        {"id": "oidc", "title": "GitHub OIDC Workflow", "source_file": ".github/workflows/f6-bicep-whatif-drift.yml", "explanation": "Passwordless PR what-if and weekly Monday drift checks via azure/login@v3 + azure/bicep-deploy@v2."},
        {"id": "ops", "title": "Read-Only Ops & Drift Agent", "source_file": "az-platform-iac/ops_agent/auditor.py", "explanation": "Strictly allowlisted read-only auditor enforcing 8 Free-Track controls with zero mutation permissions."},
    ]
    _save_all(
        fig,
        "f6_cloud_icon_clusters",
        bg="#FFFFFF",
        html_title="F6: az-platform-iac — Cloud Icon Clusters (Bicep + OIDC + Policy)",
        html_subtitle="Zero-secret Bicep IaC governance, Azure Policy guardrails, and Read-Only Ops Agent",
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
        "How F6 (az-platform-iac) Governs F1-F3 With Zero-Secret Bicep & Drift Audits",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        6.80,
        10.66,
        "Style 3: ByteByteGo Illustrated Icon Flow · PR -> Bicep Lint -> OIDC Exchange -> ARM what-if -> Policy -> Read-Only Ops Agent",
        ha="center",
        va="center",
        fontsize=8.3,
        color="#475569",
    )

    # Top Triggers
    draw_bbg_node(ax, 2.35, 9.55, 0.88, 0.60, fill="#FEF08A", icon="browser", label_below="GitHub PR")
    draw_bbg_node(ax, 4.75, 9.55, 0.88, 0.60, fill="#FDE047", icon="browser", label_below="Weekly Cron")
    draw_bbg_node(ax, 7.15, 9.51, 0.64, 0.68, fill="#FDE047", icon="mobile", label_below="Local Ops CLI")

    # ① GitHub Actions OIDC Runner
    draw_bbg_node(ax, 4.05, 7.30, 2.30, 1.28, fill="#F3E8FF", icon="code")
    draw_bbg_step_label(ax, 6.62, 8.34, 1, "OIDC Workflow", badge_fill="#EDE9FE")
    ax.text(6.62, 7.86, "id-token: write\nZero stored secrets", ha="left", va="center", fontsize=8.0, color="#334155")

    draw_bbg_arrow(ax, (3.15, 9.18), (4.55, 8.62), rad=-0.16)
    draw_bbg_arrow(ax, (5.19, 9.12), (5.19, 8.62))
    draw_bbg_arrow(ax, (7.15, 9.18), (5.85, 8.62), rad=0.16)

    # ② Modular Bicep Templates (Left)
    draw_brand_logo(ax, 1.75, 7.96, "iso_cubes", scale=1.05)
    draw_bbg_step_label(ax, 0.50, 7.22, 2, "5 Bicep Modules", badge_fill="#ECFCCB")
    ax.text(1.75, 6.88, "bicep build & lint\n0 warnings", ha="center", va="top", fontsize=7.8, color="#334155")
    draw_bbg_arrow(ax, (4.00, 7.96), (2.32, 7.96))

    # ⑤ Entra ID Federated Identity (Top Right)
    draw_brand_logo(ax, 11.45, 9.42, "user_avatar", scale=1.02)
    ax.text(11.45, 8.82, "Dual Identities\nCI Reader vs CD Gate", ha="center", va="top", fontsize=8.1, color="#1E293B")

    draw_bbg_node(ax, 9.85, 6.72, 3.20, 1.28, fill="#FFEDD5")
    ax.text(11.62, 7.50, "Entra OIDC Trust\nuami-gh-oidc-ci", ha="center", va="center", fontsize=8.6, fontweight="bold", color="#1E293B")
    ax.text(11.12, 6.96, "ADR-001: $0 vs paid Entra P2 PIM", ha="center", va="center", fontsize=7.1, color="#475569")
    draw_bbg_step_label(ax, 10.18, 7.66, 5, "", badge_fill="#FED7AA")
    draw_brand_logo(ax, 12.64, 7.00, "auth_badge", scale=0.84)
    draw_bbg_arrow(ax, (11.45, 8.34), (11.45, 8.04))

    # ③④⑥ Validation, what-if & Policy Gate (Middle Dotted Group)
    draw_bbg_group(ax, 1.05, 4.45, 8.05, 2.02, fill="#FFFFFF", dotted=True)
    ax.text(
        5.08,
        6.20,
        "Pre-Deployment Governance Pipeline (Build -> what-if -> Azure Policy)",
        ha="center",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color="#334155",
        zorder=5,
    )

    draw_bbg_node(ax, 1.26, 4.94, 2.18, 0.88, title="Bicep Lint\n+ 10 Pytest", fill="#DBEAFE", icon="chip")
    draw_bbg_step_label(ax, 1.48, 4.68, 3, "v0.50.24 OK", badge_fill="#DBEAFE")

    draw_bbg_node(ax, 3.96, 4.94, 2.18, 0.88, title="ARM what-if\nDrift Diff", fill="#EDE9FE", icon="chip")
    draw_bbg_step_label(ax, 4.18, 4.68, 4, "0 Deletes", badge_fill="#EDE9FE")

    draw_bbg_node(ax, 6.66, 4.94, 2.18, 0.88, title="Azure Policy\nGuardrails", fill="#DCFCE7", icon="chip")
    draw_bbg_step_label(ax, 6.90, 4.68, 6, "Deny Paid", badge_fill="#DCFCE7")

    draw_bbg_arrow(ax, (5.15, 7.26), (5.15, 6.50))
    draw_bbg_arrow(ax, (3.46, 5.38), (3.94, 5.38))
    draw_bbg_arrow(ax, (6.16, 5.38), (6.64, 5.38))
    draw_bbg_arrow(ax, (9.80, 7.15), (9.14, 5.88), rad=0.14)

    # ⑨ Read-Only Ops Guardrail (Bottom Left)
    draw_bbg_group(ax, 0.85, 2.38, 3.60, 1.32, fill="#F7FEE7", dotted=True)
    ax.text(2.14, 3.04, "Read-Only Ops Agent\nAllowlist Guard\n(Blocks all writes)", ha="center", va="center", fontsize=8.1, color="#1E293B")
    draw_brand_logo(ax, 3.84, 3.04, "branch_tree", scale=1.0)
    draw_bbg_step_label(ax, 1.05, 3.88, 9, "Read-Only", badge_fill="#ECFCCB")

    draw_bbg_arrow(ax, (2.65, 4.42), (2.78, 3.74), dashed=True, highlight=False, envelope=True)

    draw_brand_logo(ax, 2.65, 1.44, "queue_plus", scale=1.15)
    ax.text(2.65, 0.94, "Tenant Policy Guard\nsys.mfa-delete active", ha="center", va="top", fontsize=7.8, color="#1E293B")
    draw_bbg_arrow(ax, (2.65, 2.34), (2.65, 1.82))

    # ⑦ Live Governed rg-azsuite-free (Bottom Center)
    draw_bbg_group(ax, 5.05, 0.85, 4.15, 2.85, fill="#FFFBEB", dotted=True)
    draw_bbg_step_label(ax, 5.36, 3.42, 7, "", badge_fill="#FEF3C7")
    ax.text(5.68, 3.42, "Governed rg-azsuite-free ($0)", ha="left", va="center", fontsize=8.6, fontweight="bold", color="#1E293B")
    ax.text(7.12, 3.08, "Strictly isolated from Paid Track rg-azsuite-paid", ha="center", va="center", fontsize=7.0, color="#475569")

    draw_bbg_cylinder(ax, 6.00, 2.15, fill="#93C5FD")
    ax.text(6.00, 1.62, "F1 Foundations\nLAW 0.1GB · KV\nUAMI · ACA Env", ha="center", va="top", fontsize=7.3, color="#1E293B")

    draw_bbg_cylinder(ax, 8.25, 2.15, fill="#FDE047")
    ax.text(8.25, 1.62, "F2 + F3 Data\nSQL AutoPause\nSearch · Cosmos", ha="center", va="top", fontsize=7.3, color="#1E293B")

    draw_bbg_arrow(ax, (5.65, 4.42), (6.00, 3.72), rad=0.08)
    draw_bbg_arrow(ax, (7.75, 4.42), (8.20, 3.72), rad=-0.08)

    # ⑧ Live Compliance & Drift Report (Bottom Right)
    draw_bbg_group(ax, 9.85, 1.44, 3.20, 4.46, fill="#FAF5FF", dotted=True)
    draw_bbg_step_label(ax, 10.18, 5.60, 8, "Compliance Audit", badge_fill="#EDE9FE")

    draw_brand_logo(ax, 11.45, 4.92, "pie_chart", scale=0.88)
    ax.text(11.45, 4.52, "Live Controls Score\n8 / 8 PASS (0 FAIL)", ha="center", va="top", fontsize=7.8, color="#1E293B")

    draw_brand_logo(ax, 11.45, 3.62, "prometheus", scale=0.86)
    ax.text(11.45, 3.24, "Track Isolation\n0 Paid SKUs in Free RG", ha="center", va="top", fontsize=7.8, color="#1E293B")

    draw_brand_logo(ax, 11.45, 2.40, "clipboard_log", scale=0.82)
    ax.text(11.45, 2.02, "Approval-Gated CD\nfree-track-prod Env", ha="center", va="top", fontsize=7.5, fontweight="bold", color="#1E293B")

    draw_bbg_arrow(ax, (8.88, 5.38), (9.82, 5.02))

    ax.text(
        11.45,
        0.90,
        "Free Track F1-F6 Complete!\nReady for Paid Track P1/P2",
        ha="center",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.2),
    )

    _save_all(
        fig,
        "f6_bytebytego_flow",
        bg="#FFFFFF",
        html_title="F6: az-platform-iac — ByteByteGo Illustrated Icon Flow",
        html_subtitle="Zero-secret Bicep IaC validation, OIDC what-if, Azure Policy guardrails, and Read-Only Ops auditing",
    )


# =====================================================================
#  3. STYLE 5 — SEQUENCE DIAGRAM (GitHub OIDC + what-if + Ops Audit)
# =====================================================================
def build_oidc_sequence() -> None:
    fig, ax = new_canvas(17.2, 10.6, bg="#FAFBFD")

    ax.text(
        8.60,
        10.16,
        "F6: az-platform-iac — Zero-Secret GitHub OIDC, Bicep what-if & Read-Only Ops Sequence",
        ha="center",
        va="center",
        fontsize=14.1,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.60,
        9.76,
        "Style 5: Sequence Diagram · Dual CI/CD OIDC Federation · ARM providerNoRbac what-if · Azure Policy · Approval-Gated CD",
        ha="center",
        va="center",
        fontsize=8.8,
        color="#475569",
    )

    xs = [1.55, 4.35, 7.20, 10.05, 12.90, 15.70]
    y_top, y_bot = 9.25, 0.55

    draw_lifeline(ax, xs[0], y_top, y_bot, "PR / Cron", "GitHub Actions", "slate", w=2.05)
    draw_lifeline(ax, xs[1], y_top, y_bot, "GitHub OIDC", "Token Issuer", "blue", w=2.10)
    draw_lifeline(ax, xs[2], y_top, y_bot, "Entra ID", "uami-gh-oidc-ci", "purple", w=2.15)
    draw_lifeline(ax, xs[3], y_top, y_bot, "Azure ARM", "what-if / Policy", "amber", w=2.15)
    draw_lifeline(ax, xs[4], y_top, y_bot, "rg-azsuite-free", "Live F1-F3 Stack", "teal", w=2.15)
    draw_lifeline(ax, xs[5], y_top, y_bot, "Ops Auditor", "Read-Only Guard", "green", w=2.15)

    # Activation bars
    draw_activation_bar(ax, xs[1], 8.02, 7.20, "blue")
    draw_activation_bar(ax, xs[2], 7.12, 6.20, "purple")
    draw_activation_bar(ax, xs[3], 5.85, 3.60, "amber")
    draw_activation_bar(ax, xs[4], 5.35, 2.25, "teal")
    draw_activation_bar(ax, xs[5], 3.15, 1.55, "green")

    # UML Frames
    draw_seq_frame(ax, 0.70, 5.98, 7.30, 2.22, kind="opt", condition="Passwordless OIDC Exchange (Zero Stored Azure Secrets)")
    draw_seq_frame(ax, 3.65, 3.42, 10.05, 2.38, kind="alt", condition="PR / Weekly Drift (Read-Only) vs Approved CD Apply")

    # Step 1-4: OIDC Exchange
    draw_seq_message(ax, xs[0], xs[1], 7.66, "Request OIDC JWT (id-token: write, aud=AzureADTokenExchange)", step=1, color="#1E3A8A")
    draw_seq_message(ax, xs[1], xs[0], 7.24, "Signed short-lived JWT (sub=repo:.../pull_request)", step=2, is_return=True, color="#2563EB")
    draw_seq_message(ax, xs[0], xs[2], 6.80, "azure/login@v3 (exchange JWT -> Entra Access Token)", step=3, color="#6D28D9")
    draw_seq_message(ax, xs[2], xs[0], 6.30, "Short-lived Bearer Token (Reader on rg-azsuite-free)", step=4, is_return=True, color="#6D28D9")

    # Step 5-8: Bicep what-if + Policy
    draw_seq_message(ax, xs[0], xs[3], 5.26, "bicep-deploy@v2 whatIf (free.bicepparam, providerNoRbac)", step=5, color="#B45309")
    draw_seq_message(ax, xs[3], xs[4], 4.78, "Diff live resources + evaluate Azure Policy guardrails", step=6, color="#0F766E")
    draw_seq_message(ax, xs[4], xs[3], 4.24, "Zero destructive deletes · 0 paid SKU violations", step=7, is_return=True, color="#0F766E")
    draw_seq_message(ax, xs[3], xs[0], 3.74, "what-if Succeeded (PR comment / drift log)", step=8, is_return=True, color="#B45309")

    # Step 9-12: Read-Only Ops Compliance Auditor
    draw_seq_message(ax, xs[0], xs[5], 3.04, "Run Read-Only Ops Auditor (8 Free-Track Controls)", step=9, color="#15803D")
    draw_seq_message(ax, xs[5], xs[4], 2.58, "Allowlisted GET/show queries (mutations hard-blocked)", step=10, color="#0F766E")
    draw_seq_message(ax, xs[4], xs[5], 2.10, "LAW 0.1GB · KV RBAC · SQL AutoPause · Free Search/Cosmos", step=11, is_return=True, color="#0F766E")
    draw_seq_message(ax, xs[5], xs[0], 1.56, "live_ops_audit_report.md: 8/8 PASS (0 Drift)", step=12, is_return=True, color="#15803D")

    _save_all(fig, "f6_oidc_whatif_sequence", bg="#FAFBFD")


if __name__ == "__main__":
    build_cloud_icon_clusters()
    build_bytebytego_flow()
    build_oidc_sequence()
