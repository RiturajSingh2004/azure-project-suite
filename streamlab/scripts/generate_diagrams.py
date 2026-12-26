"""
Generate publication-grade architecture & data-flow diagrams for Project F4 (streamlab)
using the system-architecture-diagrams skill (diagram_kit.py).

Outputs (under streamlab/docs/diagrams/):
  1. f4_cloud_icon_clusters.{png,svg,html} — Style 2: Cloud Icon Clusters
  2. f4_bytebytego_flow.{png,svg,html}     — Style 3: ByteByteGo Illustrated Icon Flow
  3. f4_streaming_pipeline.{png,svg}       — Style 6: Data-Flow / Streaming Pipeline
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
#  1. STYLE 2 — CLOUD ICON CLUSTERS (Local Split-Profile Topology on D:\)
# =====================================================================
def build_cloud_icon_clusters() -> None:
    fig, ax = new_canvas(16.6, 9.4, bg="#FFFFFF")

    ax.text(
        8.30,
        9.00,
        "F4: streamlab — Local Streaming & Delta Lakehouse Topology (D:\\ · $0)",
        ha="center",
        va="center",
        fontsize=14.2,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.30,
        8.62,
        "Style 2: Cloud Icon Clusters · Redpanda Kafka API · Per-Partition 30s Watermarks · Delta ACID Lakehouse · Split 16 GB RAM Profiles",
        ha="center",
        va="center",
        fontsize=8.6,
        color="#475569",
    )

    # Left External: F1 Spine Source & Downstream F5/P1 Targets
    draw_cloud_cluster(ax, 0.45, 5.05, 3.25, 2.85, "F1 Spine & Replay Producer", bg="#F8FAFC", border="#CBD5E1")
    draw_cloud_cluster(ax, 0.45, 1.25, 3.25, 3.25, "Downstream Consumers (F5 / P1)", bg="#F8FAFC", border="#CBD5E1")

    # Right Outer: Local Host Workstation (D:\ storage, 16 GB RAM split profiles)
    draw_cloud_cluster(
        ax,
        4.20,
        0.75,
        11.95,
        7.35,
        "Local Workstation: D:\\azure-project-suite\\streamlab\\data\\ (Split Profiles · Zero C:\\ Bloat)",
        bg="#F8FBFF",
        border="#60A5FA",
    )

    # Inner Clusters
    draw_cloud_cluster(ax, 4.55, 4.55, 5.45, 3.00, "Profile 'broker' / 'stream': Redpanda + Event-Time Engine", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.45, 4.55, 5.35, 3.00, "Profile 'batch': Bronze -> Silver -> Gold Delta Lake", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 4.55, 1.25, 5.45, 2.75, "Checkpoints, Late DLQ & Flink SQL DDL", bg="#EBF5FF", border="#93C5FD")
    draw_cloud_cluster(ax, 10.45, 1.25, 5.35, 2.75, "Verified Stream-vs-Batch Proof", bg="#F0FDF4", border="#86EFAC")

    # Left tiles
    draw_cloud_tile(ax, 1.30, 6.45, "F1 Live JSONL\n40 Azure Events\nGatewayEvent v1", kind="storage", glyph="db", size=0.86)
    draw_cloud_tile(ax, 2.88, 6.45, "Replay Producer\n576 Raw Events\n16 Late · 20 Dup", kind="compute", glyph="cube", size=0.86)

    draw_cloud_tile(ax, 1.30, 2.88, "F5 Router DS\n556 Gold Rows\nParquet Spine", kind="ai", glyph="cube", size=0.86)
    draw_cloud_tile(ax, 2.88, 2.88, "P1 Cloud Parity\nEvent Hubs Kafka\n+ Flink SQL", kind="network", glyph="lb", size=0.86)

    # Stream cluster tiles
    draw_cloud_tile(ax, 5.90, 6.02, "Redpanda Broker\nlocalhost:19092\n3 Partitions", kind="network", glyph="lb", size=0.90)
    draw_cloud_tile(ax, 8.55, 6.02, "Event-Time Proc\nPer-Route 30s WM\n1m / 5m Windows", kind="compute", glyph="cube", size=0.90)

    # Batch Delta cluster tiles
    draw_cloud_tile(ax, 11.85, 6.02, "Bronze & Silver\nDelta ACID v0->v3\n576 -> 556 Dedup", kind="database", glyph="db", size=0.90)
    draw_cloud_tile(ax, 14.45, 6.02, "Gold KPIs & F5\n26 Windows\n13 Datasets", kind="storage", glyph="db", size=0.90)

    # Checkpoints & Flink SQL tiles
    draw_cloud_tile(ax, 5.90, 2.60, "Atomic Checkpoints\nstream_state.json\nCrash Recovery", kind="storage", glyph="cache", size=0.88)
    draw_cloud_tile(ax, 8.55, 2.60, "Late Side Output\ngateway.events.late\n+ Flink SQL DDL", kind="network", glyph="dns", size=0.88)

    # Verified Proof Pills
    for y_p, txt, sub in [
        (2.96, "Stream-vs-Batch Event Reconciliation: 0 Drift", "540 stream on-time == 540 Gold on-time (+16 late = 556 unique)"),
        (2.18, "Stream-vs-Batch Cost Reconciliation: USD 0.000000 Drift", "USD 0.511522 stream == USD 0.511522 Gold on-time (exact match)"),
        (1.40, "Crash Recovery & Exactly-Once Dedup: 30/30 Caught", "20 injected dupes + 10 crash-replay overlaps; 0 double-counted"),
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
    ax.text(3.92, 6.60, "Kafka", ha="center", va="bottom", fontsize=6.8, fontweight="bold", color="#1D4ED8")

    draw_ortho_connector(ax, [(6.38, 6.02), (8.07, 6.02)], color="#2563EB")
    draw_ortho_connector(ax, [(9.03, 6.02), (11.37, 6.02)], color="#7C3AED")
    ax.text(10.22, 6.18, "Bronze + Late IDs", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color="#6D28D9")
    draw_ortho_connector(ax, [(12.33, 6.02), (13.97, 6.02)], color="#7C3AED")

    # Stream -> Checkpoints/Late DLQ (between top & bottom inner clusters)
    draw_ortho_connector(ax, [(8.55, 4.55), (8.55, 4.00)], color="#EA580C", dashed=True)
    ax.text(8.55, 4.28, "Ckpt & Late", ha="center", va="center", fontsize=6.5, fontweight="bold", color="#C2410C",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#FED7AA", linewidth=0.8), zorder=6)

    # Gold -> Reconciliation & F5 Consumer
    draw_ortho_connector(ax, [(14.45, 4.55), (14.45, 4.00)], color="#16A34A", dashed=True)
    ax.text(14.45, 4.28, "Reconcile", ha="center", va="center", fontsize=6.5, fontweight="bold", color="#15803D",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="#BBF7D0", linewidth=0.8), zorder=6)

    draw_ortho_connector(ax, [(4.20, 2.88), (3.70, 2.88)], color="#0D9488", dashed=True)
    draw_ortho_connector(ax, [(2.42, 2.88), (1.76, 2.88)], color="#0D9488")

    ax.text(
        8.30,
        0.34,
        "F4 Live Verified: Redpanda 576/576 · 26 Tumbling Windows · 6 Sliding SLO Alerts · Delta ACID v0->v3 · 3/3 pytest (0 warnings)",
        ha="center",
        va="center",
        fontsize=8.0,
        color="#475569",
    )

    nodes_meta = [
        {"id": "redpanda", "title": "Redpanda Kafka Broker", "source_file": "streamlab/docker-compose.yml", "explanation": "Single-node Kafka-compatible broker on localhost:19092 (512M RAM, WAL bind-mounted on D:\\)."},
        {"id": "stream", "title": "Stateful Event-Time Processor", "source_file": "streamlab/app/stream_processor.py", "explanation": "Per-partition 30s watermarks, 1m tumbling windows, 5m sliding SLO alerts, late side output, and atomic checkpoints."},
        {"id": "delta", "title": "Bronze/Silver/Gold Delta Lake", "source_file": "streamlab/app/lakehouse_batch.py", "explanation": "Partitioned Bronze, deduplicated Silver with ACID time-travel, Gold KPIs & F5 router_training_features.parquet."},
        {"id": "recon", "title": "Stream-vs-Batch Reconciler", "source_file": "streamlab/app/reconcile.py", "explanation": "Proves 0 event drift and $0.000000 cost drift between live 1m stream windows and Gold Delta batch."},
    ]
    _save_all(
        fig,
        "f4_cloud_icon_clusters",
        bg="#FFFFFF",
        html_title="F4: streamlab — Cloud Icon Clusters (Redpanda + Delta Lake on D:\\)",
        html_subtitle="Split-profile local streaming & lakehouse topology with exact stream-vs-batch reconciliation",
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
        "How F4 (streamlab) Processes Out-of-Order Events & Reconciles Delta Gold",
        ha="center",
        va="center",
        fontsize=13.6,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        6.80,
        10.66,
        "Style 3: ByteByteGo Illustrated Icon Flow · Redpanda -> Per-Partition Watermark -> Crash Recovery -> Delta ACID -> 0-Drift Reconciliation",
        ha="center",
        va="center",
        fontsize=8.3,
        color="#475569",
    )

    # Top Event Sources
    draw_bbg_node(ax, 2.35, 9.55, 0.88, 0.60, fill="#FEF08A", icon="browser", label_below="40 Live F1 Events")
    draw_bbg_node(ax, 4.75, 9.55, 0.88, 0.60, fill="#FDE047", icon="browser", label_below="500 Burst/OOO")
    draw_bbg_node(ax, 7.15, 9.51, 0.64, 0.68, fill="#FDE047", icon="mobile", label_below="16 Late + 20 Dup")

    # ① Redpanda Broker (gateway.events.v1)
    draw_bbg_node(ax, 4.05, 7.30, 2.30, 1.28, fill="#F3E8FF", icon="code")
    draw_bbg_step_label(ax, 6.62, 8.34, 1, "Redpanda Broker", badge_fill="#EDE9FE")
    ax.text(6.62, 7.86, "gateway.events.v1\n3 partitions (key=route)", ha="left", va="center", fontsize=8.0, color="#334155")

    draw_bbg_arrow(ax, (3.15, 9.18), (4.55, 8.62), rad=-0.16)
    draw_bbg_arrow(ax, (5.19, 9.12), (5.19, 8.62))
    draw_bbg_arrow(ax, (7.15, 9.18), (5.85, 8.62), rad=0.16)

    # ② Schema Validator (Left)
    draw_brand_logo(ax, 1.75, 7.96, "iso_cubes", scale=1.05)
    draw_bbg_step_label(ax, 0.50, 7.22, 2, "GatewayEvent v1", badge_fill="#ECFCCB")
    ax.text(1.75, 6.88, "Pydantic Strict\nContract Check", ha="center", va="top", fontsize=7.8, color="#334155")
    draw_bbg_arrow(ax, (4.00, 7.96), (2.32, 7.96))

    # ⑤ Atomic State Checkpoints (Top Right)
    draw_brand_logo(ax, 11.45, 9.42, "user_avatar", scale=1.02)
    ax.text(11.45, 8.82, "Simulated Crash\n+ 10-Event Replay", ha="center", va="top", fontsize=8.1, color="#1E293B")

    draw_bbg_node(ax, 9.85, 6.72, 3.20, 1.28, fill="#FFEDD5")
    ax.text(11.62, 7.50, "Atomic Checkpoints\nstream_state.json", ha="center", va="center", fontsize=8.6, fontweight="bold", color="#1E293B")
    ax.text(11.12, 6.96, "30/30 dupes caught (0 double-count)", ha="center", va="center", fontsize=7.1, color="#475569")
    draw_bbg_step_label(ax, 10.18, 7.66, 5, "", badge_fill="#FED7AA")
    draw_brand_logo(ax, 12.64, 7.00, "auth_badge", scale=0.84)
    draw_bbg_arrow(ax, (11.45, 8.34), (11.45, 8.04))

    # ③④⑥ Stateful Event-Time Pipeline (Middle Dotted Group)
    draw_bbg_group(ax, 1.05, 4.45, 8.05, 2.02, fill="#FFFFFF", dotted=True)
    ax.text(
        5.08,
        6.20,
        "Flink-Semantics Event-Time Engine (Per-Partition 30s Watermark)",
        ha="center",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color="#334155",
        zorder=5,
    )

    draw_bbg_node(ax, 1.26, 4.94, 2.18, 0.88, title="Dedup +\n30s WM", fill="#DBEAFE", icon="chip")
    draw_bbg_step_label(ax, 1.48, 4.68, 3, "Per-Partition", badge_fill="#DBEAFE")

    draw_bbg_node(ax, 3.96, 4.94, 2.18, 0.88, title="1m Tumbling\nKPI Windows", fill="#EDE9FE", icon="chip")
    draw_bbg_step_label(ax, 4.18, 4.68, 4, "26 Windows", badge_fill="#EDE9FE")

    draw_bbg_node(ax, 6.66, 4.94, 2.18, 0.88, title="5m Sliding\nSLO Alerts", fill="#DCFCE7", icon="chip")
    draw_bbg_step_label(ax, 6.90, 4.68, 6, "6 Breaches", badge_fill="#DCFCE7")

    draw_bbg_arrow(ax, (5.15, 7.26), (5.15, 6.50))
    draw_bbg_arrow(ax, (3.46, 5.38), (3.94, 5.38))
    draw_bbg_arrow(ax, (6.16, 5.38), (6.64, 5.38))
    draw_bbg_arrow(ax, (9.80, 7.15), (9.14, 5.88), rad=0.14)

    # ⑨ Late-Data Side Output (Bottom Left)
    draw_bbg_group(ax, 0.85, 2.38, 3.60, 1.32, fill="#F7FEE7", dotted=True)
    ax.text(2.14, 3.04, "Late Side Output\ngateway.events.late\n(16 Late Captured)", ha="center", va="center", fontsize=8.2, color="#1E293B")
    draw_brand_logo(ax, 3.84, 3.04, "branch_tree", scale=1.0)
    draw_bbg_step_label(ax, 1.05, 3.88, 9, "Late DLQ", badge_fill="#ECFCCB")

    draw_bbg_arrow(ax, (2.65, 4.42), (2.78, 3.74), dashed=True, highlight=False, envelope=True)

    draw_brand_logo(ax, 2.65, 1.44, "queue_plus", scale=1.15)
    ax.text(2.65, 0.94, "Flink SQL DDL Ready\nflink/gateway_windows.sql", ha="center", va="top", fontsize=7.8, color="#1E293B")
    draw_bbg_arrow(ax, (2.65, 2.34), (2.65, 1.82))

    # ⑦ Bronze / Silver / Gold Delta Lake (Bottom Center)
    draw_bbg_group(ax, 5.05, 0.85, 4.15, 2.85, fill="#FFFBEB", dotted=True)
    draw_bbg_step_label(ax, 5.36, 3.42, 7, "", badge_fill="#FEF3C7")
    ax.text(5.68, 3.42, "Medallion Delta Lake on D:\\", ha="left", va="center", fontsize=8.6, fontweight="bold", color="#1E293B")
    ax.text(7.12, 3.08, "ACID Time-Travel v0 (444) -> v3 (556) · 256 ms", ha="center", va="center", fontsize=7.1, color="#475569")

    draw_bbg_cylinder(ax, 6.00, 2.15, fill="#93C5FD")
    ax.text(6.00, 1.62, "Bronze + Silver\n576 -> 556 Dedup\nPartitioned Delta", ha="center", va="top", fontsize=7.4, color="#1E293B")

    draw_bbg_cylinder(ax, 8.25, 2.15, fill="#FDE047")
    ax.text(8.25, 1.62, "Gold KPIs & F5\n26 Windows\n556 ML Features", ha="center", va="top", fontsize=7.4, color="#1E293B")

    draw_bbg_arrow(ax, (5.65, 4.42), (6.00, 3.72), rad=0.08)
    draw_bbg_arrow(ax, (7.75, 4.42), (8.20, 3.72), rad=-0.08)

    # ⑧ Stream-vs-Batch Reconciliation Proof (Bottom Right)
    draw_bbg_group(ax, 9.85, 1.44, 3.20, 4.46, fill="#FAF5FF", dotted=True)
    draw_bbg_step_label(ax, 10.18, 5.60, 8, "Reconcile Proof", badge_fill="#EDE9FE")

    draw_brand_logo(ax, 11.45, 4.92, "pie_chart", scale=0.88)
    ax.text(11.45, 4.52, "Event Count Drift\n540 vs 540 (0 diff)", ha="center", va="top", fontsize=7.8, color="#1E293B")

    draw_brand_logo(ax, 11.45, 3.62, "prometheus", scale=0.86)
    ax.text(11.45, 3.24, "Cost Drift (USD)\n0.511522 exact (0 drift)", ha="center", va="top", fontsize=7.8, color="#1E293B")

    draw_brand_logo(ax, 11.45, 2.40, "clipboard_log", scale=0.82)
    ax.text(11.45, 2.02, "Gold F5 Parquet Ready\n556 Router Rows", ha="center", va="top", fontsize=7.6, fontweight="bold", color="#1E293B")

    draw_bbg_arrow(ax, (8.88, 5.38), (9.82, 5.02))

    ax.text(
        11.45,
        0.90,
        "Feeds F5 (Databricks Router)\n& P1 (Event Hubs Cloud)",
        ha="center",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.2),
    )

    _save_all(
        fig,
        "f4_bytebytego_flow",
        bg="#FFFFFF",
        html_title="F4: streamlab — ByteByteGo Illustrated Icon Flow",
        html_subtitle="End-to-end Redpanda streaming, per-partition watermarks, crash recovery, Delta Lake, and 0-drift reconciliation",
    )


# =====================================================================
#  3. STYLE 6 — DATA-FLOW / STREAMING PIPELINE (With Inline Telemetry)
# =====================================================================
def build_streaming_pipeline() -> None:
    fig, ax = new_canvas(17.6, 9.6, bg="#FAFBFD")

    ax.text(
        8.8,
        9.18,
        "F4: streamlab — Event-Time Streaming & Delta Lakehouse Data-Flow Pipeline",
        ha="center",
        va="center",
        fontsize=14.6,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.8,
        8.78,
        "Style 6: Data-Flow Pipeline · Live Redpanda Telemetry · Per-Partition 30s Watermarks · ACID Time-Travel · 0-Drift Reconciliation",
        ha="center",
        va="center",
        fontsize=9.0,
        color="#475569",
    )

    # Zones
    draw_zone(ax, 0.45, 5.15, 3.30, 3.10, "1. F1 SPINE & REPLAY", "slate")
    draw_zone(ax, 4.35, 5.15, 8.80, 3.10, "2. STATEFUL EVENT-TIME STREAMING", "teal")
    draw_zone(ax, 13.75, 5.15, 3.40, 3.10, "3. REAL-TIME SINKS", "blue")
    draw_zone(ax, 0.45, 0.55, 16.70, 3.10, "4. MEDALLION DELTA LAKEHOUSE ON D:\\ & RECONCILIATION", "purple", pill_x_offset=4.9)

    # Sources
    draw_pipeline_stage(ax, 0.75, 6.75, 2.70, 1.05, "F1 Live Azure Spine", "f1_azure_events_live.jsonl", "40 live evt", "slate", step=1)
    draw_pipeline_stage(ax, 0.75, 5.40, 2.70, 1.05, "Burst + Anomaly Gen", "23 OOO · 16 Late · 20 Dup", "576 total", "slate", step=2)

    # Stream processing stages
    draw_pipeline_stage(ax, 4.70, 6.10, 2.45, 1.35, "Contract & Dedup", "GatewayEvent v1\nExactly-Once State", "30 deduped", "teal", step=3)
    draw_pipeline_stage(ax, 7.60, 6.10, 2.45, 1.35, "Per-Partition WM", "30s Out-of-Order\n1m Tumble / 5m Hop", "41.9 ms", "teal", step=4)
    draw_pipeline_stage(ax, 10.45, 6.10, 2.40, 1.35, "Atomic Checkpoint", "Crash + 10-Evt Replay\nstream_state.json", "0 double-cnt", "amber", step=5)

    # Real-time sinks
    draw_pipeline_stage(ax, 14.05, 6.75, 2.80, 1.05, "1m KPIs & 5m Alerts", "gateway.kpis.1m + JSONL", "26 win · 6 alt", "blue", step=6)
    draw_pipeline_stage(ax, 14.05, 5.40, 2.80, 1.05, "Late-Data Side Out", "gateway.events.late", "16 late evt", "green", step=7)

    # Central Redpanda Event Bus
    draw_stream_bus(
        ax,
        0.85,
        16.75,
        4.40,
        "Redpanda Kafka Event Bus (localhost:19092, 3 partitions)  |  gateway.events.v1 · gateway.kpis.1m · gateway.events.late",
        color="#6366F1",
    )

    # Bottom Lakehouse / Reconciliation / F5 Export
    draw_pipeline_stage(ax, 0.85, 1.25, 3.40, 1.50, "Bronze Delta Table", "Partitioned (date, route)\nSchema-Enforced Raw", "576 rows", "purple", step=8)
    draw_pipeline_stage(ax, 5.10, 1.25, 3.40, 1.50, "Silver Delta Table", "Dedup + SLO/TPS Enrich\nACID Time-Travel", "v0:444->v3:556", "purple", step=9)
    draw_pipeline_stage(ax, 9.35, 1.25, 3.40, 1.50, "Gold KPIs & F5 Spine", "route_minute_kpis\nrouter_training_features", "256 ms batch", "amber", step=10)
    draw_pipeline_stage(ax, 13.60, 1.25, 3.20, 1.50, "Stream/Batch Audit", "540==540 · $0.511522\nExact Match Verified", "0.0000 drift", "green", step=11)

    # Top arrows
    draw_arrow(ax, (3.45, 7.25), (4.70, 6.95), color="#475569")
    draw_arrow(ax, (3.45, 5.90), (4.70, 6.55), color="#475569")
    draw_arrow(ax, (7.15, 6.78), (7.60, 6.78), color="#0D9488")
    draw_arrow(ax, (10.05, 6.78), (10.45, 6.78), color="#0D9488")
    draw_arrow(ax, (12.85, 7.05), (14.05, 7.25), color="#2563EB")
    draw_arrow(ax, (12.85, 6.35), (14.05, 5.95), color="#16A34A")

    # Bus connections (below telemetry pills)
    draw_arrow(ax, (2.10, 5.20), (2.10, 4.62), color="#6366F1")
    draw_arrow(ax, (5.92, 4.62), (5.92, 5.95), color="#6366F1")
    draw_arrow(ax, (2.55, 4.20), (2.55, 2.75), color="#6366F1")
    draw_arrow(ax, (15.45, 5.20), (15.45, 4.62), color="#16A34A", dashed=True)
    draw_arrow(ax, (15.20, 4.20), (15.20, 2.75), color="#16A34A", dashed=True)

    # Bottom lakehouse flow
    draw_arrow(ax, (4.25, 2.00), (5.10, 2.00), color="#7C3AED")
    draw_arrow(ax, (8.50, 2.00), (9.35, 2.00), color="#7C3AED")
    draw_arrow(ax, (12.75, 2.00), (13.60, 2.00), color="#D97706")

    _save_all(fig, "f4_streaming_pipeline", bg="#FAFBFD")


if __name__ == "__main__":
    build_cloud_icon_clusters()
    build_bytebytego_flow()
    build_streaming_pipeline()
