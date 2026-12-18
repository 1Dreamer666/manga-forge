# -*- coding: utf-8 -*-
"""Page layout templates and geometry for manga pages (right-to-left reading).

All templates are defined as horizontal tiers with column widths listed
left-to-right; panels are assigned in right-to-left reading order.
"""
from __future__ import annotations

from dataclasses import dataclass, field

PAGE_W = 1400
PAGE_H = 2000
MARGIN_X = 46
MARGIN_TOP = 44
MARGIN_BOTTOM = 54
GUTTER_X = 22     # between side-by-side panels (narrow)
GUTTER_Y = 42     # between tiers (wide)


@dataclass
class PanelBox:
    x: float
    y: float
    w: float
    h: float
    poly: list[tuple[float, float]] | None = None
    bleed: bool = False
    tier: int = 0
    index: int = 0

    @property
    def aspect(self) -> float:
        return self.w / self.h

    def to_dict(self) -> dict:
        return {"x": round(self.x, 1), "y": round(self.y, 1), "w": round(self.w, 1),
                "h": round(self.h, 1), "poly": self.poly, "bleed": self.bleed,
                "tier": self.tier, "index": self.index}


# Template definitions: tiers = list of {h: relative height, cols: [relative widths left->right]}
TEMPLATES: dict[str, dict] = {
    "splash": {"tiers": [{"h": 1.0, "cols": [1.0]}], "bleed": True},

    "t2_h": {"tiers": [{"h": 0.5, "cols": [1.0]}, {"h": 0.5, "cols": [1.0]}]},
    "t2_v": {"tiers": [{"h": 1.0, "cols": [0.48, 0.52]}]},
    "t2_big_top": {"tiers": [{"h": 0.62, "cols": [1.0]}, {"h": 0.38, "cols": [1.0]}]},
    "t2_big_bot": {"tiers": [{"h": 0.36, "cols": [1.0]}, {"h": 0.64, "cols": [1.0]}]},

    "t3_big_top": {"tiers": [{"h": 0.54, "cols": [1.0]}, {"h": 0.46, "cols": [0.46, 0.54]}]},
    "t3_big_bot": {"tiers": [{"h": 0.42, "cols": [0.54, 0.46]}, {"h": 0.58, "cols": [1.0]}]},
    "t3_rows": {"tiers": [{"h": 0.28, "cols": [1.0]}, {"h": 0.40, "cols": [1.0]}, {"h": 0.32, "cols": [1.0]}]},
    "t3_v": {"tiers": [{"h": 1.0, "cols": [0.30, 0.36, 0.34]}]},
    "t3_mid": {"tiers": [{"h": 0.26, "cols": [1.0]}, {"h": 0.46, "cols": [1.0]}, {"h": 0.28, "cols": [1.0]}]},

    "t4_grid": {"tiers": [{"h": 0.5, "cols": [0.46, 0.54]}, {"h": 0.5, "cols": [0.56, 0.44]}]},
    "t4_1_2_1": {"tiers": [{"h": 0.32, "cols": [1.0]}, {"h": 0.38, "cols": [0.46, 0.54]}, {"h": 0.30, "cols": [1.0]}]},
    "t4_2_1_1": {"tiers": [{"h": 0.30, "cols": [0.46, 0.54]}, {"h": 0.40, "cols": [1.0]}, {"h": 0.30, "cols": [1.0]}]},
    "t4_1_1_2": {"tiers": [{"h": 0.28, "cols": [1.0]}, {"h": 0.36, "cols": [1.0]}, {"h": 0.36, "cols": [0.54, 0.46]}]},
    "t4_tall_right": {"tiers": [{"h": 0.36, "cols": [0.42, 0.58]}, {"h": 0.64, "cols": [1.0]}]},
    "t4_3_1": {"tiers": [{"h": 0.60, "cols": [1.0]}, {"h": 0.40, "cols": [0.30, 0.36, 0.34]}]},
    "t4_1_3": {"tiers": [{"h": 0.34, "cols": [1.0]}, {"h": 0.66, "cols": [0.36, 0.34, 0.30]}]},

    "t5_classic": {"tiers": [{"h": 0.26, "cols": [0.46, 0.54]}, {"h": 0.30, "cols": [0.56, 0.44]}, {"h": 0.44, "cols": [1.0]}]},
    "t5_1_2_2": {"tiers": [{"h": 0.36, "cols": [1.0]}, {"h": 0.30, "cols": [0.46, 0.54]}, {"h": 0.34, "cols": [0.56, 0.44]}]},
    "t5_2_1_2": {"tiers": [{"h": 0.27, "cols": [0.54, 0.46]}, {"h": 0.40, "cols": [1.0]}, {"h": 0.33, "cols": [0.46, 0.54]}]},
    "t5_2_2_1": {"tiers": [{"h": 0.27, "cols": [0.44, 0.56]}, {"h": 0.30, "cols": [0.56, 0.44]}, {"h": 0.43, "cols": [1.0]}]},
    "t5_1_3_1": {"tiers": [{"h": 0.28, "cols": [1.0]}, {"h": 0.42, "cols": [0.32, 0.36, 0.32]}, {"h": 0.30, "cols": [1.0]}]},
    "t5_3_2": {"tiers": [{"h": 0.50, "cols": [0.32, 0.34, 0.34]}, {"h": 0.50, "cols": [0.46, 0.54]}]},
    "t5_2_3": {"tiers": [{"h": 0.46, "cols": [0.46, 0.54]}, {"h": 0.54, "cols": [0.34, 0.32, 0.34]}]},

    "t6_2_2_2": {"tiers": [{"h": 0.33, "cols": [0.46, 0.54]}, {"h": 0.33, "cols": [0.56, 0.44]}, {"h": 0.34, "cols": [0.46, 0.54]}]},
    "t6_3_3": {"tiers": [{"h": 0.5, "cols": [0.32, 0.34, 0.34]}, {"h": 0.5, "cols": [0.34, 0.32, 0.34]}]},
    "t6_1_2_1_2": {"tiers": [{"h": 0.25, "cols": [1.0]}, {"h": 0.25, "cols": [0.52, 0.48]}, {"h": 0.22, "cols": [1.0]}, {"h": 0.28, "cols": [0.46, 0.54]}]},
    "t6_2_1_3": {"tiers": [{"h": 0.28, "cols": [0.46, 0.54]}, {"h": 0.38, "cols": [1.0]}, {"h": 0.34, "cols": [0.34, 0.32, 0.34]}]},
    "t6_3_1_2": {"tiers": [{"h": 0.28, "cols": [0.34, 0.32, 0.34]}, {"h": 0.40, "cols": [1.0]}, {"h": 0.32, "cols": [0.54, 0.46]}]},

    "t7_2_2_2_1": {"tiers": [{"h": 0.23, "cols": [0.46, 0.54]}, {"h": 0.23, "cols": [0.56, 0.44]}, {"h": 0.23, "cols": [0.46, 0.54]}, {"h": 0.31, "cols": [1.0]}]},
    "t7_3_2_2": {"tiers": [{"h": 0.32, "cols": [0.34, 0.32, 0.34]}, {"h": 0.34, "cols": [0.46, 0.54]}, {"h": 0.34, "cols": [0.56, 0.44]}]},
}

