"""
Shared official Microsoft Azure Architecture Icon renderer for Style 2 (Cloud Icon Clusters)
across azure-project-suite (F1-F6, P1-P2).

Visual signature (matching the crisp cloud-native aesthetic):
  - Clean white canvas (#FFFFFF)
  - Soft pastel dashed zones (mint/teal, sky blue, violet, amber, neutral slate)
  - Official Microsoft Azure & ecosystem PNG icons (transparent, borderless, crisp at 300 DPI)
  - Bold title + concise subtitle underneath each icon + optional white rounded detail pill
  - Crisp orthogonal arrows with clean edge labels
  - Exports 300-DPI PNG + SVG + standalone Interactive HTML
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import matplotlib.image as mpimg
import numpy as np
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image

SKILL_SCRIPTS = (
    r"C:\Users\Rituraj Singh\.gemini\antigravity\brain"
    r"\53148de5-f841-451e-a774-ba9a9658bd26\scratch\push-diagrams"
    r"\skills\skills\system-architecture-diagrams\scripts"
)
if os.path.isdir(SKILL_SCRIPTS) and SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)

from diagram_kit import export_interactive_html, new_canvas, save_canvas

ICONS_ROOT = Path(r"D:\azure-project-suite\.cache\icons-venv\Lib\site-packages\resources")

# Canonical icon catalog (official Microsoft Azure + Open-Source/Ecosystem PNGs)
ICON_MAP: dict[str, str] = {
    # Azure Compute & App Services
    "container_apps": "azure/compute/container-apps.png",
    "aca_env": "azure/other/container-apps-environments.png",
    "aks": "azure/compute/kubernetes-services.png",
    "acr": "azure/compute/container-registries.png",
    "functions": "azure/compute/function-apps.png",
    # Azure AI & ML
    "content_safety": "azure/aimachinelearning/cognitive-services.png",
    "openai_foundry": "azure/aimachinelearning/azure-openai.png",
    "ai_search": "azure/aimachinelearning/cognitive-search.png",
    "azure_ml": "azure/aimachinelearning/machine-learning.png",
    # Azure Data & Storage
    "sql_server": "azure/databases/sql-server.png",
    "sql_db": "azure/databases/sql-database.png",
    "cosmos_db": "azure/databases/azure-cosmos-db.png",
    "blob_storage": "azure/storage/storage-accounts.png",
    "blob_container": "azure/storage/blob-storage.png",
    "adls": "azure/storage/data-lake-storage.png",
    "databricks": "azure/analytics/azure-databricks.png",
    "event_hubs": "azure/analytics/event-hubs.png",
    # Azure Identity, Security & Governance
    "key_vault": "azure/security/key-vaults.png",
    "managed_identity": "azure/identity/entra-managed-identities.png",
    "entra_id": "azure/identity/azure-active-directory.png",
    "rbac_roles": "azure/identity/entra-identity-roles-and-administrators.png",
    "azure_policy": "azure/managementgovernance/policy.png",
    "bicep_arm": "azure/general/templates.png",
    "resource_group": "azure/general/resource-groups.png",
    # Azure Observability & Networking
    "log_analytics": "azure/monitor/log-analytics-workspaces.png",
    "app_insights": "azure/monitor/application-insights.png",
    "azure_monitor": "azure/monitor/monitor.png",
    "api_connections": "azure/integration/api-connections.png",
    "event_grid_topics": "azure/integration/event-grid-topics.png",
    "azure_workbooks": "azure/analytics/azure-workbooks.png",
    "stream_analytics": "azure/analytics/stream-analytics-jobs.png",
    "firewall": "azure/networking/firewalls.png",
    # Ecosystem / Local / Open-Source
    "github_actions": "onprem/ci/github-actions.png",
    "github": "onprem/vcs/github.png",
    "client": "onprem/client/client.png",
    "user": "onprem/client/user.png",
    "kafka": "onprem/queue/kafka.png",
    "flink": "onprem/analytics/flink.png",
    "spark": "onprem/analytics/spark.png",
    "mlflow": "onprem/mlops/mlflow.png",
    "docker": "onprem/container/docker.png",
    "python": "programming/language/python.png",
    "sql_generic": "generic/database/sql.png",
}

ZONE_THEMES: dict[str, tuple[str, str, str]] = {
    # (fill, border, title_color)
    "teal": ("#E8F6F4", "#0D9488", "#0F766E"),
    "blue": ("#ECF3FE", "#2563EB", "#1D4ED8"),
    "purple": ("#F4EFFD", "#7C3AED", "#6D28D9"),
    "amber": ("#FEF8E8", "#D97706", "#B45309"),
    "green": ("#ECFDF3", "#16A34A", "#15803D"),
    "slate": ("#F4F6F9", "#64748B", "#334155"),
}


def draw_header(ax, title: str, subtitle: str, *, x: float = 0.50, y_title: float = 8.92, y_sub: float = 8.48) -> None:
    ax.text(x, y_title, title, ha="left", va="center", fontsize=17.5, fontweight="bold", color="#1E293B")
    ax.text(x, y_sub, subtitle, ha="left", va="center", fontsize=10.5, color="#475569")


def draw_dashed_zone(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    theme: str = "blue",
    *,
    title_align: str = "left",
    title_x: float | None = None,
    zorder: int = 1,
) -> None:
    fill, border, title_col = ZONE_THEMES.get(theme, ZONE_THEMES["slate"])
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.16",
        facecolor=fill,
        edgecolor=border,
        linewidth=1.55,
        linestyle=(0, (4.5, 3.0)),
        zorder=zorder,
    )
    ax.add_patch(patch)
    if title:
        if title_align == "center":
            tx, ty, ha = (title_x if title_x is not None else x + w / 2.0), y + h - 0.34, "center"
            fs = 10.6
        elif title_align == "right":
            tx, ty, ha = (title_x if title_x is not None else x + w - 0.24), y + h - 0.30, "right"
            fs = 10.4
        else:
            tx, ty, ha = (title_x if title_x is not None else x + 0.24), y + h - 0.30, "left"
            fs = 10.4
        ax.text(
            tx,
            ty,
            title,
            ha=ha,
            va="center",
            fontsize=fs,
            fontweight="bold",
            color=title_col,
            zorder=zorder + 1,
        )


def _load_icon_rgba(icon_key: str, target_px: int = 160) -> np.ndarray:
    rel = ICON_MAP.get(icon_key)
    if not rel:
        raise KeyError(f"Unknown Azure icon key: '{icon_key}'. Available: {sorted(ICON_MAP.keys())}")
    full_path = ICONS_ROOT / rel
    if not full_path.exists():
        raise FileNotFoundError(f"Icon file missing: {full_path}")
    img = Image.open(full_path).convert("RGBA")
    # Fit inside a square canvas preserving aspect ratio so all icons align evenly
    img.thumbnail((target_px, target_px), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_px, target_px), (0, 0, 0, 0))
    ox = (target_px - img.width) // 2
    oy = (target_px - img.height) // 2
    canvas.paste(img, (ox, oy), img)
    return np.asarray(canvas)


def draw_azure_service(
    ax,
    cx: float,
    cy: float,
    icon_key: str,
    title: str,
    subtitle: str = "",
    *,
    icon_zoom: float = 0.36,
    icon_bg: str | None = None,
    callout: str | None = None,
    callout_w: float = 2.65,
    callout_h: float = 0.52,
    zorder: int = 4,
) -> dict[str, tuple[float, float]]:
    """
    Renders a crisp, borderless official Azure/ecosystem PNG icon centered at (cx, cy),
    with bold title + muted subtitle underneath and an optional white rounded detail pill.
    Returns connection anchor points {'left', 'right', 'top', 'bottom'}.
    """
    if icon_bg:
        bg_tile = FancyBboxPatch(
            (cx - 0.54, cy - 0.44),
            1.08,
            0.88,
            boxstyle="round,pad=0.02,rounding_size=0.14",
            facecolor=icon_bg,
            edgecolor="none",
            zorder=zorder - 1,
        )
        ax.add_patch(bg_tile)
    arr = _load_icon_rgba(icon_key, target_px=160)
    oi = OffsetImage(arr, zoom=icon_zoom)
    ab = AnnotationBbox(oi, (cx, cy), frameon=False, pad=0.0, zorder=zorder)
    ax.add_artist(ab)

    # Title & subtitle below icon
    y_title = cy - 0.56
    ax.text(
        cx,
        y_title,
        title,
        ha="center",
        va="top",
        fontsize=8.7,
        fontweight="bold",
        color="#0F172A",
        linespacing=1.18,
        zorder=zorder + 1,
    )
    n_title_lines = title.count("\n") + 1
    y_sub = y_title - 0.22 * n_title_lines
    if subtitle:
        ax.text(
            cx,
            y_sub,
            subtitle,
            ha="center",
            va="top",
            fontsize=7.3,
            color="#475569",
            linespacing=1.22,
            zorder=zorder + 1,
        )

    if callout:
        n_sub_lines = (subtitle.count("\n") + 1) if subtitle else 0
        y_box_top = y_sub - 0.18 * n_sub_lines - 0.12
        pill = FancyBboxPatch(
            (cx - callout_w / 2.0, y_box_top - callout_h),
            callout_w,
            callout_h,
            boxstyle="round,pad=0.02,rounding_size=0.09",
            facecolor="#FFFFFF",
            edgecolor="#CBD5E1",
            linewidth=1.0,
            zorder=zorder + 1,
        )
        ax.add_patch(pill)
        ax.text(
            cx,
            y_box_top - callout_h / 2.0,
            callout,
            ha="center",
            va="center",
            fontsize=6.9,
            color="#334155",
            linespacing=1.25,
            zorder=zorder + 2,
        )

    return {
        "left": (cx - 0.52, cy),
        "right": (cx + 0.52, cy),
        "top": (cx, cy + 0.50),
        "bottom": (cx, cy - 0.50),
    }


def draw_clean_arrow(
    ax,
    points: list[tuple[float, float]],
    *,
    label: str = "",
    label_pos: tuple[float, float] | None = None,
    color: str = "#475569",
    dashed: bool = False,
    lw: float = 1.65,
    label_color: str | None = None,
    label_bg: bool = False,
    head: bool = True,
    zorder: int = 3,
) -> None:
    """Draws a crisp multi-segment orthogonal connector with a clean arrowhead on the final segment."""
    ls = (0, (4.0, 2.8)) if dashed else "-"
    if not head:
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        ax.plot(xs, ys, color=color, linewidth=lw, linestyle=ls, solid_capstyle="round", zorder=zorder)
    else:
        if len(points) > 2:
            xs = [p[0] for p in points[:-1]]
            ys = [p[1] for p in points[:-1]]
            ax.plot(xs, ys, color=color, linewidth=lw, linestyle=ls, solid_capstyle="round", zorder=zorder)
        p0, p1 = points[-2], points[-1]
        arrow = FancyArrowPatch(
            p0,
            p1,
            arrowstyle="-|>,head_length=6.5,head_width=4.0",
            color=color,
            linewidth=lw,
            linestyle=ls,
            zorder=zorder,
        )
        ax.add_patch(arrow)

    if label:
        if label_pos is None:
            mid = len(points) // 2
            lx = (points[mid - 1][0] + points[mid][0]) / 2.0
            ly = (points[mid - 1][1] + points[mid][1]) / 2.0 + 0.14
        else:
            lx, ly = label_pos
        kwargs: dict[str, Any] = {
            "ha": "center",
            "va": "center",
            "fontsize": 7.5,
            "fontweight": "bold" if label_bg else "normal",
            "color": label_color or color,
            "zorder": zorder + 3,
        }
        if label_bg:
            kwargs["bbox"] = {"boxstyle": "round,pad=0.14", "facecolor": "#FFFFFF", "edgecolor": "#CBD5E1", "linewidth": 0.8}
        ax.text(lx, ly, label, **kwargs)


def draw_metric_pill(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    *,
    border: str = "#CBD5E1",
    title_color: str = "#0F172A",
    zorder: int = 4,
) -> None:
    pill = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.10",
        facecolor="#FFFFFF",
        edgecolor=border,
        linewidth=1.05,
        zorder=zorder,
    )
    ax.add_patch(pill)
    ax.text(x + w / 2.0, y + h * 0.66, title, ha="center", va="center", fontsize=7.6, fontweight="bold", color=title_color, zorder=zorder + 1)
    ax.text(x + w / 2.0, y + h * 0.28, subtitle, ha="center", va="center", fontsize=6.6, color="#475569", zorder=zorder + 1)


def save_azure_cluster_outputs(
    fig,
    out_dir: str | Path,
    stem: str,
    *,
    html_title: str,
    html_subtitle: str,
    nodes: list[dict[str, Any]] | None = None,
    bg: str = "#FFFFFF",
) -> None:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    png_path = out_path / f"{stem}.png"
    svg_path = out_path / f"{stem}.svg"
    html_path = out_path / f"{stem}.html"
    fig.savefig(svg_path, format="svg", facecolor=bg, bbox_inches="tight", pad_inches=0.18)
    export_interactive_html(
        fig,
        str(html_path),
        title=html_title,
        subtitle=html_subtitle,
        nodes=nodes or [],
        bg=bg,
    )
    save_canvas(fig, str(png_path), bg=bg, dpi=300)
    print(f"[OK] Saved {png_path} (+ .svg + .html)")


__all__ = [
    "ICON_MAP",
    "draw_azure_service",
    "draw_clean_arrow",
    "draw_dashed_zone",
    "draw_header",
    "draw_metric_pill",
    "mpimg",
    "new_canvas",
    "save_azure_cluster_outputs",
]
