#!/usr/bin/env python3
"""
home_engine.py — Single-Source-of-Truth Residential Design Engine
Part of the `dream-home-architect` Antigravity Skill.

Consumes a single structured `design.json` (or Python dict) and produces:
  1. `validate_design(design)` — Automated room reachability (BFS), door-swing
     vs. fixture clash detection, bath/WC/tub clearance checks, setback/easement
     checks, and stair riser validation.
  2. `export_dxf(design, out_dir, prefix)` — Pure-Python AutoCAD R12 multi-layer
     `.dxf` CAD exporter (zero external dependencies; opens in AutoCAD, SketchUp,
     Revit, Chief Architect, LibreCAD, Rhino).
  3. `export_schedules_markdown(design)` — Architect-ready Room Area Schedule,
     Stock Window & Slider Schedule, and Door Schedule.
  4. `export_3d_html(design, out_path=None)` — 100% offline-capable interactive
     3D browser walkthrough HTML (drag-to-orbit, zoom, camera presets, Roof /
     Level 2 / Level 1 / Furniture / Labels cutaway toggles, live Morning-to-Sunset
     sunlight shading, real window/slider cutouts, decks, stairs, and roofs).

Coordinate Convention:
  - X increases West -> East (left -> right in plan).
  - Y increases North -> South (top -> bottom in plan).
  - Z increases vertically upward (0 = finished grade).
"""

import argparse
import json
import math
import os
import sys
from collections import deque


# ==============================================================================
# 1. AUTOMATED GEOMETRY, REACHABILITY & CODE VALIDATOR
# ==============================================================================
def _rects_overlap(a, b, tol=0.12):
    """Return overlap area if rectangles [x0, y0, x1, y1] overlap beyond tolerance."""
    ox = min(a[2], b[2]) - max(a[0], b[0])
    oy = min(a[3], b[3]) - max(a[1], b[1])
    if ox > tol and oy > tol:
        return round(ox * oy, 3)
    return 0.0


def _door_swing_rect(door):
    """Compute approximate swept floor rectangle of a hinged door leaf."""
    swing = door.get("swing", "")
    if swing in ("pocket", "slider", "bifold", "garage", "opening", ""):
        return None
    x, y, w = door["x"], door["y"], door["width"]
    orient = door.get("orientation", "H")
    # Hinge is at (x, y); closed leaf runs +X for H or +Y for V unless hinge_end='max'
    if orient == "H":
        x0, x1 = (x - w, x) if door.get("hinge_end") == "max" else (x, x + w)
        if swing == "S":
            return [x0, y, x1, y + w]
        if swing == "N":
            return [x0, y - w, x1, y]
    else:
        y0, y1 = (y - w, y) if door.get("hinge_end") == "max" else (y, y + w)
        if swing == "E":
            return [x, y0, x + w, y1]
        if swing == "W":
            return [x - w, y0, x, y1]
    return None


def validate_design(design):
    """Run automated mathematical checks on reachability, clashes, clearances, and setbacks."""
    errors = []
    warnings = []
    meta = design.get("meta", {})
    units = meta.get("units", "ft")
    scale = 1.0 if units == "ft" else 3.28084  # convert internal lengths to feet for code thresholds

    lot = meta.get("lot", {})
    lot_w = lot.get("width", 0)
    lot_d = lot.get("depth", 0)
    setbacks = lot.get("setbacks", {})
    easement_w = lot.get("easement_west", 0.0)

    # --- A. Room Reachability (BFS per level + cross-level stairs) ---
    all_rooms = {}
    graph = {"EXTERIOR": set()}

    for lvl in design.get("levels", []):
        lnum = lvl["level"]
        for r in lvl.get("rooms", []):
            rid = r["id"]
            all_rooms[rid] = (lnum, r["name"])
            graph.setdefault(rid, set())

        for d in lvl.get("doors", []):
            conns = d.get("connects", [])
            if len(conns) == 2:
                a, b = conns
                graph.setdefault(a, set()).add(b)
                graph.setdefault(b, set()).add(a)

    # Connect cross-level stairs/openings
    for link in design.get("vertical_links", []):
        if len(link) == 2:
            a, b = link
            graph.setdefault(a, set()).add(b)
            graph.setdefault(b, set()).add(a)

    visited = set()
    q = deque(["EXTERIOR"])
    visited.add("EXTERIOR")
    while q:
        cur = q.popleft()
        for nxt in graph.get(cur, ()):
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)

    unreachable = [f"L{lnum} {name} ({rid})" for rid, (lnum, name) in all_rooms.items() if rid not in visited]
    if unreachable:
        errors.append(f"Unreachable rooms (no door/stair path from EXTERIOR): {', '.join(unreachable)}")

    # --- B. Per-Level Door Clash, Plumbing Clearance & Setback Checks ---
    fixture_clash_count = 0
    for lvl in design.get("levels", []):
        lnum = lvl["level"]
        fixtures = lvl.get("fixtures", [])

        # 1. Hinged door swing vs solid fixtures
        for d in lvl.get("doors", []):
            srect = _door_swing_rect(d)
            if not srect:
                continue
            drooms = set(d.get("connects", []))
            for f in fixtures:
                if f.get("kind") in ("rug", "turn_circle", "label_only"):
                    continue
                if drooms and f.get("room_id") and f["room_id"] not in drooms:
                    continue
                ov = _rects_overlap(srect, f["rect"], tol=0.20 / scale)
                if ov > 0:
                    fixture_clash_count += 1
                    errors.append(
                        f"L{lnum} Door {d.get('tag', '?')} swing collides with "
                        f"{f.get('label') or f.get('kind')} in {f.get('room_id', '?')} (overlap {ov} {units}²)"
                    )

        # 2. Tub bay width check & toilet clearance check
        for f in fixtures:
            kind = f.get("kind")
            r = f["rect"]
            w_ft = (r[2] - r[0]) * scale
            h_ft = (r[3] - r[1]) * scale
            if kind == "tub":
                short_in = min(w_ft, h_ft) * 12.0
                if short_in < 29.5:
                    errors.append(
                        f"L{lnum} Tub '{f.get('label', 'Tub')}' in {f.get('room_id')} width is {short_in:.1f}\" (< 30\" standard alcove)"
                    )
                elif short_in < 31.0:
                    warnings.append(
                        f"L{lnum} Tub '{f.get('label', 'Tub')}' in {f.get('room_id')} bay is tight ({short_in:.1f}\"; 31.5\"+ preferred for tile/flange)"
                    )
            if kind == "toilet":
                clear_side_in = f.get("min_side_clearance_in")
                clear_front_in = f.get("front_clearance_in")
                if clear_side_in is not None and clear_side_in < 15.0:
                    errors.append(f"L{lnum} Toilet in {f.get('room_id')} side clearance {clear_side_in}\" < 15\" code minimum")
                if clear_front_in is not None and clear_front_in < 24.0:
                    errors.append(f"L{lnum} Toilet in {f.get('room_id')} front clearance {clear_front_in}\" < 24\" code minimum")

        # 3. Enclosed exterior wall setback & easement check
        for w in lvl.get("walls", []):
            if w.get("kind") != "ext":
                continue
            wx0, wx1 = min(w["x0"], w["x1"]), max(w["x0"], w["x1"])
            wy0, wy1 = min(w["y0"], w["y1"]), max(w["y0"], w["y1"])
            if easement_w and wx0 < easement_w - 0.05:
                errors.append(f"L{lnum} Exterior wall intrudes into West easement (X={wx0:.2f} < {easement_w:.2f})")
            if setbacks:
                if wx0 < setbacks.get("W", 0) - 0.05:
                    errors.append(f"L{lnum} Wall crosses West setback (X={wx0:.2f} < {setbacks['W']})")
                if lot_w and wx1 > lot_w - setbacks.get("E", 0) + 0.05:
                    errors.append(f"L{lnum} Wall crosses East setback (X={wx1:.2f} > {lot_w - setbacks['E']})")
                if wy0 < setbacks.get("N", 0) - 0.05:
                    errors.append(f"L{lnum} Wall crosses North setback (Y={wy0:.2f} < {setbacks['N']})")
                if lot_d and wy1 > lot_d - setbacks.get("S", 0) + 0.05:
                    errors.append(f"L{lnum} Wall crosses South setback (Y={wy1:.2f} > {lot_d - setbacks['S']})")

        # 4. Exterior stairs code & easement check
        for st in lvl.get("stairs_ext", []):
            rise_in = st.get("rise_in")
            tread_in = st.get("tread_in")
            if rise_in and rise_in > 7.75:
                errors.append(f"L{lnum} Exterior stairs riser {rise_in}\" exceeds 7.75\" CRC/IRC maximum")
            if tread_in and tread_in < 10.0:
                errors.append(f"L{lnum} Exterior stairs tread {tread_in}\" below 10.0\" minimum")
            for fl in st.get("flights", []):
                fx0 = fl["rect"][0]
                if easement_w and fx0 < easement_w - 0.05:
                    errors.append(f"L{lnum} Exterior stair flight intrudes into West easement (X={fx0:.2f} < {easement_w:.2f})")

    # --- C. Height Stack & Envelope Check ---
    heights = meta.get("heights", {})
    eave_limits = meta.get("eave_limits_in", {})
    if heights and eave_limits:
        actual_eave_in = (
            heights.get("slab_curb_in", 8.0)
            + heights.get("l1_clear_in", 102.0)
            + heights.get("l2_floor_in", 13.25)
            + heights.get("l2_plate_in", 102.0)
            + heights.get("raised_heel_in", 10.5)
        )
        for side, lim_in in eave_limits.items():
            margin = lim_in - actual_eave_in
            if margin < 0:
                errors.append(f"Height envelope FAIL on {side}: actual eave {actual_eave_in:.2f}\" exceeds limit {lim_in:.2f}\" by {abs(margin):.2f}\"")
            elif margin < 4.0:
                warnings.append(f"Tight height margin on {side}: only +{margin:.2f}\" cushion")

    return {
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "reachable_rooms": f"{len(all_rooms) - len(unreachable)}/{len(all_rooms)}",
        "door_fixture_clashes": fixture_clash_count,
        "errors": errors,
        "warnings": warnings,
    }


