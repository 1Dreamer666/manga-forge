# -*- coding: utf-8 -*-
"""Diegetic text / prop overlays (signs, book covers, phone screens, stamps).

Rendered as a crisp programmatic layer over the panel art, so the image model
never has to draw readable text. Supports optional 4-point perspective (quad).
"""
from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from .lettering import FontBook, wrap_horizontal, wrap_vertical, render_vertical, render_horizontal


def _style_preset(style: str) -> dict:
    if style == "sign":
        return {"bg": (250, 244, 222), "fg": (24, 20, 16), "border": (24, 20, 16), "pad": 0.10,
                "jp": ["jp_sfx", "jp_dialogue", "jp_dialogue_fallback"], "zh": ["zh_sfx", "zh_dialogue"]}
    if style == "paper":
        return {"bg": (250, 247, 238), "fg": (30, 30, 34), "border": (60, 60, 60), "pad": 0.08,
                "jp": ["jp_dialogue", "jp_dialogue_fallback"], "zh": ["zh_dialogue", "zh_dialogue_fallback"]}
    if style == "blackboard":
        return {"bg": (26, 44, 36), "fg": (244, 244, 236), "border": (120, 88, 56), "pad": 0.10,
                "jp": ["jp_sfx", "jp_dialogue_fallback"], "zh": ["zh_sfx", "zh_dialogue"]}
    if style == "screen":
        return {"bg": (18, 24, 34), "fg": (120, 235, 255), "border": (70, 90, 110), "pad": 0.08,
                "jp": ["jp_dialogue", "jp_dialogue_fallback"], "zh": ["zh_dialogue", "zh_dialogue_fallback"]}
    if style == "stamp":
        return {"bg": None, "fg": (200, 40, 40), "border": (200, 40, 40), "pad": 0.06,
                "jp": ["jp_sfx", "jp_dialogue_fallback"], "zh": ["zh_sfx", "zh_dialogue"]}
    return {"bg": None, "fg": (20, 20, 20), "border": None, "pad": 0.06,
            "jp": ["jp_dialogue", "jp_dialogue_fallback"], "zh": ["zh_dialogue", "zh_dialogue_fallback"]}


def _render_label(text: str, w: int, h: int, edition: str, fonts: FontBook, preset: dict,
                  vertical: bool, item: dict) -> Image.Image:
    canvas = Image.new("RGBA", (max(w, 1), max(h, 1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    bg = preset["bg"] if item.get("bg", "auto") == "auto" else item.get("bg")
    if isinstance(bg, str):
        bg = tuple(int(c) for c in bg.lstrip("#")) if bg.startswith("#") else None
    fg = item.get("color") or preset["fg"]
    border = item.get("border", preset["border"])
    pad = int(min(w, h) * float(preset["pad"]))
    if bg is not None:
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=max(4, int(min(w, h) * 0.05)), fill=(*bg, 245),
                            outline=(*border, 255) if border else None, width=max(2, int(min(w, h) * 0.02)))
    keys = preset["jp"] if edition == "ja" else preset["zh"]
    if item.get("font"):
        keys = [item["font"]] + keys
    # pixel-space wrapping
    aw, ah = max(8, w - 2 * pad), max(8, h - 2 * pad)
    txt = text
    fs = max(12, int(min(ah if vertical else aw, 200)))
    # search largest font that fits inside the label box
    best = None
    for size in range(fs, 9, -1):
        cell_w = size * (1.06 if vertical else 0.98)
        cell_h = size * (1.04 if vertical else 1.22)
        if vertical:
            mc = max(1, int(ah / cell_h))
            block = render_vertical(txt, size, (*fg, 255), fonts, keys, mc)
        else:
            mc = max(1, int(aw / cell_w))
            block = render_horizontal(txt, size, (*fg, 255), fonts, keys, mc)
        if block.width <= aw and block.height <= ah:
            best = block
            break
    if best is None:
        if vertical:
            best = render_vertical(txt, 10, (*fg, 255), fonts, keys, max(1, int(ah / 10.4)))
        else:
            best = render_horizontal(txt, 10, (*fg, 255), fonts, keys, max(1, int(aw / 9.8)))
    bx = (w - best.width) // 2
    by = (h - best.height) // 2
    canvas.alpha_composite(best.image, (bx, by))
    return canvas


def _perspective_warp(layer: Image.Image, quad: list[tuple[float, float]], page_size: tuple[int, int]) -> Image.Image:
    """Warp a label layer into the destination quad (UL, UR, LR, LL) on the page."""
    W, H = page_size
    src = np.asarray(layer.convert("RGBA"), dtype=np.uint8)
    sh, sw = src.shape[:2]
    src_pts = np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]])
    dst_pts = np.float32(quad)
    mat = cv2.getPerspectiveTransform(src_pts, dst_pts)
    warped = cv2.warpPerspective(src, mat, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                 borderValue=(0, 0, 0, 0))
    return Image.fromarray(warped, "RGBA")


def draw_overlay(page: Image.Image, item: dict, rect: tuple[float, float, float, float], edition: str,
                 fonts: FontBook) -> None:
    text = item.get("text_jp", "") if edition == "ja" else (item.get("text_zh") or item.get("text_jp", ""))
    if not text:
        return
    rx0, ry0, rw, rh = rect
    style = item.get("style", "sign")
    preset = _style_preset(style)
    vertical = bool(item.get("vertical", edition == "ja" and style in ("sign", "paper", "stamp")))
    quad = item.get("quad")
    if quad:
        # quad normalised to the rect (4 points UL, UR, LR, LL)
        pts = [(rx0 + x * rw, ry0 + y * rh) for x, y in quad]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        w, h = max(24, int(max(xs) - min(xs))), max(24, int(max(ys) - min(ys)))
        layer = _render_label(text, w, h, edition, fonts, preset, vertical, item)
        # render at the axis-aligned size then warp into the quad
        warped = _perspective_warp(layer, pts, page.size)
        page.paste(warped, (0, 0), warped)
        return
    box = item.get("box", [0.1, 0.1, 0.8, 0.2])
    x = rx0 + float(box[0]) * rw
    y = ry0 + float(box[1]) * rh
    w = max(24, int(float(box[2]) * rw))
    h = max(18, int(float(box[3]) * rh))
    layer = _render_label(text, w, h, edition, fonts, preset, vertical, item)
    angle = float(item.get("angle", 0.0))
    if angle:
        layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
        x -= (layer.width - w) / 2
        y -= (layer.height - h) / 2
    page.paste(layer, (int(round(x)), int(round(y))), layer)
