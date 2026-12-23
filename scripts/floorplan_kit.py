#!/usr/bin/env python3
"""
floorplan_kit.py — Programmatic Architectural Floor Plan & Structural Overlay Toolkit
Part of the `dream-home-architect` Antigravity Skill.

Draws crisp, to-scale 2D architectural floor plans and L1+L2 structural/MEP/acoustic
overlays using matplotlib, plus computes real-world framing height stacks and zoning
metrics (FAR, lot coverage) in either Imperial (ft) or Metric (m) coordinates.

Coordinate Convention:
  - X increases left -> right (West -> East by default).
  - Y increases top -> bottom (North -> South by default; inverted Y-axis matches
    standard architectural plan orientation with North at the top).
"""

import argparse
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch

# ------------------------------------------------------------------------------
# Architectural Color Palette
# ------------------------------------------------------------------------------
PALETTE = {
    "bg_paper": "#FAF9F6",
    "grass_bg": "#E9EFE5",
    "easement_bg": "#DDE5D7",
    "wall_dark": "#232B32",
    "floor_main": "#FFFFFF",
    "floor_bed": "#FCFBF8",
    "floor_bath": "#EEF5F8",
    "floor_garage": "#ECEEF0",
    "floor_closet": "#F4F0E8",
    "floor_adu": "#F6F9F2",
    "wood_deck": "#E6D2B5",
    "stone_patio": "#E0DAD0",
    "glass": "#2B7A9B",
    "furn_edge": "#7D8A96",
    "fixt_edge": "#536574",
    "fixt_fill": "#FFFFFF",
    "text_dark": "#1E252B",
    "text_sub": "#5C6873",
    "setback_line": "#B5946B",
    "ada_teal": "#2A9D8F",
    # Structural overlay colors
    "ov_l1_wall": "#5C6773",
    "ov_l2_wall": "#1E7D4B",
    "ov_beam": "#C0392B",
    "ov_acoustic": "#D48806",
    "ov_wet_fill": "#D4EBF9",
    "ov_wet_edge": "#1E6FA8",
}