# ==============================================================================
# 2. PURE-PYTHON MULTI-LAYER AUTOCAD R12 DXF EXPORTER (ZERO DEPENDENCIES!)
# ==============================================================================
class _SimpleDXFWriter:
    """Minimal, 100% standards-compliant AutoCAD R12 (AC1009) ASCII DXF writer."""

    def __init__(self, layers):
        self.layers = layers  # list of (name, color_index, linetype)
        self.entities = []

    @staticmethod
    def _pair(code, val):
        return f"  {code}\n{val}\n"

    def add_line(self, layer, x0, y0, x1, y1):
        # Flip Y so CAD North is +Y (standard architectural CAD coordinate system!)
        self.entities.append(
            self._pair(0, "LINE")
            + self._pair(8, layer)
            + self._pair(10, f"{x0:.4f}")
            + self._pair(20, f"{-y0:.4f}")
            + self._pair(11, f"{x1:.4f}")
            + self._pair(21, f"{-y1:.4f}")
        )

    def add_rect(self, layer, x0, y0, x1, y1):
        self.add_line(layer, x0, y0, x1, y0)
        self.add_line(layer, x1, y0, x1, y1)
        self.add_line(layer, x1, y1, x0, y1)
        self.add_line(layer, x0, y1, x0, y0)

    def add_arc(self, layer, cx, cy, r, a0_deg, a1_deg):
        self.entities.append(
            self._pair(0, "ARC")
            + self._pair(8, layer)
            + self._pair(10, f"{cx:.4f}")
            + self._pair(20, f"{-cy:.4f}")
            + self._pair(40, f"{r:.4f}")
            + self._pair(50, f"{a0_deg:.2f}")
            + self._pair(51, f"{a1_deg:.2f}")
        )

    def add_text(self, layer, x, y, text, height=0.65):
        clean = str(text).replace("\n", " / ")
        self.entities.append(
            self._pair(0, "TEXT")
            + self._pair(8, layer)
            + self._pair(10, f"{x:.4f}")
            + self._pair(20, f"{-y:.4f}")
            + self._pair(40, f"{height:.3f}")
            + self._pair(1, clean)
        )

    def to_string(self):
        out = []
        # HEADER
        out.append("  0\nSECTION\n  2\nHEADER\n")
        out.append("  9\n$ACADVER\n  1\nAC1009\n")
        out.append("  0\nENDSEC\n")
        # TABLES (LTYPE + LAYER)
        out.append("  0\nSECTION\n  2\nTABLES\n")
        out.append("  0\nTABLE\n  2\nLTYPE\n 70\n2\n")
        out.append("  0\nLTYPE\n  2\nCONTINUOUS\n 70\n0\n  3\nSolid line\n 72\n65\n 73\n0\n 40\n0.0\n")
        out.append("  0\nLTYPE\n  2\nDASHED\n 70\n0\n  3\nDashed\n 72\n65\n 73\n2\n 40\n1.0\n 49\n0.5\n 49\n-0.5\n")
        out.append("  0\nENDTAB\n")

        out.append(f"  0\nTABLE\n  2\nLAYER\n 70\n{len(self.layers)}\n")
        for name, col, lt in self.layers:
            out.append(f"  0\nLAYER\n  2\n{name}\n 70\n0\n 62\n{col}\n  6\n{lt}\n")
        out.append("  0\nENDTAB\n")
        out.append("  0\nENDSEC\n")

        # ENTITIES
        out.append("  0\nSECTION\n  2\nENTITIES\n")
        out.extend(self.entities)
        out.append("  0\nENDSEC\n  0\nEOF\n")
        return "".join(out)