# Slanted / special templates (explicit geometry in content-normalised coordinates, reading order)
SPECIAL_TEMPLATES: dict[str, dict] = {
    "t4_slant": {
        "panels": [
            {"tier": 0, "poly": [(0.42, 0.0), (1.0, 0.0), (1.0, 1.0), (0.56, 1.0)]},   # top-right (diagonal left edge)
            {"tier": 0, "poly": [(0.0, 0.0), (0.42, 0.0), (0.56, 1.0), (0.0, 1.0)]},   # top-left
            {"tier": 1, "poly": [(0.54, 0.0), (1.0, 0.0), (1.0, 1.0), (0.54, 1.0)]},   # bottom-right
            {"tier": 1, "poly": [(0.0, 0.0), (0.46, 0.0), (0.46, 1.0), (0.0, 1.0)]},   # bottom-left
        ],
        "tier_heights": [0.48, 0.52],
    },
    "t3_slant_big": {
        "panels": [
            {"tier": 0, "full": True},
            {"tier": 1, "poly": [(0.52, 0.0), (1.0, 0.0), (1.0, 1.0), (0.58, 1.0)]},
            {"tier": 1, "poly": [(0.0, 0.0), (0.42, 0.0), (0.48, 1.0), (0.0, 1.0)]},
        ],
        "tier_heights": [0.56, 0.44],
    },
    "t5_slant_mid": {
        "panels": [
            {"tier": 0, "full": True},
            {"tier": 1, "poly": [(0.50, 0.0), (1.0, 0.0), (1.0, 1.0), (0.56, 1.0)]},
            {"tier": 1, "poly": [(0.0, 0.0), (0.40, 0.0), (0.46, 1.0), (0.0, 1.0)]},
            {"tier": 2, "poly": [(0.54, 0.0), (1.0, 0.0), (1.0, 1.0), (0.54, 1.0)]},
            {"tier": 2, "poly": [(0.0, 0.0), (0.46, 0.0), (0.46, 1.0), (0.0, 1.0)]},
        ],
        "tier_heights": [0.34, 0.34, 0.32],
    },
}