# ------------------------------------------------------------------------------
# Canvas Setup
# ------------------------------------------------------------------------------
def setup_plan_canvas(
    title,
    subtitle,
    stats_line,
    lot_w=60.0,
    lot_d=100.0,
    view_xlim=None,
    view_ylim=None,
    setbacks=None,
    easement_west=0.0,
    north_label="↑  NORTH  ↑",
    south_label="↓  SOUTH  ↓",
    figsize=(15.0, 13.5),
    dpi=180,
):
    """Initialize a publication-grade architectural floor plan canvas.

    Args:
        title: Main drawing title.
        subtitle: Secondary specification line.
        stats_line: Highlighted zoning/engineering stats banner.
        lot_w: Lot width (X dimension, in ft or m).
        lot_d: Lot depth (Y dimension, in ft or m).
        view_xlim: Optional (xmin, xmax) viewport override.
        view_ylim: Optional (ymax, ymin) inverted viewport override (top=ymin, bottom=ymax).
        setbacks: Optional dict {"N": front, "S": rear, "W": left, "E": right}.
        easement_west: Optional hatched West easement width (0 to omit).
    """
    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(PALETTE["bg_paper"])
    plt.subplots_adjust(left=0.035, right=0.965, top=0.875, bottom=0.04)

    fig.text(
        0.035, 0.955, title,
        fontsize=15.5, fontweight="bold", color=PALETTE["text_dark"],
        family="DejaVu Sans", parse_math=False,
    )
    fig.text(
        0.035, 0.927, subtitle,
        fontsize=9.3, color=PALETTE["text_sub"],
        family="DejaVu Sans", parse_math=False,
    )
    fig.text(
        0.035, 0.896, stats_line,
        fontsize=8.8, fontweight="bold", color="#1F5B78", parse_math=False,
        bbox=dict(boxstyle="round,pad=0.34", facecolor="#EBF4F8", edgecolor="#B8D4E3", lw=0.9),
    )

    # North Arrow
    fig.text(0.950, 0.952, "N", fontsize=14, fontweight="bold", color=PALETTE["text_dark"], ha="center")
    fig.text(0.950, 0.922, "▲", fontsize=16, color=PALETTE["text_dark"], ha="center")

    pad_x = max(1.5, lot_w * 0.03)
    pad_y = max(1.5, lot_d * 0.03)
    xmin, xmax = view_xlim if view_xlim else (-pad_x, lot_w + pad_x)
    ymax, ymin = view_ylim if view_ylim else (lot_d + pad_y, -pad_y)
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymax, ymin)
    ax.set_aspect("equal")
    ax.axis("off")

    # Lot fill & border
    ax.add_patch(patches.Rectangle(
        (0, 0), lot_w, lot_d,
        facecolor=PALETTE["grass_bg"], edgecolor=PALETTE["wall_dark"], lw=1.6, zorder=1,
    ))

    # Optional West easement hatch
    if easement_west and easement_west > 0:
        ax.add_patch(patches.Rectangle(
            (0, 0), easement_west, lot_d,
            facecolor=PALETTE["easement_bg"], edgecolor="#9BB097", lw=0.6,
            hatch="///", alpha=0.55, zorder=2,
        ))
        ax.text(
            easement_west / 2.0, lot_d / 2.0, "UTILITY EASEMENT (KEEP CLEAR)",
            rotation=90, ha="center", va="center", fontsize=6.8,
            color="#5B7357", fontweight="bold", zorder=3,
        )

    # Optional setback envelope dashed box
    if setbacks:
        sw = setbacks.get("W", 0.0)
        se = setbacks.get("E", 0.0)
        sn = setbacks.get("N", 0.0)
        ss = setbacks.get("S", 0.0)
        ax.add_patch(patches.Rectangle(
            (sw, sn), lot_w - sw - se, lot_d - sn - ss,
            facecolor="none", edgecolor=PALETTE["setback_line"], lw=1.0, ls="--", zorder=2,
        ))

    if north_label:
        ax.text(
            lot_w / 2.0, max(ymin + 1.4, 1.4), north_label,
            ha="center", va="center", fontsize=7.6, fontweight="bold",
            color="#4B5863", zorder=4, parse_math=False,
        )
    if south_label:
        ax.text(
            lot_w / 2.0, min(ymax - 1.4, lot_d - 1.4), south_label,
            ha="center", va="center", fontsize=7.6, fontweight="bold",
            color="#4C7046", zorder=30, parse_math=False,
        )
    return fig, ax


# ------------------------------------------------------------------------------
# Architectural Primitives
# ------------------------------------------------------------------------------
def floor_fill(ax, x0, y0, x1, y1, color=None, z=5):
    ax.add_patch(patches.Rectangle(
        (x0, y0), x1 - x0, y1 - y0,
        facecolor=color or PALETTE["floor_main"], edgecolor="none", zorder=z,
    ))


def wall_rect(ax, x0, y0, x1, y1, color=None, z=20):
    ax.add_patch(patches.Rectangle(
        (x0, y0), x1 - x0, y1 - y0,
        facecolor=color or PALETTE["wall_dark"], edgecolor="none", zorder=z,
    ))


def draw_door(ax, hx, hy, width, closed_dir, open_dir, fill_col=None, wall_t=0.56, z=25):
    """Draw an architectural hinged door leaf + 90-degree swing arc, masking the wall opening."""
    fill_col = fill_col or PALETTE["floor_main"]
    dirs = {"E": (1, 0), "W": (-1, 0), "S": (0, 1), "N": (0, -1)}
    ang = {"E": 0, "S": 90, "W": 180, "N": 270}
    cx, cy = dirs[closed_dir]
    ox, oy = dirs[open_dir]

    if closed_dir in ("E", "W"):
        x0 = hx if cx > 0 else hx - width
        ax.add_patch(patches.Rectangle(
            (x0, hy - wall_t / 2.0), width, wall_t, facecolor=fill_col, edgecolor="none", zorder=z - 1,
        ))
    else:
        y0 = hy if cy > 0 else hy - width
        ax.add_patch(patches.Rectangle(
            (hx - wall_t / 2.0, y0), wall_t, width, facecolor=fill_col, edgecolor="none", zorder=z - 1,
        ))

    ax.plot([hx, hx + ox * width], [hy, hy + oy * width], color=PALETTE["wall_dark"], lw=1.45, zorder=z + 1)

    a1, a2 = ang[closed_dir], ang[open_dir]
    diff = (a2 - a1) % 360
    theta1, theta2 = (a1, a1 + 90) if diff == 90 else (a2, a2 + 90)
    ts = np.deg2rad(np.linspace(theta1, theta2, 32))
    ax.plot(hx + width * np.cos(ts), hy + width * np.sin(ts), color="#8B96A0", lw=0.85, ls="--", zorder=z)