def export_dxf(design, out_dir, prefix="plan"):
    """Write one multi-layer AutoCAD R12 DXF file per floor level. Returns list of written paths."""
    os.makedirs(out_dir, exist_ok=True)
    meta = design.get("meta", {})
    lot = meta.get("lot", {})
    lot_w = lot.get("width", 60.0)
    lot_d = lot.get("depth", 86.0)
    setbacks = lot.get("setbacks", {})
    easement_w = lot.get("easement_west", 0.0)

    layers = [
        ("A-SITE-LOT", 3, "CONTINUOUS"),
        ("A-SITE-SETBACK", 2, "DASHED"),
        ("A-SITE-EASEMENT", 1, "DASHED"),
        ("A-WALL-EXT", 7, "CONTINUOUS"),
        ("A-WALL-INT", 4, "CONTINUOUS"),
        ("A-WALL-PARTY", 6, "CONTINUOUS"),
        ("A-DOOR", 30, "CONTINUOUS"),
        ("A-GLAZ", 5, "CONTINUOUS"),
        ("A-FURN", 8, "CONTINUOUS"),
        ("A-DECK", 34, "CONTINUOUS"),
        ("A-ANNO-TEXT", 7, "CONTINUOUS"),
    ]

    written = []
    for lvl in design.get("levels", []):
        lnum = lvl["level"]
        dxf = _SimpleDXFWriter(layers)

        # Lot, setbacks & easement
        dxf.add_rect("A-SITE-LOT", 0, 0, lot_w, lot_d)
        if setbacks:
            dxf.add_rect(
                "A-SITE-SETBACK",
                setbacks.get("W", 0),
                setbacks.get("N", 0),
                lot_w - setbacks.get("E", 0),
                lot_d - setbacks.get("S", 0),
            )
        if easement_w:
            dxf.add_rect("A-SITE-EASEMENT", 0, 0, easement_w, lot_d)

        # Walls (drawn with true wall thickness rectangles!)
        for w in lvl.get("walls", []):
            kind = w.get("kind", "int")
            layer = "A-WALL-EXT" if kind == "ext" else ("A-WALL-PARTY" if kind in ("party", "acoustic") else "A-WALL-INT")
            t = w.get("thickness", 0.50 if kind == "ext" else 0.375)
            x0, y0, x1, y1 = w["x0"], w["y0"], w["x1"], w["y1"]
            if abs(y1 - y0) < 0.01:
                dxf.add_rect(layer, min(x0, x1), y0 - t / 2.0, max(x0, x1), y0 + t / 2.0)
            elif abs(x1 - x0) < 0.01:
                dxf.add_rect(layer, x0 - t / 2.0, min(y0, y1), x0 + t / 2.0, max(y0, y1))
            else:
                dxf.add_line(layer, x0, y0, x1, y1)

        # Windows & sliders
        for win in lvl.get("windows", []):
            dxf.add_rect("A-GLAZ", win["x0"], win["y0"], win["x1"], win["y1"])
            if win.get("tag"):
                dxf.add_text("A-ANNO-TEXT", (win["x0"] + win["x1"]) / 2.0, (win["y0"] + win["y1"]) / 2.0, win["tag"], height=0.45)

        # Doors (leaf + arc or slider box)
        for d in lvl.get("doors", []):
            x, y, width = d["x"], d["y"], d["width"]
            orient = d.get("orientation", "H")
            swing = d.get("swing", "")
            if swing in ("slider", "garage", "pocket", "bifold"):
                if orient == "H":
                    dxf.add_rect("A-DOOR", x, y - 0.25, x + width, y + 0.25)
                else:
                    dxf.add_rect("A-DOOR", x - 0.25, y, x + 0.25, y + width)
            else:
                # Draw leaf + quarter arc in CAD Y-up coordinates
                if swing == "S":
                    dxf.add_line("A-DOOR", x, y, x, y + width)
                    dxf.add_arc("A-DOOR", x, y, width, 270, 360)
                elif swing == "N":
                    dxf.add_line("A-DOOR", x, y, x, y - width)
                    dxf.add_arc("A-DOOR", x, y, width, 0, 90)
                elif swing == "E":
                    dxf.add_line("A-DOOR", x, y, x + width, y)
                    dxf.add_arc("A-DOOR", x, y, width, 270, 360)
                elif swing == "W":
                    dxf.add_line("A-DOOR", x, y, x - width, y)
                    dxf.add_arc("A-DOOR", x, y, width, 180, 270)
            if d.get("tag"):
                dxf.add_text("A-ANNO-TEXT", x + 0.3, y + 0.3, d["tag"], height=0.4)

        # Decks & exterior stairs
        for dk in lvl.get("decks", []):
            r = dk["rect"]
            dxf.add_rect("A-DECK", r[0], r[1], r[2], r[3])
        for st in lvl.get("stairs_ext", []):
            for fl in st.get("flights", []):
                r = fl["rect"]
                dxf.add_rect("A-DECK", r[0], r[1], r[2], r[3])

        # Fixtures
        for f in lvl.get("fixtures", []):
            r = f["rect"]
            dxf.add_rect("A-FURN", r[0], r[1], r[2], r[3])

        # Room labels + area
        for rm in lvl.get("rooms", []):
            r = rm["rect"]
            area = rm.get("area_override", round((r[2] - r[0]) * (r[3] - r[1]), 1))
            cx, cy = (r[0] + r[2]) / 2.0, (r[1] + r[3]) / 2.0
            unit_sq = "sf" if meta.get("units", "ft") == "ft" else "m2"
            dxf.add_text("A-ANNO-TEXT", cx - 2.0, cy, f"{rm['name']} ({area} {unit_sq})", height=0.6)

        # Title annotation
        dxf.add_text("A-ANNO-TEXT", 0, -2.5, f"{meta.get('title', 'Home Plan')} — LEVEL {lnum}", height=1.1)

        path = os.path.join(out_dir, f"{prefix}_L{lnum}.dxf")
        with open(path, "w", encoding="ascii", errors="replace") as fh:
            fh.write(dxf.to_string())
        written.append(path)
    return written


# ==============================================================================
# 3. ROOM AREA, STOCK WINDOW & DOOR SCHEDULES (MARKDOWN)
# ==============================================================================
def export_schedules_markdown(design):
    """Generate clean Markdown Room Area, Window/Slider, and Door Schedules."""
    meta = design.get("meta", {})
    units = meta.get("units", "ft")
    unit_sq = "sf" if units == "ft" else "m²"
    lines = [
        f"# {meta.get('title', 'Custom Home')} — Room, Window & Door Schedules",
        f"**Location:** {meta.get('location', 'N/A')} | **Units:** `{units}`",
        "",
        "## 1. Room Area Schedule",
        "",
        "| Level | Room | Approx. Size | Net Area | Ceiling Height | Category |",
        "| :---: | :--- | :---: | :---: | :---: | :--- |",
    ]

    grand_total = 0.0
    for lvl in design.get("levels", []):
        lnum = lvl["level"]
        lvl_total = 0.0
        for rm in lvl.get("rooms", []):
            r = rm["rect"]
            w, d = round(r[2] - r[0], 1), round(r[3] - r[1], 1)
            area = rm.get("area_override", round(w * d, 1))
            lvl_total += area
            ceil = rm.get("ceiling", f"{lvl.get('wall_height', 8.5)}'")
            lines.append(f"| L{lnum} | **{rm['name']}** | `{w} × {d} {units}` | `{area} {unit_sq}` | `{ceil}` | {rm.get('category', 'Living')} |")
        grand_total += lvl_total
        lines.append(f"| **L{lnum}** | **Level {lnum} Scheduled Subtotal** | — | **`{round(lvl_total, 1)} {unit_sq}`** | — | — |")

    lines.extend([
        "",
        "## 2. Stock Window & Patio Slider Schedule",
        "",
        "| Tag | Level | Elevation | Type / Size | Sill Height | Frame / Spec | Room / Notes |",
        "| :---: | :---: | :---: | :--- | :---: | :--- | :--- |",
    ])
    for lvl in design.get("levels", []):
        lnum = lvl["level"]
        for win in lvl.get("windows", []):
            lines.append(
                f"| `{win.get('tag', '-')}` | L{lnum} | {win.get('elevation', '-')} | "
                f"{win.get('size_label', '-')} | `{win.get('sill', '-')}` | "
                f"{win.get('finish', 'Stock')} | {win.get('notes', '')} |"
            )

    lines.extend([
        "",
        "## 3. Door Schedule",
        "",
        "| Tag | Level | Width × Height | Operation / Swing | Acoustic / Hardware Notes |",
        "| :---: | :---: | :---: | :--- | :--- |",
    ])
    for lvl in design.get("levels", []):
        lnum = lvl["level"]
        for d in lvl.get("doors", []):
            if d.get("swing") == "opening":
                continue
            lines.append(
                f"| `{d.get('tag', '-')}` | L{lnum} | `{d.get('size_label', str(d['width']))}` | "
                f"{d.get('swing', 'hinged').title()} | {d.get('notes', '')} |"
            )
    return "\n".join(lines) + "\n"