# ---------------------------------------------------------------------------
# V10 page-space templates (coordinates relative to the WHOLE page, 0..1).
# Reading order (right-to-left, top-to-bottom) = list order.
# "bleed": True means the panel extends to the page edge and gets no frame.
# ---------------------------------------------------------------------------
PAGE_TEMPLATES: dict[str, dict] = {
    "t1_splash_full": {
        "panels": [{"poly": [(0, 0), (1, 0), (1, 1), (0, 1)], "bleed": True}],
    },
    "t2_diag_bleed": {
        "panels": [
            {"poly": [(0, 0), (1, 0), (1, 0.565), (0, 0.505)], "bleed": True},
            {"poly": [(0, 0.521), (1, 0.581), (1, 1), (0, 1)], "bleed": True},
        ],
    },
    "t3_silent_bleed": {
        "panels": [
            {"poly": [(0, 0), (1, 0), (1, 0.705), (0, 0.705)], "bleed": True},
            {"poly": [(0.507, 0.721), (1, 0.721), (1, 1), (0.507, 1)], "bleed": True},
            {"poly": [(0, 0.721), (0.491, 0.721), (0.491, 1), (0, 1)], "bleed": True},
        ],
    },
    "t3_band_bleed": {
        "panels": [
            {"poly": [(0, 0), (1, 0), (1, 0.30), (0, 0.345)], "bleed": True},
            {"poly": [(0.497, 0.338), (1, 0.361), (1, 1), (0.535, 1)], "bleed": True},
            {"poly": [(0, 0.316), (0.481, 0.338), (0.519, 1), (0, 1)], "bleed": True},
        ],
    },
    "t4_bleed_hero": {
        "panels": [
            {"poly": [(0, 0), (1, 0), (1, 0.555), (0, 0.52)], "bleed": True},
            {"poly": [(0.674, 0.531), (1, 0.571), (1, 1), (0.686, 1)], "bleed": True},
            {"poly": [(0.336, 0.542), (0.658, 0.527), (0.670, 1), (0.348, 1)], "bleed": True},
            {"poly": [(0, 0.536), (0.32, 0.536), (0.332, 1), (0, 1)], "bleed": True},
        ],
    },
    "t4_slant_2x2": {
        "panels": [
            {"poly": [(0.472, 0.028), (0.972, 0.028), (0.972, 0.47), (0.52, 0.47)]},
            {"poly": [(0.028, 0.028), (0.456, 0.028), (0.504, 0.47), (0.028, 0.47)]},
            {"poly": [(0.50, 0.506), (0.972, 0.506), (0.972, 0.968), (0.456, 0.968)]},
            {"poly": [(0.028, 0.506), (0.484, 0.506), (0.44, 0.968), (0.028, 0.968)]},
        ],
    },
    "t4_slant_bleed": {
        "panels": [
            {"poly": [(0.472, 0.0), (1, 0.0), (1, 0.478), (0.52, 0.478)], "bleed": True},
            {"poly": [(0, 0.0), (0.456, 0.0), (0.504, 0.478), (0, 0.478)], "bleed": True},
            {"poly": [(0.50, 0.496), (1, 0.496), (1, 1), (0.456, 1)], "bleed": True},
            {"poly": [(0, 0.496), (0.484, 0.496), (0.44, 1), (0, 1)], "bleed": True},
        ],
    },
    "t4_big_right_3": {
        "panels": [
            {"poly": [(0.455, 0), (1, 0), (1, 1), (0.455, 1)], "bleed": True},
            {"poly": [(0, 0), (0.439, 0), (0.439, 0.315), (0, 0.315)]},
            {"poly": [(0, 0.332), (0.439, 0.332), (0.439, 0.65), (0, 0.65)]},
            {"poly": [(0, 0.667), (0.439, 0.667), (0.439, 1), (0, 1)]},
        ],
    },
    "t4_big_left_3": {
        "panels": [
            {"poly": [(0.561, 0), (1, 0), (1, 0.315), (0.561, 0.315)]},
            {"poly": [(0.561, 0.332), (1, 0.332), (1, 0.65), (0.561, 0.65)]},
            {"poly": [(0.561, 0.667), (1, 0.667), (1, 1), (0.561, 1)]},
            {"poly": [(0, 0), (0.545, 0), (0.545, 1), (0, 1)], "bleed": True},
        ],
    },
    "t5_bleed_action": {
        "panels": [
            {"poly": [(0, 0), (1, 0), (1, 0.315), (0, 0.27)], "bleed": True},
            {"poly": [(0.522, 0.3095), (1, 0.331), (1, 0.60), (0.522, 0.62)]},
            {"poly": [(0, 0.286), (0.506, 0.3088), (0.506, 0.5987), (0, 0.62)]},
            {"poly": [(0.522, 0.636), (1, 0.616), (1, 1), (0.522, 1)], "bleed": True},
            {"poly": [(0, 0.636), (0.506, 0.6147), (0.506, 1), (0, 1)], "bleed": True},
        ],
    },
    "t5_split_bleed": {
        "panels": [
            {"poly": [(0, 0), (1, 0), (1, 0.44), (0, 0.405)], "bleed": True},
            {"poly": [(0.507, 0.436), (1, 0.473), (1, 0.742), (0.507, 0.725)]},
            {"poly": [(0, 0.421), (0.491, 0.452), (0.491, 0.725), (0, 0.709)]},
            {"poly": [(0.507, 0.741), (1, 0.758), (1, 1), (0.507, 1)], "bleed": True},
            {"poly": [(0, 0.725), (0.491, 0.741), (0.491, 1), (0, 1)], "bleed": True},
        ],
    },
    "t5_big_right_4": {
        "panels": [
            {"poly": [(0.44, 0), (1, 0), (1, 1), (0.44, 1)], "bleed": True},
            {"poly": [(0, 0), (0.424, 0), (0.424, 0.232), (0, 0.232)]},
            {"poly": [(0, 0.248), (0.424, 0.248), (0.424, 0.494), (0, 0.494)]},
            {"poly": [(0, 0.51), (0.424, 0.51), (0.424, 0.754), (0, 0.754)]},
            {"poly": [(0, 0.77), (0.424, 0.77), (0.424, 1), (0, 1)]},
        ],
    },
    "t5_big_left_4": {
        "panels": [
            {"poly": [(0.576, 0), (1, 0), (1, 0.232), (0.576, 0.232)]},
            {"poly": [(0.576, 0.248), (1, 0.248), (1, 0.494), (0.576, 0.494)]},
            {"poly": [(0.576, 0.51), (1, 0.51), (1, 0.754), (0.576, 0.754)]},
            {"poly": [(0.576, 0.77), (1, 0.77), (1, 1), (0.576, 1)]},
            {"poly": [(0, 0), (0.56, 0), (0.56, 1), (0, 1)], "bleed": True},
        ],
    },
    "t5_fan_bleed": {
        "panels": [
            {"poly": [(0, 0), (1, 0), (1, 0.30), (0, 0.30)], "bleed": True},
            {"poly": [(0.675, 0.316), (1, 0.316), (0.975, 0.70), (0.648, 0.70)]},
            {"poly": [(0.344, 0.316), (0.659, 0.316), (0.632, 0.70), (0.317, 0.70)]},
            {"poly": [(0, 0.316), (0.328, 0.316), (0.301, 0.70), (0, 0.70)]},
            {"poly": [(0, 0.716), (1, 0.716), (1, 1), (0, 1)], "bleed": True},
        ],
    },
    "t6_slant_action": {
        "panels": [
            {"poly": [(0.675, 0.025), (0.975, 0.025), (0.948, 0.478), (0.652, 0.478)]},
            {"poly": [(0.348, 0.025), (0.659, 0.025), (0.636, 0.478), (0.325, 0.478)]},
            {"poly": [(0.025, 0.025), (0.332, 0.025), (0.309, 0.478), (0.025, 0.478)]},
            {"poly": [(0.648, 0.505), (0.948, 0.505), (0.975, 0.968), (0.672, 0.968)]},
            {"poly": [(0.321, 0.505), (0.632, 0.505), (0.656, 0.968), (0.344, 0.968)]},
            {"poly": [(0.025, 0.505), (0.305, 0.505), (0.328, 0.968), (0.025, 0.968)]},
        ],
    },
    "t6_bleed_2stage": {
        "panels": [
            {"poly": [(0, 0), (1, 0), (1, 0.28), (0, 0.28)], "bleed": True},
            {"poly": [(0.505, 0.296), (1, 0.296), (1, 0.60), (0.505, 0.60)]},
            {"poly": [(0, 0.296), (0.489, 0.296), (0.489, 0.60), (0, 0.60)]},
            {"poly": [(0.674, 0.616), (1, 0.616), (1, 1), (0.674, 1)], "bleed": True},
            {"poly": [(0.343, 0.616), (0.658, 0.616), (0.658, 1), (0.343, 1)], "bleed": True},
            {"poly": [(0, 0.616), (0.327, 0.616), (0.327, 1), (0, 1)], "bleed": True},
        ],
    },
}