def draw_pocket_door(ax, x0, y0, x1, y1, horiz=True, color=None, fill_col=None, z=25):
    color = color or PALETTE["wall_dark"]
    fill_col = fill_col or PALETTE["floor_main"]
    ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=fill_col, edgecolor="none", zorder=z - 1))
    if horiz:
        ym = (y0 + y1) / 2.0
        ax.plot([x0, x0 + (x1 - x0) * 0.65], [ym, ym], color=color, lw=1.6, zorder=z + 1)
        ax.plot([x0 + (x1 - x0) * 0.65, x1], [ym, ym], color=color, lw=0.9, ls=":", zorder=z)
    else:
        xm = (x0 + x1) / 2.0
        ax.plot([xm, xm], [y0, y0 + (y1 - y0) * 0.65], color=color, lw=1.6, zorder=z + 1)
        ax.plot([xm, xm], [y0 + (y1 - y0) * 0.65, y1], color=color, lw=0.9, ls=":", zorder=z)


def draw_bifold(ax, x_mid, y0, y1, swing_w=0.75, side="E", fill_col=None, wall_t=0.45, z=25):
    fill_col = fill_col or PALETTE["floor_main"]
    ax.add_patch(patches.Rectangle(
        (x_mid - wall_t / 2.0, y0), wall_t, y1 - y0, facecolor=fill_col, edgecolor="none", zorder=z - 1,
    ))
    ym = (y0 + y1) / 2.0
    dx = swing_w if side == "E" else -swing_w
    ax.plot([x_mid, x_mid + dx, x_mid], [y0, (y0 + ym) / 2.0, ym], color="#5A6875", lw=1.15, zorder=z + 1)
    ax.plot([x_mid, x_mid + dx, x_mid], [ym, (ym + y1) / 2.0, y1], color="#5A6875", lw=1.15, zorder=z + 1)


def draw_bifold_horiz(ax, x0, x1, y_mid, swing_h=0.75, side="S", fill_col=None, wall_t=0.45, z=25):
    fill_col = fill_col or PALETTE["floor_main"]
    ax.add_patch(patches.Rectangle(
        (x0, y_mid - wall_t / 2.0), x1 - x0, wall_t, facecolor=fill_col, edgecolor="none", zorder=z - 1,
    ))
    xm = (x0 + x1) / 2.0
    dy = swing_h if side == "S" else -swing_h
    ax.plot([x0, (x0 + xm) / 2.0, xm], [y_mid, y_mid + dy, y_mid], color="#5A6875", lw=1.15, zorder=z + 1)
    ax.plot([xm, (xm + x1) / 2.0, x1], [y_mid, y_mid + dy, y_mid], color="#5A6875", lw=1.15, zorder=z + 1)


def draw_window(ax, x0, y0, x1, y1, horiz=True, color=None, z=25):
    color = color or PALETTE["glass"]
    ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#FFFFFF", edgecolor=color, lw=1.0, zorder=z))
    if horiz:
        ym = (y0 + y1) / 2.0
        ax.plot([x0, x1], [ym, ym], color=color, lw=1.5, zorder=z + 1)
    else:
        xm = (x0 + x1) / 2.0
        ax.plot([xm, xm], [y0, y1], color=color, lw=1.5, zorder=z + 1)


