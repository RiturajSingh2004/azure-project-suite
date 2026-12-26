"""
Generate publication-grade architecture & ML pipeline diagrams for Project F5 (lakehouse-router-ds)
using the system-architecture-diagrams skill (diagram_kit.py).

Outputs (under lakehouse-router-ds/docs/diagrams/):
  1. f5_cloud_icon_clusters.{png,svg,html} — Style 2: Cloud Icon Clusters
  2. f5_bytebytego_flow.{png,svg,html}     — Style 3: ByteByteGo Illustrated Icon Flow
  3. f5_ml_pipeline.{png,svg}              — Style 6: ML Training, Calibration & Pareto Pipeline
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
    draw_arrow,
    draw_bbg_arrow,
    draw_bbg_cylinder,
    draw_bbg_group,
    draw_bbg_node,
    draw_bbg_step_label,
    draw_brand_logo,
    draw_cloud_cluster,
    draw_cloud_tile,
    draw_ortho_connector,
    draw_pipeline_stage,
    draw_stream_bus,
    draw_zone,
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
#  1. STYLE 2 — CLOUD ICON CLUSTERS (Databricks Free + MLflow + P2)
# =====================================================================
def build_cloud_icon_clusters() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")

    ax.text(
        8.30,
        9.00,
        "F5: lakehouse-router-ds — Databricks Free Edition & Calibrated Router Topology",
        ha="center",
        va="center",
        fontsize=14.1,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.30,
        8.62,
        "Style 2: Cloud Icon Clusters · F4 Gold Spine -> 3-Family Router + Platt/Isotonic + SHAP + MLflow -> P2 Serving",
        ha="center",
        va="center",
        fontsize=8.6,
        color="#475569",
    )

    # Left External: F4 Input & P2 Serving Consumer
    draw_cloud_cluster(ax, 0.45, 5.05, 3.25, 2.85, "F4 Gold Spine & Prompts", bg="#F8FAFC", border="#CBD5E1")
    draw_cloud_cluster(ax, 0.45, 1.25, 3.25, 3.25, "P2 Serving Target (Paid Track)", bg="#F8FAFC", border="#CBD5E1")

    # Right Outer: Databricks Free Edition & Local MLflow Workstation ($0)
    draw_cloud_cluster(
        ax,
        4.20,
        0.75,
        11.95,
        7.35,
        "Databricks Free Edition Export + Local MLflow Training Stack ($0 · D:\\ Cache)",
        bg="#F8FBFF",
        border="#60A5FA",
    )

    # Inner Clusters
    draw_cloud_cluster(ax, 4.55, 4.55, 5.45, 3.00, "Medallion Lakehouse (Databricks Free Pack)", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.45, 4.55, 5.35, 3.00, "Calibrated Router ML & MLflow Tracking", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 4.55, 1.25, 5.45, 2.75, "Explainability, Calibration & Artifacts", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.45, 1.25, 5.35, 2.75, "Verified Cost-Quality Pareto Findings", bg="#F0FDF4", border="#86EFAC")

    # Left tiles
    draw_cloud_tile(ax, 1.30, 6.45, "F4 Gold Parquet\n556 Spine Rows\nCost/Lat Priors", kind="storage", glyph="db", size=0.86)
    draw_cloud_tile(ax, 2.88, 6.45, "1,200 Prompts\n6 Task Domains\nGroup Split", kind="compute", glyph="cube", size=0.86)

    draw_cloud_tile(ax, 1.30, 2.88, "CalibratedRouter\njoblib + manifest\ntau = 0.46", kind="ai", glyph="cube", size=0.86)
    draw_cloud_tile(ax, 2.88, 2.88, "P2 vLLM/Foundry\nLive Cost Router\nShadow / A-B", kind="network", glyph="lb", size=0.86)

    # Databricks Free Pack tiles
    draw_cloud_tile(ax, 5.90, 6.02, "Lakeflow SQL\nBronze->Silver->Gold\nUnity Catalog", kind="database", glyph="db", size=0.90)
    draw_cloud_tile(ax, 8.55, 6.02, "SQL Warehouse\n2X-Small FinOps\nCache Savings", kind="network", glyph="lb", size=0.90)

    # ML & MLflow tiles
    draw_cloud_tile(ax, 11.85, 6.02, "3 Model Families\nLogReg · LightGBM\nBGE-Small MLP", kind="ai", glyph="cube", size=0.90)
    draw_cloud_tile(ax, 14.45, 6.02, "MLflow 3.19\nRun & Metric Log\nD:\\mlruns", kind="storage", glyph="cache", size=0.90)

    # Calibration & SHAP tiles
    draw_cloud_tile(ax, 5.90, 2.60, "Platt vs Isotonic\nHeld-Out Calib\nECE: 0.0388", kind="compute", glyph="cube", size=0.88)
    draw_cloud_tile(ax, 8.55, 2.60, "SHAP Explainer\nTop: constraints\nchars · code", kind="network", glyph="dns", size=0.88)

    # Pareto Findings Pills (zero double-$ mathtext issues!)
    for y_p, txt, sub in [
        (2.96, "LightGBM (Platt): 95.1% Quality at -44.4% Cost", "USD 1.06/1k vs USD 1.91/1k Always-Strong (tau=0.46, ECE=0.039)"),
        (2.18, "Embedding MLP (BGE-Small): Lowest Brier 0.1555", "95.1% Quality Retention, -44.6% Cost Savings (AUC=0.8357)"),
        (1.40, "Platt Beats Isotonic on 240-Row Calibration Fold", "Cuts LightGBM ECE 48% (0.074->0.039) with zero rank loss"),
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
    ax.text(3.90, 6.60, "Parquet", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color="#1D4ED8")

    draw_ortho_connector(ax, [(6.38, 6.02), (8.07, 6.02)], color="#2563EB")
    draw_ortho_connector(ax, [(9.03, 6.02), (11.37, 6.02)], color="#7C3AED")
    ax.text(10.22, 6.18, "Features", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color="#6D28D9")
    draw_ortho_connector(ax, [(12.33, 6.02), (13.97, 6.02)], color="#7C3AED")

    # ML -> Calibration / SHAP & Pareto
    draw_ortho_connector(ax, [(8.55, 4.55), (8.55, 4.00)], color="#EA580C", dashed=True)
    ax.text(8.55, 4.28, "Calib + SHAP", ha="center", va="center", fontsize=6.4, fontweight="bold", color="#C2410C",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#FED7AA", linewidth=0.8), zorder=6)

    draw_ortho_connector(ax, [(14.45, 4.55), (14.45, 4.00)], color="#16A34A", dashed=True)
    ax.text(14.45, 4.28, "Pareto Sweep", ha="center", va="center", fontsize=6.4, fontweight="bold", color="#15803D",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#BBF7D0", linewidth=0.8), zorder=6)

    # Artifact export -> P2
    draw_ortho_connector(ax, [(4.20, 2.88), (3.70, 2.88)], color="#0D9488", dashed=True)
    draw_ortho_connector(ax, [(2.42, 2.88), (1.76, 2.88)], color="#0D9488")

    ax.text(
        8.30,
        0.34,
        "F5 Verified: 1,200 prompts (0 hash leakage) · MLflow 3.19 logged · 3 DS figures rendered · Databricks Free notebooks exported · 2/2 pytest",
        ha="center",
        va="center",
        fontsize=8.0,
        color="#475569",
    )

    nodes_meta = [
        {"id": "dataset", "title": "Leakage-Free Routing Dataset", "source_file": "lakehouse-router-ds/app/dataset.py", "explanation": "1,200 multi-domain prompts anchored to F4 Gold Parquet priors, group-split 60/20/20 by prompt_sha256."},
        {"id": "train", "title": "3-Family Trainer + Calibration + SHAP", "source_file": "lakehouse-router-ds/app/train_and_eval.py", "explanation": "Compares LogReg, LightGBM, and 384-dim BGE-small MLP with Platt/Isotonic calibration, SHAP, and MLflow logging."},
        {"id": "pareto", "title": "Cost-Quality Pareto Optimizer", "source_file": "lakehouse-router-ds/app/calibration_metrics.py", "explanation": "Sweeps routing thresholds to retain >=95% quality while cutting inference spend by 44.4%."},
        {"id": "databricks", "title": "Databricks Free Export Pack", "source_file": "lakehouse-router-ds/databricks/f5_router_lakehouse_notebook.py", "explanation": "Serverless PySpark notebook, Lakeflow Declarative SQL, and 2X-Small SQL Warehouse queries."},
    ]
    _save_all(
        fig,
        "f5_cloud_icon_clusters",
        bg="#FFFFFF",
        html_title="F5: lakehouse-router-ds — Cloud Icon Clusters (Databricks Free + MLflow)",
        html_subtitle="Calibrated cost-sensitive LLM routing DS platform feeding P2 serving",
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
        "How F5 (lakehouse-router-ds) Trains, Calibrates & Serves a Cost-Sensitive Router",
        ha="center",
        va="center",
        fontsize=13.4,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        6.80,
        10.66,
        "Style 3: ByteByteGo Illustrated Icon Flow · Group Split -> 3 Models -> Held-Out Platt/Isotonic -> SHAP -> Pareto -> P2 Artifact",
        ha="center",
        va="center",
        fontsize=8.3,
        color="#475569",
    )

    # Top Inputs
    draw_bbg_node(ax, 2.35, 9.55, 0.88, 0.60, fill="#FEF08A", icon="browser", label_below="F4 Gold (556)")
    draw_bbg_node(ax, 4.75, 9.55, 0.88, 0.60, fill="#FDE047", icon="browser", label_below="1,200 Prompts")
    draw_bbg_node(ax, 7.15, 9.51, 0.64, 0.68, fill="#FDE047", icon="mobile", label_below="BGE-Small ONNX")

    # ① Feature Extraction & Zero-Leakage Group Split
    draw_bbg_node(ax, 4.05, 7.30, 2.30, 1.28, fill="#F3E8FF", icon="code")
    draw_bbg_step_label(ax, 6.62, 8.34, 1, "Zero-Leakage Split", badge_fill="#EDE9FE")
    ax.text(6.62, 7.86, "60% Train / 20% Calib\n20% Test (by sha256)", ha="left", va="center", fontsize=8.0, color="#334155")

    draw_bbg_arrow(ax, (3.15, 9.18), (4.55, 8.62), rad=-0.16)
    draw_bbg_arrow(ax, (5.19, 9.12), (5.19, 8.62))
    draw_bbg_arrow(ax, (7.15, 9.18), (5.85, 8.62), rad=0.16)

    # ② Complexity Feature Extractor (Left)
    draw_brand_logo(ax, 1.75, 7.96, "iso_cubes", scale=1.05)
    draw_bbg_step_label(ax, 0.48, 7.22, 2, "10 Complexity Feats", badge_fill="#ECFCCB")
    ax.text(1.75, 6.88, "constraints · chars\ncode · stacktrace", ha="center", va="top", fontsize=7.8, color="#334155")
    draw_bbg_arrow(ax, (4.00, 7.96), (2.32, 7.96))

    # ⑤ MLflow Experiment Registry (Top Right)
    draw_brand_logo(ax, 11.45, 9.42, "user_avatar", scale=1.02)
    ax.text(11.45, 8.82, "MLflow 3.19\nRun & Metric Store", ha="center", va="top", fontsize=8.1, color="#1E293B")

    draw_bbg_node(ax, 9.85, 6.72, 3.20, 1.28, fill="#FFEDD5")
    ax.text(11.62, 7.50, "Databricks Free Pack\nServerless + Lakeflow", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1E293B")
    ax.text(11.12, 6.96, "Notebook + SQL Warehouse queries", ha="center", va="center", fontsize=7.1, color="#475569")
    draw_bbg_step_label(ax, 10.18, 7.66, 5, "", badge_fill="#FED7AA")
    draw_brand_logo(ax, 12.64, 7.00, "auth_badge", scale=0.84)
    draw_bbg_arrow(ax, (11.45, 8.34), (11.45, 8.04))

    # ③④⑥ 3-Family Training & Held-Out Calibration (Middle Dotted Group)
    draw_bbg_group(ax, 1.05, 4.45, 8.05, 2.02, fill="#FFFFFF", dotted=True)
    ax.text(
        5.08,
        6.20,
        "3-Family Training & Held-Out Calibration Pipeline (240-Row Calib Fold)",
        ha="center",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color="#334155",
        zorder=5,
    )

    draw_bbg_node(ax, 1.26, 4.94, 2.18, 0.88, title="LogReg &\nLightGBM", fill="#DBEAFE", icon="chip")
    draw_bbg_step_label(ax, 1.48, 4.68, 3, "AUC: 0.836", badge_fill="#DBEAFE")

    draw_bbg_node(ax, 3.96, 4.94, 2.18, 0.88, title="BGE-Small\nNeural MLP", fill="#EDE9FE", icon="chip")
    draw_bbg_step_label(ax, 4.18, 4.68, 4, "Brier: 0.155", badge_fill="#EDE9FE")

    draw_bbg_node(ax, 6.66, 4.94, 2.18, 0.88, title="Platt vs\nIsotonic", fill="#DCFCE7", icon="chip")
    draw_bbg_step_label(ax, 6.90, 4.68, 6, "ECE: 0.039", badge_fill="#DCFCE7")

    draw_bbg_arrow(ax, (5.15, 7.26), (5.15, 6.50))
    draw_bbg_arrow(ax, (3.46, 5.38), (3.94, 5.38))
    draw_bbg_arrow(ax, (6.16, 5.38), (6.64, 5.38))
    draw_bbg_arrow(ax, (9.80, 7.15), (9.14, 5.88), rad=0.14)

    # ⑨ SHAP Explainability (Bottom Left)
    draw_bbg_group(ax, 0.85, 2.38, 3.60, 1.32, fill="#F7FEE7", dotted=True)
    ax.text(2.14, 3.04, "SHAP TreeExplainer\n#1 constraint_count\n#2 prompt_chars", ha="center", va="center", fontsize=8.1, color="#1E293B")
    draw_brand_logo(ax, 3.84, 3.04, "branch_tree", scale=1.0)
    draw_bbg_step_label(ax, 1.05, 3.88, 9, "SHAP Audit", badge_fill="#ECFCCB")

    draw_bbg_arrow(ax, (2.65, 4.42), (2.78, 3.74), dashed=True, highlight=False, envelope=True)

    draw_brand_logo(ax, 2.65, 1.44, "queue_plus", scale=1.15)
    ax.text(2.65, 0.94, "300-DPI DS Figures\nReliability · SHAP · Pareto", ha="center", va="top", fontsize=7.8, color="#1E293B")
    draw_bbg_arrow(ax, (2.65, 2.34), (2.65, 1.82))

    # ⑦ Exported Serving Artifact (Bottom Center)
    draw_bbg_group(ax, 5.05, 0.85, 4.15, 2.85, fill="#FFFBEB", dotted=True)
    draw_bbg_step_label(ax, 5.36, 3.42, 7, "", badge_fill="#FEF3C7")
    ax.text(5.68, 3.42, "Calibrated Router Artifact", ha="left", va="center", fontsize=8.6, fontweight="bold", color="#1E293B")
    ax.text(7.12, 3.08, "models/calibrated_router.joblib + router_manifest.json", ha="center", va="center", fontsize=7.0, color="#475569")

    draw_bbg_cylinder(ax, 6.00, 2.15, fill="#93C5FD")
    ax.text(6.00, 1.62, "LightGBM + Platt\ntau* = 0.46\n<1 ms CPU infer", ha="center", va="top", fontsize=7.4, color="#1E293B")

    draw_bbg_cylinder(ax, 8.25, 2.15, fill="#FDE047")
    ax.text(8.25, 1.62, "P2 Live Router\nFoundry vs vLLM\nShadow / A-B", ha="center", va="top", fontsize=7.4, color="#1E293B")

    draw_bbg_arrow(ax, (5.65, 4.42), (6.00, 3.72), rad=0.08)
    draw_bbg_arrow(ax, (7.75, 4.42), (8.20, 3.72), rad=-0.08)

    # ⑧ Cost-Quality Pareto Frontier (Bottom Right)
    draw_bbg_group(ax, 9.85, 1.44, 3.20, 4.46, fill="#FAF5FF", dotted=True)
    draw_bbg_step_label(ax, 10.18, 5.60, 8, "Pareto Frontier", badge_fill="#EDE9FE")

    draw_brand_logo(ax, 11.45, 4.92, "pie_chart", scale=0.88)
    ax.text(11.45, 4.52, "Quality Retained\n88.3% (95.1% of Strong)", ha="center", va="top", fontsize=7.7, color="#1E293B")

    draw_brand_logo(ax, 11.45, 3.62, "prometheus", scale=0.86)
    ax.text(11.45, 3.24, "Cost Savings vs Strong\n-44.4% (USD 1.06/1k)", ha="center", va="top", fontsize=7.7, color="#1E293B")

    draw_brand_logo(ax, 11.45, 2.40, "clipboard_log", scale=0.82)
    ax.text(11.45, 2.02, "10k Paired Brier Tests\nAll 3 Models Calibrated", ha="center", va="top", fontsize=7.5, fontweight="bold", color="#1E293B")

    draw_bbg_arrow(ax, (8.88, 5.38), (9.82, 5.02))

    ax.text(
        11.45,
        0.90,
        "Ready for P2 (AKS vLLM)\n& Databricks Free Edition",
        ha="center",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.2),
    )

    _save_all(
        fig,
        "f5_bytebytego_flow",
        bg="#FFFFFF",
        html_title="F5: lakehouse-router-ds — ByteByteGo Illustrated Icon Flow",
        html_subtitle="End-to-end training, held-out calibration, SHAP explainability, Pareto frontier, and P2 artifact export",
    )


# =====================================================================
#  3. STYLE 6 — ML TRAINING, CALIBRATION & PARETO PIPELINE
# =====================================================================
def build_ml_pipeline() -> None:
    fig, ax = new_canvas(17.6, 9.6, bg="#FAFBFD")

    ax.text(
        8.8,
        9.18,
        "F5: lakehouse-router-ds — Calibrated Cost-Sensitive LLM Routing ML Pipeline",
        ha="center",
        va="center",
        fontsize=14.6,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.8,
        8.78,
        "Style 6: ML Pipeline · Leakage-Free Group Split · LogReg / LightGBM / BGE-MLP · Platt Calibration · SHAP · Cost-Quality Pareto",
        ha="center",
        va="center",
        fontsize=9.0,
        color="#475569",
    )

    # Zones
    draw_zone(ax, 0.45, 5.15, 3.30, 3.10, "1. DATA & FEATURES", "slate")
    draw_zone(ax, 4.35, 5.15, 8.80, 3.10, "2. 3-FAMILY MODEL TRAINING & CALIBRATION", "teal")
    draw_zone(ax, 13.75, 5.15, 3.40, 3.10, "3. ARTIFACT & SERVING", "blue")
    draw_zone(ax, 0.45, 0.55, 16.70, 3.10, "4. EXPLAINABILITY, PARETO OPTIMIZATION & DATABRICKS FREE EXPORT", "purple", pill_x_offset=4.2)

    # Sources
    draw_pipeline_stage(ax, 0.75, 6.75, 2.70, 1.05, "F4 Gold Spine", "router_training_features", "556 priors", "slate", step=1)
    draw_pipeline_stage(ax, 0.75, 5.40, 2.70, 1.05, "1,200 Prompt Bank", "Group Split by sha256", "60/20/20", "slate", step=2)

    # Training & Calibration
    draw_pipeline_stage(ax, 4.70, 6.10, 2.45, 1.35, "LogReg & LightGBM", "10 Complexity Feats\n+ Dataset OHE", "0.836 AUC", "teal", step=3)
    draw_pipeline_stage(ax, 7.60, 6.10, 2.45, 1.35, "Embedding MLP", "384-dim BGE-Small\n+ Tabular Fusion", "0.155 Brier", "teal", step=4)
    draw_pipeline_stage(ax, 10.45, 6.10, 2.40, 1.35, "Platt vs Isotonic", "Held-Out 240-Row\nCalibration Fold", "0.039 ECE", "amber", step=5)

    # Artifact & Serving
    draw_pipeline_stage(ax, 14.05, 6.75, 2.80, 1.05, "Router Artifact", "calibrated_router.joblib", "tau = 0.46", "blue", step=6)
    draw_pipeline_stage(ax, 14.05, 5.40, 2.80, 1.05, "P2 Live Gateway", "Fast vs Strong Route", "<1 ms CPU", "green", step=7)

    # Central MLflow & Feature Bus
    draw_stream_bus(
        ax,
        0.85,
        16.75,
        4.40,
        "MLflow 3.19 Experiment Bus (D:\\mlruns)  |  params · raw/cal Brier & ECE · Pareto sweet spots · router_manifest.json",
        color="#6366F1",
    )

    # Bottom Explainability / Pareto / Databricks Free
    draw_pipeline_stage(ax, 0.85, 1.25, 3.40, 1.50, "SHAP TreeExplainer", "#1 constraint_count\n#2 prompt_chars · code", "1.273 |SHAP|", "purple", step=8)
    draw_pipeline_stage(ax, 5.10, 1.25, 3.40, 1.50, "Reliability Audit", "Raw vs Platt vs Iso\n10-Bin ECE Curves", "-48% ECE", "purple", step=9)
    draw_pipeline_stage(ax, 9.35, 1.25, 3.40, 1.50, "Pareto Frontier", "95.1% Qual Retention\nUSD 1.06 vs 1.91/1k", "-44.4% cost", "amber", step=10)
    draw_pipeline_stage(ax, 13.60, 1.25, 3.20, 1.50, "Databricks Free", "Lakeflow SQL + PySpark\n2X-Small Warehouse", "$0 export", "green", step=11)

    # Top arrows
    draw_arrow(ax, (3.45, 7.25), (4.70, 6.95), color="#475569")
    draw_arrow(ax, (3.45, 5.90), (4.70, 6.55), color="#475569")
    draw_arrow(ax, (7.15, 6.78), (7.60, 6.78), color="#0D9488")
    draw_arrow(ax, (10.05, 6.78), (10.45, 6.78), color="#0D9488")
    draw_arrow(ax, (12.85, 7.05), (14.05, 7.25), color="#2563EB")
    draw_arrow(ax, (15.45, 6.60), (15.45, 6.45), color="#16A34A")

    # Bus connections
    draw_arrow(ax, (11.65, 5.95), (11.65, 4.62), color="#6366F1")
    draw_arrow(ax, (2.55, 4.20), (2.55, 2.75), color="#6366F1")
    draw_arrow(ax, (15.45, 5.20), (15.45, 4.62), color="#16A34A", dashed=True)
    draw_arrow(ax, (15.20, 4.20), (15.20, 2.75), color="#16A34A", dashed=True)

    # Bottom flow
    draw_arrow(ax, (4.25, 2.00), (5.10, 2.00), color="#7C3AED")
    draw_arrow(ax, (8.50, 2.00), (9.35, 2.00), color="#7C3AED")
    draw_arrow(ax, (12.75, 2.00), (13.60, 2.00), color="#D97706")

    _save_all(fig, "f5_ml_pipeline", bg="#FAFBFD")


if __name__ == "__main__":
    build_cloud_icon_clusters()
    build_bytebytego_flow()
    build_ml_pipeline()