def content_rect() -> tuple[float, float, float, float]:
    return (MARGIN_X, MARGIN_TOP, PAGE_W - 2 * MARGIN_X, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM)


def panel_count(layout: str) -> int:
    if layout == "yonkoma":
        return 8
    if layout in PAGE_TEMPLATES:
        return len(PAGE_TEMPLATES[layout]["panels"])
    if layout in SPECIAL_TEMPLATES:
        return len(SPECIAL_TEMPLATES[layout]["panels"])
    return sum(len(t["cols"]) for t in TEMPLATES[layout]["tiers"])


def compute_layout(layout: str, page_w: int = PAGE_W, page_h: int = PAGE_H) -> list[PanelBox]:
    """Return PanelBox list in right-to-left reading order."""
    cx, cy, cw, ch = MARGIN_X, MARGIN_TOP, page_w - 2 * MARGIN_X, page_h - MARGIN_TOP - MARGIN_BOTTOM
    if layout == "yonkoma":
        return _yonkoma_layout(page_w, page_h)
    if layout in PAGE_TEMPLATES:
        out: list[PanelBox] = []
        for i, p in enumerate(PAGE_TEMPLATES[layout]["panels"]):
            pts = [(float(px) * page_w, float(py) * page_h) for px, py in p["poly"]]
            xs = [pt[0] for pt in pts]
            ys = [pt[1] for pt in pts]
            out.append(PanelBox(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys),
                                poly=pts, bleed=bool(p.get("bleed", False)), tier=p.get("tier", i), index=i + 1))
        return out
    if layout in SPECIAL_TEMPLATES:
        spec = SPECIAL_TEMPLATES[layout]
        heights = spec["tier_heights"]
        total = ch - GUTTER_Y * (len(heights) - 1)
        tier_y = []
        y = cy
        for h in heights:
            tier_y.append((y, total * h))
            y += total * h + GUTTER_Y
        out: list[PanelBox] = []
        for i, p in enumerate(spec["panels"]):
            ty, th = tier_y[p["tier"]]
            if p.get("full"):
                out.append(PanelBox(cx, ty, cw, th, tier=p["tier"], index=i + 1))
                continue
            # polygon points are relative to the tier content rect
            poly = [(cx + px * cw, ty + py * th) for px, py in p["poly"]]
            xs = [pt[0] for pt in poly]
            ys = [pt[1] for pt in poly]
            out.append(PanelBox(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys),
                                poly=poly, tier=p["tier"], index=i + 1))
        return out
    if layout not in TEMPLATES:
        raise KeyError(f"unknown layout {layout}")
    spec = TEMPLATES[layout]
    tiers = spec["tiers"]
    total_h = ch - GUTTER_Y * (len(tiers) - 1)
    out = []
    y = cy
    for ti, tier in enumerate(tiers):
        th = total_h * tier["h"]
        widths = tier["cols"]
        total_w = cw - GUTTER_X * (len(widths) - 1)
        # left-to-right boxes, then reverse for RTL reading
        row = []
        x = cx
        for wf in widths:
            w = total_w * wf
            row.append((x, y, w, th))
            x += w + GUTTER_X
        for (px, py, pw, ph) in reversed(row):
            out.append(PanelBox(px, py, pw, ph, tier=ti, index=len(out) + 1))
        y += th + GUTTER_Y
    return out