def draw_slider(ax, x0, y0, x1, y1, horiz=True, color=None, z=25):
    color = color or PALETTE["glass"]
    ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#E8F4F8", edgecolor=color, lw=1.1, zorder=z))
    if horiz:
        xm = (x0 + x1) / 2.0
        ax.plot([x0, xm + 0.3], [y0 + (y1 - y0) * 0.35] * 2, color=color, lw=1.6, zorder=z + 1)
        ax.plot([xm - 0.3, x1], [y0 + (y1 - y0) * 0.65] * 2, color=color, lw=1.6, zorder=z + 1)
    else:
        ym = (y0 + y1) / 2.0
        ax.plot([x0 + (x1 - x0) * 0.35] * 2, [y0, ym + 0.3], color=color, lw=1.6, zorder=z + 1)
        ax.plot([x0 + (x1 - x0) * 0.65] * 2, [ym - 0.3, y1], color=color, lw=1.6, zorder=z + 1)


def draw_bed(ax, x, y, w, h, head="W", label="", z=12):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.35",
        facecolor="#F9FBFD", edgecolor=PALETTE["furn_edge"], lw=0.95, zorder=z,
    ))
    if head == "W":
        ph = (h - 0.9) / 2.0
        ax.add_patch(FancyBboxPatch((x + 0.25, y + 0.3), 1.15, ph, boxstyle="round,pad=0.02,rounding_size=0.2", facecolor="#FFFFFF", edgecolor="#9BA8B4", lw=0.8, zorder=z + 1))
        ax.add_patch(FancyBboxPatch((x + 0.25, y + 0.6 + ph), 1.15, ph, boxstyle="round,pad=0.02,rounding_size=0.2", facecolor="#FFFFFF", edgecolor="#9BA8B4", lw=0.8, zorder=z + 1))
    elif head == "E":
        ph = (h - 0.9) / 2.0
        ax.add_patch(FancyBboxPatch((x + w - 1.4, y + 0.3), 1.15, ph, boxstyle="round,pad=0.02,rounding_size=0.2", facecolor="#FFFFFF", edgecolor="#9BA8B4", lw=0.8, zorder=z + 1))
        ax.add_patch(FancyBboxPatch((x + w - 1.4, y + 0.6 + ph), 1.15, ph, boxstyle="round,pad=0.02,rounding_size=0.2", facecolor="#FFFFFF", edgecolor="#9BA8B4", lw=0.8, zorder=z + 1))
    elif head == "N":
        pw = (w - 0.9) / 2.0
        ax.add_patch(FancyBboxPatch((x + 0.3, y + 0.25), pw, 1.15, boxstyle="round,pad=0.02,rounding_size=0.2", facecolor="#FFFFFF", edgecolor="#9BA8B4", lw=0.8, zorder=z + 1))
        ax.add_patch(FancyBboxPatch((x + 0.6 + pw, y + 0.25), pw, 1.15, boxstyle="round,pad=0.02,rounding_size=0.2", facecolor="#FFFFFF", edgecolor="#9BA8B4", lw=0.8, zorder=z + 1))
    if label:
        tx = x + w * 0.58 if head == "W" else (x + w * 0.42 if head == "E" else x + w / 2.0)
        ax.text(tx, y + h / 2.0, label, ha="center", va="center", fontsize=5.5, color="#5B6B7A", style="italic", zorder=z + 2)


def draw_toilet(ax, cx, cy, facing="S", z=13):
    fe = PALETTE["fixt_edge"]
    ff = PALETTE["fixt_fill"]
    if facing == "S":
        ax.add_patch(patches.Rectangle((cx - 0.65, cy - 0.95), 1.3, 0.55, facecolor=ff, edgecolor=fe, lw=0.85, zorder=z))
        ax.add_patch(patches.Ellipse((cx, cy + 0.15), 1.15, 1.55, facecolor=ff, edgecolor=fe, lw=0.85, zorder=z))
    elif facing == "N":
        ax.add_patch(patches.Rectangle((cx - 0.65, cy + 0.4), 1.3, 0.55, facecolor=ff, edgecolor=fe, lw=0.85, zorder=z))
        ax.add_patch(patches.Ellipse((cx, cy - 0.15), 1.15, 1.55, facecolor=ff, edgecolor=fe, lw=0.85, zorder=z))
    elif facing == "E":
        ax.add_patch(patches.Rectangle((cx - 0.95, cy - 0.65), 0.55, 1.3, facecolor=ff, edgecolor=fe, lw=0.85, zorder=z))
        ax.add_patch(patches.Ellipse((cx + 0.15, cy), 1.55, 1.15, facecolor=ff, edgecolor=fe, lw=0.85, zorder=z))
    elif facing == "W":
        ax.add_patch(patches.Rectangle((cx + 0.4, cy - 0.65), 0.55, 1.3, facecolor=ff, edgecolor=fe, lw=0.85, zorder=z))
        ax.add_patch(patches.Ellipse((cx - 0.15, cy), 1.55, 1.15, facecolor=ff, edgecolor=fe, lw=0.85, zorder=z))