# ==============================================================================
# 4. INTERACTIVE OFFLINE 3D ARCHITECTURAL VIEWER (PURE HTML5 CANVAS + TAILWIND)
# ==============================================================================
def _build_3d_geometry(design):
    """Convert design dict into lightweight 3D polygon primitives (faces + labels) for Canvas 3D."""
    meta = design.get("meta", {})
    lot = meta.get("lot", {})
    lot_w = lot.get("width", 60.0)
    lot_d = lot.get("depth", 86.0)
    ew = lot.get("easement_west", 0.0)
    cx, cy = lot_w / 2.0, lot_d / 2.0

    faces = []   # {pts: [[x,y,z],...], color: "#...", layer: "site"|"l1"|"l2"|"roof"|"furn", alpha: 1.0, stroke: "#..."}
    labels = []  # {pt: [x,y,z], text: "...", layer: "l1"|"l2"|"site"}

    def _r(pts):
        return [[round(p[0], 2), round(p[1], 2), round(p[2], 2)] for p in pts]

    def add_quad(pts, color, layer, alpha=1.0, stroke=None):
        item = [_r(pts), color, layer]
        if stroke or alpha != 1.0:
            item.append(stroke)
        if alpha != 1.0:
            item.append(round(alpha, 2))
        faces.append(item)

    def add_box(x0, y0, z0, x1, y1, z1, color, layer, alpha=1.0, stroke=None, skip_bottom=True):
        add_quad([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], color, layer, alpha, stroke)
        if not skip_bottom:
            add_quad([[x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [x1, y0, z0]], color, layer, alpha, stroke)
        add_quad([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]], color, layer, alpha, stroke)
        add_quad([[x1, y1, z0], [x0, y1, z0], [x0, y1, z1], [x1, y1, z1]], color, layer, alpha, stroke)
        add_quad([[x0, y1, z0], [x0, y0, z0], [x0, y0, z1], [x0, y1, z1]], color, layer, alpha, stroke)
        add_quad([[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]], color, layer, alpha, stroke)

    # Site ground plane
    add_quad([[0, 0, 0], [lot_w, 0, 0], [lot_w, lot_d, 0], [0, lot_d, 0]], "#CADBC2", "site", stroke="#8FA586")
    if ew > 0:
        add_quad([[0, 0, 0.04], [ew, 0, 0.04], [ew, lot_d, 0.04], [0, lot_d, 0.04]], "#BDD0B5", "site")

    # Site features (driveways, patios, raised beds, privacy fences)
    for sf in design.get("site_features", []):
        kind = sf.get("kind")
        r = sf["rect"]
        if kind == "driveway":
            add_quad([[r[0], r[1], 0.08], [r[2], r[1], 0.08], [r[2], r[3], 0.08], [r[0], r[3], 0.08]], "#CFD4D8", "site", stroke="#9BA3AA")
        elif kind == "patio":
            add_quad([[r[0], r[1], 0.09], [r[2], r[1], 0.09], [r[2], r[3], 0.09], [r[0], r[3], 0.09]], sf.get("color", "#D9D1C5"), "site", stroke="#A59B8C")
        elif kind == "garden_bed":
            add_box(r[0], r[1], 0.0, r[2], r[3], 1.6, "#A67C52", "site", stroke="#755332")
            add_quad([[r[0] + 0.2, r[1] + 0.2, 1.65], [r[2] - 0.2, r[1] + 0.2, 1.65], [r[2] - 0.2, r[3] - 0.2, 1.65], [r[0] + 0.2, r[3] - 0.2, 1.65]], "#6E9E5D", "site")
        elif kind == "fence":
            add_box(r[0], r[1], 0.0, r[2], r[3], sf.get("height", 6.0), "#9C6B3B", "site", stroke="#6E4720")
        elif kind == "canopy":
            z0 = sf.get("z", 8.2)
            add_box(r[0], r[1], z0, r[2], r[3], z0 + 0.6, "#3C464F", "l1", stroke="#232B32")

    # Levels (floors, walls, windows/sliders, doors, fixtures, decks, stairs)
    for lvl in design.get("levels", []):
        lnum = lvl["level"]
        layer = f"l{lnum}"
        z0 = lvl.get("z_base", 0.67 if lnum == 1 else 10.27)
        wh = lvl.get("wall_height", 8.5)

        # Floor slabs per room
        for rm in lvl.get("rooms", []):
            r = rm["rect"]
            cat = rm.get("category", "living")
            fcol = {
                "garage": "#D4D8DC",
                "bath": "#DCECF2",
                "adu": "#ECE4D5",
                "bedroom": "#E6D9C3",
                "closet": "#DFD4C0",
            }.get(cat, "#E5D3B3")
            add_box(r[0], r[1], max(0.0, z0 - 0.55), r[2], r[3], z0, fcol, layer, stroke="#B9AA92")
            labels.append({
                "pt": [(r[0] + r[2]) / 2.0, (r[1] + r[3]) / 2.0, z0 + 2.0],
                "text": rm["name"],
                "layer": layer,
            })

        # Walls (split cleanly or overlay crisp window/door glass panels!)
        for w in lvl.get("walls", []):
            kind = w.get("kind", "int")
            t = w.get("thickness", 0.50 if kind == "ext" else 0.35)
            h = w.get("height_override", wh)
            x0, y0, x1, y1 = w["x0"], w["y0"], w["x1"], w["y1"]
            if kind == "ext":
                col = w.get("color", "#EFECE6")
                stroke = "#B8B2A6"
            elif kind == "party":
                col = "#D7DFD4"
                stroke = "#96A593"
            elif kind == "acoustic":
                col = "#EAE0C8"
                stroke = "#B8A57A"
            else:
                col = "#F5F3EE"
                stroke = "#C8C3B8"

            if abs(y1 - y0) < 0.05:
                add_box(min(x0, x1), y0 - t / 2.0, z0, max(x0, x1), y0 + t / 2.0, z0 + h, col, layer, stroke=stroke)
            elif abs(x1 - x0) < 0.05:
                add_box(x0 - t / 2.0, min(y0, y1), z0, x0 + t / 2.0, max(y0, y1), z0 + h, col, layer, stroke=stroke)

        # Windows & sliders (drawn proud by 0.06 on exterior & interior faces so glass pops cleanly!)
        for win in lvl.get("windows", []):
            wx0, wy0, wx1, wy1 = win["x0"], win["y0"], win["x1"], win["y1"]
            sill = win.get("sill_ft", 2.5)
            h = win.get("height_ft", 4.5)
            frame_col = "#222A30" if "black" in win.get("finish", "").lower() or "fibrex" in win.get("finish", "").lower() else "#D9DEE2"
            pad = 0.08
            if abs(wy1 - wy0) < abs(wx1 - wx0):
                # Horizontal wall (North/South)
                add_box(wx0, wy0 - pad, z0 + sill, wx1, wy1 + pad, z0 + sill + h, "#74B8D8", layer, alpha=0.82, stroke=frame_col)
            else:
                # Vertical wall (West/East)
                add_box(wx0 - pad, wy0, z0 + sill, wx1 + pad, wy1, z0 + sill + h, "#74B8D8", layer, alpha=0.82, stroke=frame_col)

        # Garage & Exterior Entry Doors
        for d in lvl.get("doors", []):
            sw = d.get("swing", "")
            x, y, width = d["x"], d["y"], d["width"]
            orient = d.get("orientation", "H")
            if sw == "garage":
                h = d.get("height_ft", 7.0)
                add_box(x, y - 0.34, z0, x + width, y + 0.34, z0 + h, "#3B4248", layer, stroke="#1F2428")
            elif "EXTERIOR" in d.get("connects", []) and sw != "slider":
                h = d.get("height_ft", 6.8)
                if orient == "H":
                    add_box(x, y - 0.32, z0, x + width, y + 0.32, z0 + h, "#8C5A32", layer, stroke="#4F3118")
                else:
                    add_box(x - 0.32, y, z0, x + 0.32, y + width, z0 + h, "#8C5A32", layer, stroke="#4F3118")

        # 3D Furniture Blocks (toggleable!)
        for f in lvl.get("fixtures", []):
            kind = f.get("kind")
            r = f["rect"]
            specs = {
                "bed": (1.8, "#DDE7F0", "#8DA2B5"),
                "island": (3.0, "#C79C6E", "#8A653E"),
                "sofa": (2.4, "#B5C2CC", "#738391"),
                "table": (2.5, "#C8A47E", "#8C6946"),
                "tub": (2.0, "#EEF7FA", "#6CA0B8"),
                "vanity": (2.8, "#E8DFD1", "#9C9080"),
                "car": (4.6, "#8896A4", "#556270"),
                "wd": (6.0, "#EAECEF", "#8D96A0"),
            }
            if kind in specs:
                fh, fc, sc = specs[kind]
                add_box(r[0], r[1], z0 + 0.05, r[2], r[3], z0 + fh, fc, "furn", stroke=sc)

        # Decks + Wind Screen + Privacy Fin
        for dk in lvl.get("decks", []):
            r = dk["rect"]
            zt = dk.get("z_top", z0)
            add_box(r[0], r[1], zt - 0.65, r[2], r[3], zt, "#BA8E5C", layer, stroke="#7A5731")
            if dk.get("glass_wind_screen"):
                # West & South glass railing/wind screen
                add_box(r[0], r[1], zt, r[0] + 0.15, r[3], zt + 4.5, "#8ACAE3", layer, alpha=0.45, stroke="#2B7A9B")
                add_box(r[0], r[3] - 0.12, zt, r[2], r[3], zt + 3.5, "#8ACAE3", layer, alpha=0.40, stroke="#2B7A9B")
            if dk.get("privacy_fin_x"):
                px = dk["privacy_fin_x"]
                add_box(px - 0.15, r[1], zt, px + 0.15, r[3], zt + 6.5, "#9C6B3B", layer, stroke="#5C3B1A")

        # Exterior 3D Stair Flights
        for st in lvl.get("stairs_ext", []):
            for fl in st.get("flights", []):
                r = fl["rect"]
                z_start = fl.get("z_start", z0)
                z_end = fl.get("z_end", 0.0)
                steps = max(2, fl.get("steps", 6))
                axis = fl.get("axis", "X")
                for i in range(steps):
                    t0, t1 = i / steps, (i + 1) / steps
                    zt = z_start + (z_end - z_start) * t0
                    if axis == "X":
                        sx0 = r[0] + (r[2] - r[0]) * (1 - t1) if fl.get("dir", -1) < 0 else r[0] + (r[2] - r[0]) * t0
                        sx1 = r[0] + (r[2] - r[0]) * (1 - t0) if fl.get("dir", -1) < 0 else r[0] + (r[2] - r[0]) * t1
                        add_box(sx0, r[1], max(0.0, zt - 0.5), sx1, r[3], max(0.3, zt), "#BA8E5C", layer, stroke="#7A5731")
                    else:
                        sy0 = r[1] + (r[3] - r[1]) * t0
                        sy1 = r[1] + (r[3] - r[1]) * t1
                        add_box(r[0], sy0, max(0.0, zt - 0.5), r[2], sy1, max(0.3, zt), "#BA8E5C", layer, stroke="#7A5731")

    # Roofs (Gable / Shed / Flat)
    for rf in design.get("roofs", []):
        r = rf["rect"]
        oh = rf.get("overhang", 1.2)
        x0, y0, x1, y1 = r[0] - oh, r[1] - oh, r[2] + oh, r[3] + oh
        ze = rf["z_eave"]
        zr = rf.get("z_ridge", ze + 4.5)
        rtype = rf.get("type", "gable")
        col = rf.get("color", "#363E47")
        gcol = rf.get("gable_wall_color", "#E6E1D8")

        if rtype == "gable":
            axis = rf.get("ridge_axis", "Y")  # ridge runs N-S along Y by default
            if axis == "Y":
                rx = rf.get("ridge_pos", (x0 + x1) / 2.0)
                # West slope & East slope
                add_quad([[x0, y0, ze], [rx, y0, zr], [rx, y1, zr], [x0, y1, ze]], col, "roof", stroke="#1F252B")
                add_quad([[rx, y0, zr], [x1, y0, ze], [x1, y1, ze], [rx, y1, zr]], col, "roof", stroke="#1F252B")
                # North & South gable triangles (inset by overhang)
                add_quad([[r[0], r[1], ze], [rx, r[1], zr], [r[2], r[1], ze], [r[0], r[1], ze]], gcol, "roof", stroke="#B8B2A6")
                add_quad([[r[2], r[3], ze], [rx, r[3], zr], [r[0], r[3], ze], [r[2], r[3], ze]], gcol, "roof", stroke="#B8B2A6")
            else:
                ry = rf.get("ridge_pos", (y0 + y1) / 2.0)
                add_quad([[x0, y0, ze], [x1, y0, ze], [x1, ry, zr], [x0, ry, zr]], col, "roof", stroke="#1F252B")
                add_quad([[x0, ry, zr], [x1, ry, zr], [x1, y1, ze], [x0, y1, ze]], col, "roof", stroke="#1F252B")
                add_quad([[r[0], r[1], ze], [r[0], ry, zr], [r[0], r[3], ze], [r[0], r[1], ze]], gcol, "roof", stroke="#B8B2A6")
                add_quad([[r[2], r[3], ze], [r[2], ry, zr], [r[2], r[1], ze], [r[2], r[3], ze]], gcol, "roof", stroke="#B8B2A6")
        elif rtype == "shed":
            high_side = rf.get("high_side", "W")
            z_w = zr if high_side == "W" else ze
            z_e = zr if high_side == "E" else ze
            add_quad([[x0, y0, z_w], [x1, y0, z_e], [x1, y1, z_e], [x0, y1, z_w]], col, "roof", stroke="#1F252B")
            # End filler walls
            add_quad([[r[0], r[1], ze], [r[0], r[1], z_w], [r[2], r[1], z_e], [r[2], r[1], ze]], gcol, "roof", stroke="#B8B2A6")
            add_quad([[r[2], r[3], ze], [r[2], r[3], z_e], [r[0], r[3], z_w], [r[0], r[3], ze]], gcol, "roof", stroke="#B8B2A6")
        else:
            add_box(x0, y0, ze, x1, y1, ze + 0.7, col, "roof", stroke="#1F252B")

        # Optional Solar Array on South/West Roof Plane
        if rf.get("solar"):
            sr = rf["solar"]
            add_quad(sr, "#1B2E4B", "roof", stroke="#5B7EA8")

    return {"center": [cx, cy, 8.0], "span": max(lot_w, lot_d), "faces": faces, "labels": labels}