def _yonkoma_layout(page_w: int = PAGE_W, page_h: int = PAGE_H) -> list[PanelBox]:
    mx, top, bottom = 44, 44, 50
    gap_strips = 40
    title_h = 68
    gap_y = 18
    strip_w = (page_w - 2 * mx - gap_strips) / 2
    strip_h = page_h - top - bottom - title_h
    panel_h = (strip_h - 3 * gap_y) / 4
    out: list[PanelBox] = []
    # right strip first (RTL), then left strip
    for si, sx in enumerate([page_w - mx - strip_w, mx]):
        y = top + title_h
        for pi in range(4):
            out.append(PanelBox(sx, y, strip_w, panel_h, tier=si, index=si * 4 + pi + 1))
            y += panel_h + gap_y
    return out


def yonkoma_header_boxes(page_w: int = PAGE_W) -> list[tuple[float, float, float, float]]:
    """Header rectangles [right_strip, left_strip] as (x, y, w, h)."""
    mx, top, gap_strips, title_h = 44, 44, 40, 68
    strip_w = (page_w - 2 * mx - gap_strips) / 2
    return [(page_w - mx - strip_w, top, strip_w, title_h - 8), (mx, top, strip_w, title_h - 8)]


def even_aspect(w: float, h: float) -> tuple[int, int]:
    """Round a panel aspect to generation-friendly multiples of 32."""
    a = w / h
    area = 1000 * 1000  # ~1 MP default
    gw = (area * a) ** 0.5
    gh = area / gw
    gw = max(640, min(1536, round(gw / 32) * 32))
    gh = max(640, min(1536, round(gh / 32) * 32))
    return int(gw), int(gh)