def draw_vanity(ax, x0, y0, x1, y1, sinks=1, horiz=True, z=13):
    fe = PALETTE["fixt_edge"]
    ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#F6F3ED", edgecolor=fe, lw=0.9, zorder=z))
    if horiz:
        ym = (y0 + y1) / 2.0
        xs = [(x0 + x1) / 2.0] if sinks == 1 else [x0 + (x1 - x0) * 0.27, x0 + (x1 - x0) * 0.73]
        for sx in xs:
            ax.add_patch(patches.Ellipse((sx, ym), 1.20, 0.90, facecolor="#FFFFFF", edgecolor=fe, lw=0.85, zorder=z + 1))
    else:
        xm = (x0 + x1) / 2.0
        ys = [(y0 + y1) / 2.0] if sinks == 1 else [y0 + (y1 - y0) * 0.27, y0 + (y1 - y0) * 0.73]
        for sy in ys:
            ax.add_patch(patches.Ellipse((xm, sy), 0.90, 1.20, facecolor="#FFFFFF", edgecolor=fe, lw=0.85, zorder=z + 1))


def draw_tub_or_shower(ax, x0, y0, x1, y1, curbless=False, label="", label_y_offset=0.0, z=12):
    fe = PALETTE["fixt_edge"]
    col = "#E1F0F4" if curbless else "#EAF4F7"
    ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=col, edgecolor=fe, lw=0.95, zorder=z))
    if curbless:
        ax.plot([x0, x1], [y0, y1], color="#A5C3CC", lw=0.65, ls=":", zorder=z + 0.5)
        ax.plot([x0, x1], [y1, y0], color="#A5C3CC", lw=0.65, ls=":", zorder=z + 0.5)
        ax.add_patch(patches.Circle(((x0 + x1) / 2.0, (y0 + y1) / 2.0), 0.17, facecolor="#FFFFFF", edgecolor=fe, lw=0.8, zorder=z + 1))
    else:
        ax.add_patch(FancyBboxPatch(
            (x0 + 0.22, y0 + 0.22), (x1 - x0) - 0.44, (y1 - y0) - 0.44,
            boxstyle="round,pad=0.05,rounding_size=0.45",
            facecolor="#FFFFFF", edgecolor="#8DAAB6", lw=0.85, zorder=z + 0.5,
        ))
    if label:
        ax.text(
            (x0 + x1) / 2.0, (y0 + y1) / 2.0 + label_y_offset, label,
            ha="center", va="center", fontsize=5.1, color="#2F4959", fontweight="bold",
            zorder=z + 2, parse_math=False,
        )


def draw_closet_rod(ax, x0, y0, x1, y1, horiz=True, z=12):
    if horiz:
        ym = (y0 + y1) / 2.0
        ax.plot([x0 + 0.2, x1 - 0.2], [ym, ym], color="#8B7E74", lw=0.9, ls="--", zorder=z)
    else:
        xm = (x0 + x1) / 2.0
        ax.plot([xm, xm], [y0 + 0.2, y1 - 0.2], color="#8B7E74", lw=0.9, ls="--", zorder=z)


def draw_ada_turn(ax, cx, cy, radius=2.5, label='60" TURN', z=14):
    ax.add_patch(patches.Circle((cx, cy), radius, facecolor="none", edgecolor=PALETTE["ada_teal"], lw=1.0, ls=":", zorder=z))
    ax.text(cx, cy, label, ha="center", va="center", fontsize=4.9, color="#237A70", fontweight="bold", zorder=z + 1, parse_math=False)