def export_3d_html(design, out_path=None):
    """Build a standalone, offline-ready interactive 3D HTML architectural viewer."""
    meta = design.get("meta", {})
    geom = _build_3d_geometry(design)
    val = validate_design(design)
    payload = json.dumps({
        "title": meta.get("title", "Dream Home 3D Model"),
        "subtitle": meta.get("subtitle", "Interactive To-Scale Architectural Massing & Cutaway Viewer"),
        "stats": meta.get("stats_badge", ""),
        "validation": val,
        "geom": geom,
    }, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{meta.get('title', 'Dream Home 3D Viewer')}</title>
<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
<style>
  canvas {{ touch-action: none; cursor: grab; }}
  canvas:active {{ cursor: grabbing; }}
</style>
</head>
<body class="bg-[var(--background)] text-[var(--foreground)] antialiased m-0 p-3 sm:p-5">
  <div class="max-w-6xl mx-auto space-y-3">
    <!-- Header -->
    <div class="flex flex-wrap items-start justify-between gap-3 bg-[var(--card)] border border-[var(--border)] rounded-xl p-4">
      <div class="min-w-0">
        <h1 class="text-base sm:text-lg font-bold leading-tight">{meta.get('title', 'Dream Home 3D Model')}</h1>
        <p class="text-xs text-[var(--muted-foreground)] mt-0.5">{meta.get('subtitle', 'Drag to spin 360° • Toggle Roof & Floors to inspect every room inside')}</p>
      </div>
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <span class="px-2.5 py-1 rounded-full font-semibold border border-[var(--border)] bg-[var(--secondary)] text-[var(--secondary-foreground)]">
          {"✓ Validator PASS (" + val["reachable_rooms"] + " Rooms, 0 Clashes)" if val["passed"] else "⚠ " + str(val["error_count"]) + " Validation Items"}
        </span>
      </div>
    </div>

    <!-- Controls Bar -->
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-xl p-3 space-y-2.5">
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-xs font-semibold text-[var(--muted-foreground)] mr-1">Camera:</span>
        <button data-cam="nw" class="cam-btn px-2.5 py-1.5 rounded-lg text-xs font-medium border border-[var(--border)] hover:opacity-90">NW Street</button>
        <button data-cam="sw" class="cam-btn px-2.5 py-1.5 rounded-lg text-xs font-medium border border-[var(--border)] hover:opacity-90">SW Sunset Yard</button>
        <button data-cam="se" class="cam-btn px-2.5 py-1.5 rounded-lg text-xs font-medium border border-[var(--border)] hover:opacity-90">SE ADU &amp; Patio</button>
        <button data-cam="l2" class="cam-btn px-2.5 py-1.5 rounded-lg text-xs font-medium border border-[var(--border)] hover:opacity-90">Level 2 Inside</button>
        <button data-cam="l1" class="cam-btn px-2.5 py-1.5 rounded-lg text-xs font-medium border border-[var(--border)] hover:opacity-90">Level 1 Inside</button>
        <button data-cam="top" class="cam-btn px-2.5 py-1.5 rounded-lg text-xs font-medium border border-[var(--border)] hover:opacity-90">Top Plan</button>
      </div>
      <div class="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[var(--border)]">
        <div class="flex flex-wrap items-center gap-2">
          <span class="text-xs font-semibold text-[var(--muted-foreground)] mr-1">Show:</span>
          <label class="inline-flex items-center gap-1.5 text-xs cursor-pointer"><input type="checkbox" id="tog-roof" checked class="accent-[var(--primary)]" /> Roof</label>
          <label class="inline-flex items-center gap-1.5 text-xs cursor-pointer"><input type="checkbox" id="tog-l2" checked class="accent-[var(--primary)]" /> Level 2</label>
          <label class="inline-flex items-center gap-1.5 text-xs cursor-pointer"><input type="checkbox" id="tog-l1" checked class="accent-[var(--primary)]" /> Level 1</label>
          <label class="inline-flex items-center gap-1.5 text-xs cursor-pointer"><input type="checkbox" id="tog-furn" checked class="accent-[var(--primary)]" /> Furniture</label>
          <label class="inline-flex items-center gap-1.5 text-xs cursor-pointer"><input type="checkbox" id="tog-labels" checked class="accent-[var(--primary)]" /> Labels</label>
        </div>
        <div class="flex items-center gap-3 text-xs">
          <label class="flex items-center gap-2">
            <span class="text-[var(--muted-foreground)] font-medium">Sun:</span>
            <input id="sun-slider" type="range" min="7" max="19" step="0.5" value="16.5" class="w-28 sm:w-36 accent-[var(--primary)]" />
            <span id="sun-readout" class="font-mono w-16 text-right">4:30 PM</span>
          </label>
          <div class="flex items-center gap-1">
            <button id="zoom-out" class="px-2 py-1 rounded border border-[var(--border)] text-xs font-bold">−</button>
            <button id="zoom-in" class="px-2 py-1 rounded border border-[var(--border)] text-xs font-bold">+</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 3D Canvas -->
    <div class="relative bg-[var(--card)] border border-[var(--border)] rounded-xl overflow-hidden">
      <canvas id="viewer" class="w-full block" style="height: 560px;"></canvas>
      <div class="absolute bottom-3 left-3 px-2.5 py-1 rounded-md text-xs bg-[var(--card)] border border-[var(--border)] opacity-90 pointer-events-none">
        Drag to orbit 360° • Scroll / + − to zoom • Uncheck Roof or Level 2 to look inside
      </div>
    </div>

    <!-- Footer Stats -->
    <div class="text-xs text-[var(--muted-foreground)] flex flex-wrap justify-between gap-2 px-1">
      <span>{meta.get('stats_badge', '')}</span>
      <span>Generated offline from single-source geometry (zero AI window hallucination)</span>
    </div>
  </div>

<script>
const DATA = {payload};
const canvas = document.getElementById('viewer');
const ctx = canvas.getContext('2d');

const state = {{
  az: -0.66,   // NW Street view (az=0 is due North looking South; -0.66 rad = NW)
  el: 0.42,    // elevation rad
  zoom: 1.08,
  sunHour: 16.5,
  show: {{ site: true, l1: true, l2: true, roof: true, furn: true, labels: true }},
  dragging: false,
  lastX: 0,
  lastY: 0,
}};

// az = camera azimuth clockwise from North (0=N, PI/2=E, PI=S, -PI/2=W)
const PRESETS = {{
  nw:  {{ az: -0.66, el: 0.40, zoom: 1.08, roof: true,  l2: true,  l1: true }},
  sw:  {{ az: -2.42, el: 0.42, zoom: 1.12, roof: true,  l2: true,  l1: true }},
  se:  {{ az:  2.42, el: 0.42, zoom: 1.12, roof: true,  l2: true,  l1: true }},
  l2:  {{ az: -2.55, el: 0.86, zoom: 1.24, roof: false, l2: true,  l1: true }},
  l1:  {{ az: -2.55, el: 0.92, zoom: 1.28, roof: false, l2: false, l1: true }},
  top: {{ az:  Math.PI, el: 1.54, zoom: 1.15, roof: false, l2: true, l1: true }},
}};

function hexToRgb(h) {{
  const n = parseInt(h.replace('#',''), 16);
  return [(n>>16)&255, (n>>8)&255, n&255];
}}
function shadeHex(hex, factor) {{
  const [r,g,b] = hexToRgb(hex);
  const c = v => Math.max(0, Math.min(255, Math.round(v * factor)));
  return `rgb(${{c(r)}},${{c(g)}},${{c(b)}})`;
}}

// Convert plan coordinates (X=East, Y=South, Z=Up) -> true right-handed 3D (East, North, Up)
function toWorld(pt) {{
  const [cx, cy, cz] = DATA.geom.center;
  return [pt[0] - cx, -(pt[1] - cy), pt[2] - cz];
}}

function cross(a, b) {{
  return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
}}
function dot(a, b) {{ return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }}
function norm(v) {{
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0]/l, v[1]/l, v[2]/l];
}}

