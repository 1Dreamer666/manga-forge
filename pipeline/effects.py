# -*- coding: utf-8 -*-
"""Procedural manga effects (focus lines, speed lines, flash, glow, vignette).

All effects are drawn on a full-page RGBA layer and clipped by the panel mask
(rect or polygon), then alpha-composited over the page. Fully procedural, no AI.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw

from .layout import PAGE_H, PAGE_W, PanelBox


def _panel_mask(pb: PanelBox, size: tuple[int, int]) -> np.ndarray:
    w, h = size
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    if pb.poly:
        d.polygon([(float(x), float(y)) for x, y in pb.poly], fill=255)
    else:
        d.rectangle((pb.x, pb.y, pb.x + pb.w, pb.y + pb.h), fill=255)
    return np.asarray(m, dtype=np.float32) / 255.0


def _composite(page: Image.Image, layer: Image.Image, mask: np.ndarray) -> Image.Image:
    base = np.asarray(page.convert("RGB"), dtype=np.float32)
    lay = np.asarray(layer, dtype=np.float32)
    a = (lay[..., 3:4] / 255.0) * mask[..., None]
    out = base * (1.0 - a) + lay[..., :3] * a
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def _parse_color(c, default=(0, 0, 0)):
    if c is None:
        return default
    if isinstance(c, str):
        c = c.strip().lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


def _effect_focus_lines(pb: PanelBox, size: tuple[int, int], eff: dict) -> Image.Image:
    w, h = size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = random.Random(int(eff.get("seed", 17)))
    x0, y0 = pb.x, pb.y
    cx = x0 + float(eff.get("cx", 0.5)) * pb.w
    cy = y0 + float(eff.get("cy", 0.5)) * pb.h
    diag = math.hypot(pb.w, pb.h)
    inner = float(eff.get("inner", 0.40)) * min(pb.w, pb.h)
    count = int(eff.get("count", 64))
    color = _parse_color(eff.get("color"), (0, 0, 0))
    alpha = int(255 * float(eff.get("alpha", 0.9)))
    wmin, wmax = eff.get("width", [3, 14])
    for i in range(count):
        ang = rng.uniform(0, 2 * math.pi)
        r_in = inner * rng.uniform(0.78, 1.25)
        r_out = diag * 1.2
        wbase = rng.uniform(wmin, wmax)
        # pointed wedge: wide at the outside, needle at the inside
        ax, ay = cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in
        bx, by = cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out
        px, py = -math.sin(ang), math.cos(ang)
        d.polygon([(ax, ay), (bx + px * wbase, by + py * wbase), (bx - px * wbase, by - py * wbase)],
                  fill=(*color, alpha))
    return layer


def _effect_speed_lines(pb: PanelBox, size: tuple[int, int], eff: dict) -> Image.Image:
    w, h = size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = random.Random(int(eff.get("seed", 31)))
    ang = math.radians(float(eff.get("angle", 18)))
    color = _parse_color(eff.get("color"), (0, 0, 0))
    alpha = int(255 * float(eff.get("alpha", 0.9)))
    n = int(eff.get("count", 46))
    wmin, wmax = eff.get("width", [1.5, 6])
    cx, cy = pb.x + pb.w / 2, pb.y + pb.h / 2
    diag = math.hypot(pb.w, pb.h)
    ux, uy = math.cos(ang), math.sin(ang)
    nx, ny = -uy, ux
    for i in range(n):
        off = rng.uniform(-diag / 2, diag / 2)
        # random segment length; some lines nearly cross the whole panel
        t0 = rng.uniform(-diag / 2, diag / 6)
        t1 = t0 + rng.uniform(diag * 0.25, diag * 0.95)
        p0 = (cx + nx * off + ux * t0, cy + ny * off + uy * t0)
        p1 = (cx + nx * off + ux * t1, cy + ny * off + uy * t1)
        wd = rng.uniform(wmin, wmax)
        quad = [(p0[0] + nx * wd / 2, p0[1] + ny * wd / 2), (p1[0] + nx * wd * 0.12, p1[1] + ny * wd * 0.12),
                (p1[0] - nx * wd * 0.12, p1[1] - ny * wd * 0.12), (p0[0] - nx * wd / 2, p0[1] - ny * wd / 2)]
        d.polygon(quad, fill=(*color, alpha))
    return layer


def _radial_layer(size: tuple[int, int], pb: PanelBox, cx_n: float, cy_n: float, radius: float,
                  color, alpha_max: float, invert: bool = False) -> Image.Image:
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx = pb.x + cx_n * pb.w
    cy = pb.y + cy_n * pb.h
    r = float(radius) * math.hypot(pb.w, pb.h)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(r, 1.0)
    if invert:
        a = np.clip((d - 0.55) / 0.45, 0, 1) ** 1.6 * alpha_max
    else:
        a = np.clip(1.0 - d, 0, 1) ** 1.5 * alpha_max
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color[0], color[1], color[2]
    arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def apply_effects(page: Image.Image, effects: list[dict] | None, pb: PanelBox) -> Image.Image:
    if not effects:
        return page
    size = page.size
    mask = _panel_mask(pb, size)
    for eff in effects:
        kind = eff.get("type", "focus_lines")
        if kind == "focus_lines":
            layer = _effect_focus_lines(pb, size, eff)
        elif kind == "speed_lines":
            layer = _effect_speed_lines(pb, size, eff)
        elif kind == "flash":
            layer = _radial_layer(size, pb, float(eff.get("cx", 0.5)), float(eff.get("cy", 0.5)),
                                  float(eff.get("radius", 0.55)), _parse_color(eff.get("color"), (255, 255, 255)),
                                  float(eff.get("alpha", 0.75)))
        elif kind == "glow":
            layer = _radial_layer(size, pb, float(eff.get("cx", 0.5)), float(eff.get("cy", 0.5)),
                                  float(eff.get("radius", 0.45)), _parse_color(eff.get("color"), (255, 240, 190)),
                                  float(eff.get("alpha", 0.6)))
        elif kind == "vignette":
            layer = _radial_layer(size, pb, 0.5, 0.5, float(eff.get("radius", 0.95)),
                                  _parse_color(eff.get("color"), (10, 12, 24)), float(eff.get("alpha", 0.5)), invert=True)
        else:
            continue
        page = _composite(page, layer, mask)
    return page