def draw_stairs(ax, x0, y0, x1, y1, risers=15, horiz=False, label="UP", z=10):
    ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#F3EFE6", edgecolor="#8B7E74", lw=0.85, zorder=z))
    if not horiz:
        for sy in np.linspace(y0, y1, risers + 1)[1:-1]:
            ax.plot([x0, x1], [sy, sy], color="#8B7E74", lw=0.7, zorder=z + 0.5)
    else:
        for sx in np.linspace(x0, x1, risers + 1)[1:-1]:
            ax.plot([sx, sx], [y0, y1], color="#8B7E74", lw=0.7, zorder=z + 0.5)
    if label:
        ax.text(
            (x0 + x1) / 2.0, (y0 + y1) / 2.0, label,
            ha="center", va="center", fontsize=5.2, fontweight="bold", color=PALETTE["text_dark"],
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFDF9", edgecolor="none", alpha=0.9),
            zorder=z + 2, parse_math=False,
        )


def draw_car(ax, cx, cy, w=6.2, l=15.4, z=12):
    ax.add_patch(FancyBboxPatch((cx - w / 2.0, cy - l / 2.0), w, l, boxstyle="round,pad=0.1,rounding_size=1.1", facecolor="#FFFFFF", edgecolor="#9AA3AC", lw=1.0, alpha=0.88, zorder=z))
    ax.add_patch(FancyBboxPatch((cx - w * 0.38, cy - l * 0.24), w * 0.76, l * 0.44, boxstyle="round,pad=0.05,rounding_size=0.4", facecolor="#E4E9EE", edgecolor="#9AA3AC", lw=0.75, zorder=z + 1))


def draw_label(ax, x, y, text, fontsize=5.6, color=None, bg="#FFFFFF", alpha=0.84, z=30):
    ax.text(
        x, y, text, ha="center", va="center", fontsize=fontsize, fontweight="bold",
        color=color or PALETTE["text_dark"], parse_math=False,
        bbox=dict(boxstyle="round,pad=0.13", facecolor=bg, edgecolor="none", alpha=alpha),
        zorder=z,
    )


def draw_overlay_box(ax, x0, y0, x1, y1, label="", kind="wet", fontsize=4.8, z=24):
    """Draw a semantic box on a Stacked Structural/Plumbing/Acoustic Overlay sheet."""
    styles = {
        "wet": (PALETTE["ov_wet_fill"], PALETTE["ov_wet_edge"], "#154360", 1.1),
        "beam": ("#FADBD8", PALETTE["ov_beam"], "#78281F", 1.5),
        "acoustic": ("#FCF3CF", PALETTE["ov_acoustic"], "#7D6608", 1.3),
        "bearing": ("#D4EFDF", PALETTE["ov_l2_wall"], "#145A32", 1.2),
    }
    fc, ec, tc, lw = styles.get(kind, styles["wet"])
    ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=fc, edgecolor=ec, lw=lw, alpha=0.88, zorder=z))
    if label:
        ax.text(
            (x0 + x1) / 2.0, (y0 + y1) / 2.0, label,
            ha="center", va="center", fontsize=fontsize, fontweight="bold",
            color=tc, zorder=z + 1, parse_math=False,
        )


# ------------------------------------------------------------------------------
# Engineering & Zoning Calculators (Real-World Framing Math!)
# ------------------------------------------------------------------------------
def check_framing_height_stack(
    slab_curb_in=8.0,
    l1_clear_in=102.0,
    l2_floor_assembly_in=13.25,
    l2_plate_in=102.0,
    raised_heel_in=10.5,
    eave_limit_in=None,
):
    """Sum actual as-built framing thickness (in inches) to verify height/daylight planes."""
    total_eave_in = slab_curb_in + l1_clear_in + l2_floor_assembly_in + l2_plate_in + raised_heel_in
    result = {
        "eave_in": round(total_eave_in, 2),
        "eave_ft": round(total_eave_in / 12.0, 2),
        "eave_m": round(total_eave_in * 0.0254, 3),
    }
    if eave_limit_in is not None:
        margin_in = eave_limit_in - total_eave_in
        result["margin_in"] = round(margin_in, 2)
        result["pass"] = margin_in >= 0
    return result