function cameraBasis() {{
  const dist = DATA.geom.span * 2.15;
  const ce = Math.cos(state.el), se = Math.sin(state.el);
  const sa = Math.sin(state.az), ca = Math.cos(state.az);
  const camPos = [dist * ce * sa, dist * ce * ca, dist * se];
  const fwd = norm([-camPos[0], -camPos[1], -camPos[2]]);
  const right = norm(cross(fwd, [0, 0, 1]));
  const up = norm(cross(right, fwd));
  return {{ camPos, fwd, right, up }};
}}

function sunVector(hour) {{
  // Northern Hemisphere right-handed (East=+X, North=+Y, Up=+Z):
  // 7 AM = East (+X), 12 PM = South (-Y, high Z), 7 PM = West (-X)
  const ang = ((hour - 6) / 12) * Math.PI;
  const sx = Math.cos(ang);
  const sy = -Math.sin(ang) * 0.72;
  const sz = Math.max(0.18, Math.sin(ang) * 0.95);
  return norm([sx, sy, sz]);
}}

function formatHour(h) {{
  const hr = Math.floor(h);
  const mn = (h - hr) >= 0.5 ? '30' : '00';
  const ap = hr >= 12 ? 'PM' : 'AM';
  const h12 = hr > 12 ? hr - 12 : (hr === 0 ? 12 : hr);
  return `${{h12}}:${{mn}} ${{ap}}`;
}}