def check_zoning_metrics(lot_area, l1_area, l2_area, deck_and_stairs_area=0.0, far_limit=0.50, coverage_limit=0.35, stair_deduction=0.0):
    """Compute exact FAR, lot coverage, and remaining cushions (unit-agnostic: sf or m²)."""
    counted_far_area = l1_area + l2_area - stair_deduction
    far_ratio = counted_far_area / lot_area
    max_far_area = lot_area * far_limit

    total_coverage_area = l1_area + deck_and_stairs_area
    coverage_ratio = total_coverage_area / lot_area
    max_coverage_area = lot_area * coverage_limit

    return {
        "counted_far_area": round(counted_far_area, 1),
        "far_ratio": round(far_ratio, 4),
        "far_cushion": round(max_far_area - counted_far_area, 1),
        "far_pass": far_ratio <= far_limit,
        "coverage_area": round(total_coverage_area, 1),
        "coverage_pct": round(coverage_ratio * 100.0, 2),
        "coverage_cushion": round(max_coverage_area - total_coverage_area, 1),
        "coverage_pass": coverage_ratio <= coverage_limit,
    }


# ------------------------------------------------------------------------------
# Self-Test CLI
# ------------------------------------------------------------------------------
def _run_self_test(out_path):
    height = check_framing_height_stack(eave_limit_in=244.4)
    zoning = check_zoning_metrics(lot_area=6000, l1_area=1800, l2_area=1050, deck_and_stairs_area=160, stair_deduction=50)
    assert height["pass"], f"Expected height pass, got {height}"
    assert zoning["far_pass"] and zoning["coverage_pass"], f"Expected zoning pass, got {zoning}"

    fig, ax = setup_plan_canvas(
        title="DREAM HOME ARCHITECT — KIT SELF-TEST SAMPLE",
        subtitle="Programmatic To-Scale Architectural Plan Verification",
        stats_line=f"FAR: {zoning['far_ratio']}:1 (Pass)  |  Coverage: {zoning['coverage_pct']}% (Pass)  |  Real Eave: {height['eave_ft']}' (+{height['margin_in']}\" Margin)",
        lot_w=60.0, lot_d=86.0,
        setbacks={"N": 20.0, "S": 20.0, "W": 5.0, "E": 5.0},
        easement_west=5.0,
    )
    floor_fill(ax, 10, 20, 50, 58, PALETTE["floor_main"])
    floor_fill(ax, 10, 44, 24, 58, PALETTE["floor_bed"])
    floor_fill(ax, 24, 44, 34, 52, PALETTE["floor_bath"])
    wall_rect(ax, 10, 20, 50, 20.5)
    wall_rect(ax, 10, 57.5, 50, 58)
    wall_rect(ax, 10, 20, 10.5, 58)
    wall_rect(ax, 49.5, 20, 50, 58)
    draw_door(ax, 28, 20.25, 3.0, "E", "S")
    draw_slider(ax, 34, 57.5, 42, 58.0, horiz=True)
    draw_window(ax, 10.0, 47.0, 10.5, 53.0, horiz=False)
    draw_bed(ax, 11.0, 47.0, 5.5, 6.5, head="W", label="QUEEN")
    draw_ada_turn(ax, 19.5, 51.0)
    draw_tub_or_shower(ax, 29.0, 44.5, 33.8, 50.5, curbless=True, label="CURBLESS")
    draw_vanity(ax, 24.5, 49.5, 27.5, 51.2, sinks=1, horiz=True)
    draw_toilet(ax, 26.0, 46.2, facing="S")
    draw_stairs(ax, 35.0, 24.0, 38.6, 36.0, risers=15, label="UP 15R")
    draw_label(ax, 30.0, 32.0, "LIVING / DINING\n(Self-Test Verified)", fontsize=7.0)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    plt.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"SELF-TEST OK -> {out_path} | height={height} | zoning={zoning}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dream Home Architect floorplan_kit self-test")
    parser.add_argument("--self-test", metavar="OUT_PNG", help="Run toolkit verification and write a sample PNG")
    args = parser.parse_args()
    if args.self_test:
        _run_self_test(args.self_test)
    else:
        parser.print_help()
        sys.exit(0)