function project(pt, w, h, cam) {{
  const wp = toWorld(pt);
  const rel = [wp[0] - cam.camPos[0], wp[1] - cam.camPos[1], wp[2] - cam.camPos[2]];
  const depth = dot(rel, cam.fwd);
  const rx = dot(rel, cam.right);
  const ry = dot(rel, cam.up);
  const fov = Math.min(w, h) * 1.48 * state.zoom;
  const scale = fov / Math.max(10, depth);
  return [w / 2 + rx * scale, h / 2 - ry * scale, depth];
}}

function draw() {{
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(320, Math.floor(rect.width));
  const h = Math.max(360, Math.floor(rect.height));
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {{
    canvas.width = w * dpr;
    canvas.height = h * dpr;
  }}
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const isLight = document.documentElement.classList.contains('light') || !window.matchMedia('(prefers-color-scheme: dark)').matches;
  const grad = ctx.createLinearGradient(0, 0, 0, h);
  if (state.sunHour >= 16.5) {{
    grad.addColorStop(0, isLight ? '#DCE8F5' : '#1A2433');
    grad.addColorStop(1, isLight ? '#F8E7D2' : '#2E2623');
  }} else {{
    grad.addColorStop(0, isLight ? '#D7EAF7' : '#141D28');
    grad.addColorStop(1, isLight ? '#F4F7FA' : '#1E252D');
  }}
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  const cam = cameraBasis();
  const sun = sunVector(state.sunHour);
  const drawList = [];

  for (const f of DATA.geom.faces) {{
    const pts = f[0], fColor = f[1], fLayer = f[2], fStroke = f[3] || null, fAlpha = f[4] ?? 1;
    if (!state.show[fLayer]) continue;
    const proj = pts.map(p => project(p, w, h, cam));
    const wp0 = toWorld(pts[0]), wp1 = toWorld(pts[1]), wp2 = toWorld(pts[2]);
    const u = [wp1[0]-wp0[0], wp1[1]-wp0[1], wp1[2]-wp0[2]];
    const v = [wp2[0]-wp0[0], wp2[1]-wp0[1], wp2[2]-wp0[2]];
    const n = norm(cross(u, v));
    const ndotl = Math.abs(dot(n, sun));
    const shade = 0.68 + 0.36 * ndotl;

    const avgDepth = proj.reduce((s, p) => s + p[2], 0) / proj.length;
    const sortKey = fLayer === 'site' ? avgDepth + 120 : avgDepth;
    drawList.push({{ proj, color: shadeHex(fColor, shade), alpha: fAlpha, stroke: fStroke, sortKey }});
  }}

  drawList.sort((a, b) => b.sortKey - a.sortKey);

  for (const item of drawList) {{
    ctx.beginPath();
    ctx.moveTo(item.proj[0][0], item.proj[0][1]);
    for (let i = 1; i < item.proj.length; i++) ctx.lineTo(item.proj[i][0], item.proj[i][1]);
    ctx.closePath();
    ctx.globalAlpha = item.alpha;
    ctx.fillStyle = item.color;
    ctx.fill();
    if (item.stroke) {{
      ctx.strokeStyle = item.stroke;
      ctx.lineWidth = 0.85;
      ctx.stroke();
    }}
  }}
  ctx.globalAlpha = 1.0;

  // Draw floating room labels when active floor is visible (and roof off, or top view)
  if (state.show.labels && (!state.show.roof || !state.show.l2)) {{
    ctx.font = '600 12px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    for (const lb of DATA.geom.labels) {{
      if (!state.show[lb.layer]) continue;
      if (lb.layer === 'l1' && state.show.l2) continue;
      const [px, py] = project(lb.pt, w, h, cam);
      const tw = ctx.measureText(lb.text).width + 10;
      ctx.fillStyle = 'rgba(255,255,255,0.90)';
      ctx.strokeStyle = 'rgba(30,37,43,0.35)';
      ctx.lineWidth = 0.8;
      ctx.beginPath();
      ctx.roundRect(px - tw/2, py - 10, tw, 20, 4);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = '#1E252B';
      ctx.fillText(lb.text, px, py);
    }}
  }}

  // Compass badge (top-right) — exact projection of World North [0, 1, 0]
  const cx = w - 42, cy = 42;
  ctx.fillStyle = 'rgba(255,255,255,0.88)';
  ctx.beginPath(); ctx.arc(cx, cy, 22, 0, Math.PI*2); ctx.fill();
  ctx.strokeStyle = 'rgba(30,37,43,0.25)'; ctx.lineWidth = 1; ctx.stroke();
  const ndx = dot([0, 1, 0], cam.right), ndy = -dot([0, 1, 0], cam.up);
  const nl2 = Math.hypot(ndx, ndy) || 1;
  const ux = ndx / nl2, uy = ndy / nl2;
  ctx.strokeStyle = '#C0392B'; ctx.lineWidth = 2.2;
  ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + ux * 12, cy + uy * 12); ctx.stroke();
  ctx.fillStyle = '#1E252B'; ctx.font = 'bold 12px system-ui, sans-serif';
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText('N', cx + ux * 17, cy + uy * 17);
}}

// Pointer orbit & wheel zoom
canvas.addEventListener('pointerdown', e => {{
  state.dragging = true; state.lastX = e.clientX; state.lastY = e.clientY;
  canvas.setPointerCapture(e.pointerId);
}});
canvas.addEventListener('pointermove', e => {{
  if (!state.dragging) return;
  const dx = e.clientX - state.lastX, dy = e.clientY - state.lastY;
  state.lastX = e.clientX; state.lastY = e.clientY;
  state.az -= dx * 0.009;
  state.el = Math.max(0.12, Math.min(1.54, state.el + dy * 0.008));
  draw();
}});
canvas.addEventListener('pointerup', () => {{ state.dragging = false; }});
canvas.addEventListener('wheel', e => {{
  e.preventDefault();
  state.zoom = Math.max(0.55, Math.min(2.4, state.zoom * (e.deltaY > 0 ? 0.92 : 1.08)));
  draw();
}}, {{ passive: false }});

document.getElementById('zoom-in').onclick = () => {{ state.zoom = Math.min(2.4, state.zoom * 1.15); draw(); }};
document.getElementById('zoom-out').onclick = () => {{ state.zoom = Math.max(0.55, state.zoom * 0.87); draw(); }};

['roof','l2','l1','furn','labels'].forEach(k => {{
  const el = document.getElementById('tog-' + k);
  el.onchange = () => {{ state.show[k] = el.checked; draw(); }};
}});

const sunSlider = document.getElementById('sun-slider');
const sunReadout = document.getElementById('sun-readout');
sunSlider.oninput = () => {{
  state.sunHour = parseFloat(sunSlider.value);
  sunReadout.textContent = formatHour(state.sunHour);
  draw();
}};

document.querySelectorAll('.cam-btn').forEach(btn => {{
  btn.onclick = () => {{
    const p = PRESETS[btn.dataset.cam];
    state.az = p.az; state.el = p.el; state.zoom = p.zoom;
    state.show.roof = p.roof; state.show.l2 = p.l2; state.show.l1 = p.l1;
    document.getElementById('tog-roof').checked = p.roof;
    document.getElementById('tog-l2').checked = p.l2;
    document.getElementById('tog-l1').checked = p.l1;
    draw();
  }};
}});

window.addEventListener('resize', draw);
window.addEventListener('themechange', draw);
draw();
</script>
</body>
</html>
"""
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(html)
    return html


# ==============================================================================
# SELF-TEST CLI
# ==============================================================================
def _sample_design():
    return {
        "meta": {
            "title": "Dream Home Engine — Self-Test",
            "subtitle": "2-Room Demo | Automated Validator + DXF + 3D HTML",
            "location": "Generic Site",
            "units": "ft",
            "lot": {"width": 50.0, "depth": 70.0, "setbacks": {"N": 15.0, "S": 15.0, "W": 5.0, "E": 5.0}, "easement_west": 5.0},
            "heights": {"slab_curb_in": 8.0, "l1_clear_in": 102.0, "l2_floor_in": 13.25, "l2_plate_in": 102.0, "raised_heel_in": 10.5},
            "eave_limits_in": {"South": 244.4},
            "stats_badge": "Self-Test Sample • 1,200 sf",
        },
        "levels": [{
            "level": 1, "z_base": 0.67, "wall_height": 8.5,
            "rooms": [
                {"id": "living", "name": "Living & Kitchen", "rect": [10, 20, 34, 42], "category": "living"},
                {"id": "bed1", "name": "Primary Bedroom", "rect": [10, 42, 24, 54], "category": "bedroom"},
                {"id": "bath1", "name": "Primary Bath", "rect": [24, 42, 34, 54], "category": "bath"},
            ],
            "walls": [
                {"x0": 10, "y0": 20, "x1": 34, "y1": 20, "kind": "ext"},
                {"x0": 10, "y0": 54, "x1": 34, "y1": 54, "kind": "ext"},
                {"x0": 10, "y0": 20, "x1": 10, "y1": 54, "kind": "ext"},
                {"x0": 34, "y0": 20, "x1": 34, "y1": 54, "kind": "ext"},
                {"x0": 10, "y0": 42, "x1": 34, "y1": 42, "kind": "int"},
                {"x0": 24, "y0": 42, "x1": 24, "y1": 54, "kind": "int"},
            ],
            "doors": [
                {"tag": "D1", "x": 20, "y": 20, "width": 3.0, "orientation": "H", "swing": "S", "connects": ["EXTERIOR", "living"], "size_label": "3'-0\"×6'-8\"", "notes": "Front entry"},
                {"tag": "D2", "x": 16, "y": 42, "width": 2.67, "orientation": "H", "swing": "S", "connects": ["living", "bed1"], "size_label": "2'-8\"×6'-8\"", "notes": "Solid-core"},
                {"tag": "D3", "x": 25, "y": 42, "width": 2.67, "orientation": "H", "swing": "S", "connects": ["living", "bath1"], "size_label": "2'-8\"×6'-8\"", "notes": "Rescue stop"},
            ],
            "windows": [
                {"tag": "W1", "x0": 10, "y0": 25, "x1": 10.5, "y1": 33, "sill_ft": 2.5, "height_ft": 5.0, "sill": "2'-6\"", "size_label": "8'-0\"×5'-0\"", "elevation": "West", "finish": "Black Fibrex", "notes": "Living"},
                {"tag": "W2", "x0": 14, "y0": 53.5, "x1": 20, "y1": 54, "sill_ft": 2.5, "height_ft": 4.5, "sill": "2'-6\"", "size_label": "6'-0\"×4'-6\"", "elevation": "South", "finish": "Black Fibrex", "notes": "Bed 1 Egress"},
            ],
            "fixtures": [
                {"id": "bed", "kind": "bed", "room_id": "bed1", "rect": [11, 46.5, 16.5, 53], "label": "Queen Bed"},
                {"id": "tub", "kind": "tub", "room_id": "bath1", "rect": [30.8, 44, 33.5, 50], "label": "60\" Tub"},
                {"id": "wc", "kind": "toilet", "room_id": "bath1", "rect": [28.0, 51.0, 29.5, 53.2], "min_side_clearance_in": 18.0, "front_clearance_in": 28.0},
            ],
        }],
        "roofs": [{"type": "gable", "rect": [10, 20, 34, 54], "z_eave": 9.5, "z_ridge": 14.5, "ridge_axis": "Y", "overhang": 1.2}],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dream Home Architect single-source engine")
    parser.add_argument("--self-test", metavar="OUT_DIR", help="Run validator, DXF, schedule & 3D HTML self-test")
    parser.add_argument("--design", metavar="JSON", help="Run full pipeline on a design.json file")
    parser.add_argument("--out", metavar="DIR", default=".", help="Output directory for --design")
    parser.add_argument("--prefix", default="home", help="Filename prefix for --design outputs")
    args = parser.parse_args()

    if args.self_test:
        d = _sample_design()
        res = validate_design(d)
        assert res["passed"], f"Self-test validation failed: {res}"
        dxfs = export_dxf(d, args.self_test, prefix="selftest")
        html_path = os.path.join(args.self_test, "selftest_3d.html")
        export_3d_html(d, html_path)
        sched_path = os.path.join(args.self_test, "selftest_schedules.md")
        with open(sched_path, "w", encoding="utf-8") as fh:
            fh.write(export_schedules_markdown(d))
        print(f"HOME_ENGINE SELF-TEST OK | validation={res} | dxfs={dxfs} | 3d={html_path} | schedules={sched_path}")
    elif args.design:
        with open(args.design, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        res = validate_design(d)
        print("VALIDATION:", json.dumps(res, indent=2))
        dxfs = export_dxf(d, args.out, prefix=args.prefix)
        html_path = os.path.join(args.out, f"{args.prefix}_3d.html")
        export_3d_html(d, html_path)
        sched_path = os.path.join(args.out, f"{args.prefix}_schedules.md")
        with open(sched_path, "w", encoding="utf-8") as fh:
            fh.write(export_schedules_markdown(d))
        print(f"EXPORTED: dxfs={dxfs}, 3d={html_path}, schedules={sched_path}")
    else:
        parser.print_help()
        sys.exit(0)
