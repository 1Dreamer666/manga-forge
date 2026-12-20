# -*- coding: utf-8 -*-
"""Manga lettering engine: vertical JP / horizontal ZH bubbles, narration, SFX.

Text is rendered as an independent layer over the finished panel art.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .layout import PAGE_H, PAGE_W

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"

# characters rotated 90° clockwise in vertical Japanese text
ROTATE_V = set("「」『』（）()〈〉《》【】〔〕ー—―…‥～〜")
SHIFT_TR = set("、。，．")
SMALL_KANA = set("っゃゅょぁぃぅぇぉゎッャュョァィゥェォヮ")
NO_LINE_START = set("、。，．！？；：」』）》】…ー！？!?,.。")
NO_LINE_END = set("「『（《【")

DEFAULT_FONTS = {
    "story": {
        "jp_dialogue": "ZenAntique-Regular.ttf",
        "jp_dialogue_fallback": "NotoSerifJP-VF.ttf",
        "jp_sfx": "YujiSyuku-Regular.ttf",
        "jp_sfx_fallback": "MochiyPopOne-Regular.ttf",
        "zh_dialogue": "LXGWWenKai-Regular.ttf",
        "zh_dialogue_fallback": "NotoSerifSC-VF.ttf",
        "zh_sfx": "MaShanZheng-Regular.ttf",
        "zh_sfx_fallback": "LXGWWenKai-Regular.ttf",
        "font_size": 27,
        "min_font_size": 14,
        "outline": 5,
    },
    "yonkoma": {
        "jp_dialogue": "ZenMaruGothic-Bold.ttf",
        "jp_dialogue_fallback": "NotoSerifJP-VF.ttf",
        "jp_sfx": "MochiyPopOne-Regular.ttf",
        "jp_sfx_fallback": "YujiSyuku-Regular.ttf",
        "zh_dialogue": "LXGWWenKai-Regular.ttf",
        "zh_dialogue_fallback": "NotoSerifSC-VF.ttf",
        "zh_sfx": "ZCOOLKuaiLe-Regular.ttf",
        "zh_sfx_fallback": "LXGWWenKai-Regular.ttf",
        "font_size": 25,
        "min_font_size": 13,
        "outline": 4,
    },
}


class FontBook:
    def __init__(self, style: str = "story", overrides: dict | None = None):
        base = dict(DEFAULT_FONTS.get(style, DEFAULT_FONTS["story"]))
        if overrides:
            base.update(overrides)
        self.cfg = base
        self.style = style
        self._cmaps: dict[str, set[int]] = {}
        self._fonts: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}

    def _path(self, key: str) -> Path:
        name = self.cfg[key]
        p = FONT_DIR / name
        if not p.exists():
            # fall back to a known installed font
            alt = FONT_DIR / ("NotoSerifJP-VF.ttf" if "jp" in key else "NotoSerifSC-VF.ttf")
            if alt.exists():
                return alt
            raise FileNotFoundError(f"font not found: {p}")
        return p

    def cmap(self, key: str) -> set[int]:
        if key not in self._cmaps:
            try:
                from fontTools.ttLib import TTFont

                t = TTFont(str(self._path(key)), fontNumber=0, lazy=True)
                self._cmaps[key] = set(t.getBestCmap().keys())
            except Exception:
                self._cmaps[key] = set()
        return self._cmaps[key]

    def has(self, key: str, ch: str) -> bool:
        cm = self.cmap(key)
        return (not cm) or (ord(ch) in cm) or ch.isspace()

    def font(self, key: str, size: int) -> ImageFont.FreeTypeFont:
        k = (key, size)
        if k not in self._fonts:
            f = ImageFont.truetype(str(self._path(key)), size)
            # variable fonts: ask for a bold-ish weight when supported
            if "VF" in self.cfg[key]:
                try:
                    f.set_variation_by_axes([700])
                except Exception:
                    pass
            self._fonts[k] = f
        return self._fonts[k]

    def pick(self, keys: list[str], ch: str) -> str:
        for k in keys:
            if self.has(k, ch):
                return k
        return keys[-1]


# ---------------------------------------------------------------------------
# text wrapping
# ---------------------------------------------------------------------------
def wrap_vertical(text: str, max_chars: int) -> list[str]:
    """Split JP text into vertical columns (right-to-left), honouring newlines."""
    max_chars = max(1, max_chars)
    cols: list[str] = []
    for para in text.split("\n"):
        if para == "":
            cols.append("")
            continue
        i = 0
        n = len(para)
        while i < n:
            end = min(n, i + max_chars)
            # keep closing punctuation attached to the previous character (allow a small overshoot)
            while end < n and para[end] in NO_LINE_START and end - i < max_chars + 2:
                end += 1
            # don't end a column with an opening bracket
            while end > i + 1 and para[end - 1] in NO_LINE_END:
                end -= 1
            cols.append(para[i:end])
            i = end
    # avoid a lonely 1-2 character tail column (rebalance with the previous column);
    # only safe within a single paragraph, since newlines are hard breaks
    if "\n" not in text and len(cols) >= 2 and 0 < len(cols[-1]) <= 2:
        prev = cols[-2]
        if len(prev) >= 3:
            cut = min(len(prev) - 2, max(1, (len(prev) - len(cols[-1])) // 2))
            for j in range(cut, 0, -1):
                cand = prev[-j:]
                if prev[-j - 1].isascii() and prev[-j - 1].isalnum():
                    continue
                if cand[0].isascii() and cand[0].isalnum() and cand[0].isdigit():
                    continue
                cols[-2], cols[-1] = prev[:-j], prev[-j:] + cols[-1]
                break
    return cols


def wrap_horizontal(text: str, max_chars: int) -> list[str]:
    max_chars = max(1, max_chars)
    lines: list[str] = []
    for para in text.split("\n"):
        if para == "":
            lines.append("")
            continue
        i = 0
        n = len(para)
        while i < n:
            end = min(n, i + max_chars)
            # prefer breaking after punctuation near the end
            if end < n:
                for j in range(end, max(i + 1, end - 4), -1):
                    if para[j - 1] in "、。，．！？；：…":
                        end = j
                        break
            # keep closing punctuation attached to the previous character (small overshoot allowed)
            while end < n and para[end] in NO_LINE_START and end - i < max_chars + 2:
                end += 1
            while end > i + 1 and para[end - 1] in NO_LINE_END:
                end -= 1
            lines.append(para[i:end])
            i = end
    # avoid a lonely 1-2 character tail line (rebalance with the previous line)
    if len(lines) >= 2 and 0 < len(lines[-1]) <= 2:
        prev = lines[-2]
        if len(prev) >= 5:
            cut = min(len(prev) - 2, max(1, (len(prev) - len(lines[-1])) // 2))
            for j in range(cut, 0, -1):
                cand = prev[-j:]
                if prev[-j - 1].isascii() and prev[-j - 1].isalnum():
                    continue
                if cand[0].isascii() and cand[0].isalnum() and cand[0].isdigit():
                    continue
                lines[-2], lines[-1] = prev[:-j], prev[-j:] + lines[-1]
                break
    return lines


# ---------------------------------------------------------------------------
# low level text blocks
# ---------------------------------------------------------------------------
@dataclass
class TextBlock:
    image: Image.Image          # RGBA
    width: int
    height: int
    font_size: int
    meta: dict


def _glyph(ch: str, fs: int, fill, fonts: FontBook, keys: list[str], stroke_width: int = 0, stroke_fill=None,
           jitter: float = 0.0, rng: random.Random | None = None) -> Image.Image:
    """Render one vertical-text glyph on an fs*1.6 square RGBA canvas, centred."""
    box = int(fs * 1.6)
    canvas = Image.new("RGBA", (box, box), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    cx = cy = box / 2
    key = fonts.pick(keys, ch)
    font = fonts.font(key, fs)
    rot = ch in ROTATE_V
    dx = dy = 0.0
    if ch in SHIFT_TR:
        dx, dy = fs * 0.26, -fs * 0.26
    elif ch in SMALL_KANA:
        dx, dy = fs * 0.08, -fs * 0.07
    elif ch in "！？!?":
        dx = fs * 0.05
    if jitter and rng is not None:
        dx += rng.uniform(-jitter, jitter) * fs
        dy += rng.uniform(-jitter, jitter) * fs
    if rot:
        tmp = Image.new("RGBA", (box, box), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        td.text((cx, cy), ch, font=font, fill=fill, anchor="mm",
                stroke_width=stroke_width, stroke_fill=stroke_fill)
        angle = -90 + (rng.uniform(-7, 7) if (jitter and rng) else 0)
        tmp = tmp.rotate(angle, resample=Image.BICUBIC, center=(cx, cy))
        canvas.alpha_composite(tmp)
    else:
        angle = (rng.uniform(-8, 8) if (jitter and rng) else 0)
        if angle:
            tmp = Image.new("RGBA", (box, box), (0, 0, 0, 0))
            td = ImageDraw.Draw(tmp)
            td.text((cx, cy), ch, font=font, fill=fill, anchor="mm",
                    stroke_width=stroke_width, stroke_fill=stroke_fill)
            tmp = tmp.rotate(angle, resample=Image.BICUBIC, center=(cx, cy))
            canvas.alpha_composite(tmp)
        else:
            d.text((cx + dx, cy + dy), ch, font=font, fill=fill, anchor="mm",
                   stroke_width=stroke_width, stroke_fill=stroke_fill)
    return canvas


def _is_ascii_run(ch: str) -> bool:
    return ch.isascii() and (ch.isalnum() or ch in "+-/#%&@")


def render_vertical(text: str, fs: int, fill, fonts: FontBook, keys: list[str], max_chars: int,
                    col_pitch: float = 1.08, cell_pitch: float = 1.04,
                    stroke_width: int = 0, stroke_fill=None, jitter: float = 0.0) -> TextBlock:
    cols = wrap_vertical(text, max_chars)
    col_w = fs * col_pitch
    cell_h = fs * cell_pitch
    gbox = int(fs * 1.6)
    widths = []
    col_heights = []
    # tokenise each column into cells (ascii runs may form one cell)
    col_cells: list[list[tuple[str, float]]] = []
    for c in cols:
        cells = []
        i = 0
        while i < len(c):
            ch = c[i]
            if _is_ascii_run(ch):
                j = i
                while j < len(c) and _is_ascii_run(c[j]):
                    j += 1
                run = c[i:j]
                if len(run) <= 2 and run.isdigit():
                    cells.append((run, cell_h))         # tate-chu-yoko
                else:
                    cells.append((run, len(run) * fs * 0.62))  # rotated sideways
                i = j
            else:
                cells.append((ch, cell_h))
                i += 1
        col_cells.append(cells)
        col_heights.append(sum(h for _, h in cells))
        widths.append(col_w)
    W = int(math.ceil(sum(widths)))
    H = int(math.ceil(max(col_heights) if col_heights else cell_h))
    img = Image.new("RGBA", (max(W, 1), max(H, 1)), (0, 0, 0, 0))
    rng = random.Random(hash(text) & 0xFFFF)
    x = W
    for cells, cw in zip(col_cells, widths):
        x -= cw
        cx = x + cw / 2
        y = 0.0
        for tok, h in cells:
            if len(tok) > 1 and tok.isdigit():
                font = fonts.font(fonts.pick(keys, tok[0]), int(fs * 0.5))
                d = ImageDraw.Draw(img)
                d.text((cx, y + h / 2), tok, font=font, fill=fill, anchor="mm",
                       stroke_width=stroke_width, stroke_fill=stroke_fill)
            elif len(tok) > 1:
                # sideways ascii run: render horizontally, rotate -90
                font = fonts.font(fonts.pick(keys, tok[0]), fs)
                tw = int(fs * 0.62 * len(tok) + fs)
                th = gbox
                tmp = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
                td = ImageDraw.Draw(tmp)
                td.text((tw / 2, th / 2), tok, font=font, fill=fill, anchor="mm",
                        stroke_width=stroke_width, stroke_fill=stroke_fill)
                tmp = tmp.rotate(-90, resample=Image.BICUBIC, expand=True)
                img.alpha_composite(tmp, (int(cx - tmp.width / 2), int(y + h / 2 - tmp.height / 2)))
            else:
                g = _glyph(tok, fs, fill, fonts, keys, stroke_width, stroke_fill,
                           jitter=jitter, rng=rng)
                img.alpha_composite(g, (int(cx - gbox / 2), int(y + h / 2 - gbox / 2)))
            y += h
    return TextBlock(img, W, H, fs, {"cols": cols, "col_heights": col_heights})


def render_horizontal(text: str, fs: int, fill, fonts: FontBook, keys: list[str], max_chars: int,
                      line_pitch: float = 1.28, char_pitch: float = 1.0,
                      stroke_width: int = 0, stroke_fill=None, jitter: float = 0.0) -> TextBlock:
    lines = wrap_horizontal(text, max_chars)
    line_h = fs * line_pitch
    W = int(math.ceil(max((len(l) for l in lines), default=1) * fs * char_pitch + fs * 0.2))
    H = int(math.ceil(len(lines) * line_h))
    img = Image.new("RGBA", (max(W, 1), max(H, 1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(hash(text) & 0xFFFF)
    for li, line in enumerate(lines):
        y = li * line_h + line_h / 2
        if not jitter and all(fonts.has(keys[0], ch) for ch in line):
            # draw the whole line at once so digits/latin keep natural advances
            d.text((W / 2, y), line, font=fonts.font(keys[0], fs), fill=fill, anchor="mm",
                   stroke_width=stroke_width, stroke_fill=stroke_fill)
            continue
        # fallback: char by char (mixed fonts / jittered SFX)
        total_w = len(line) * fs * char_pitch
        x = (W - total_w) / 2
        for ch in line:
            key = fonts.pick(keys, ch)
            font = fonts.font(key, fs)
            cw = fs * char_pitch
            if jitter:
                dx = rng.uniform(-jitter, jitter) * fs
                dy = rng.uniform(-jitter, jitter) * fs
            else:
                dx = dy = 0
            d.text((x + cw / 2 + dx, y + dy), ch, font=font, fill=fill, anchor="mm",
                   stroke_width=stroke_width, stroke_fill=stroke_fill)
            x += cw
    return TextBlock(img, W, H, fs, {"lines": lines})


# ---------------------------------------------------------------------------
# bubble fitting
# ---------------------------------------------------------------------------
@dataclass
class FittedBubble:
    block: TextBlock
    rx: float
    ry: float
    kind: str
    font_size: int


def fit_bubble_text(item: dict, kind: str, edition: str, fonts: FontBook, avail_w: float, avail_h: float,
                    cfg: dict) -> FittedBubble:
    text = item.get("text_jp", "") if edition == "ja" else (item.get("text_zh") or item.get("text_jp", ""))
    fs0 = int(item.get("font_size", cfg.get("font_size", 27)))
    fs_min = int(item.get("min_font_size", cfg.get("min_font_size", 14)))
    vertical = (edition == "ja")
    keys = (["jp_dialogue", "jp_dialogue_fallback"] if vertical else ["zh_dialogue", "zh_dialogue_fallback"])
    if kind == "narration":
        keys = (["jp_dialogue", "jp_dialogue_fallback"] if vertical else ["zh_dialogue", "zh_dialogue_fallback"])
        pad_mul = 0.55
    elif kind == "small":
        pad_mul = 0.48
    else:
        pad_mul = 0.62

    n_chars = max(1, len(text.replace("\n", "")))

    def make_block(fs: int, mc: int):
        if vertical:
            return render_vertical(text, fs, (0, 0, 0, 255), fonts, keys, mc)
        return render_horizontal(text, fs, (0, 0, 0, 255), fonts, keys, mc)

    def check(fs: int, mc: int, w_lim: float, h_lim: float) -> FittedBubble | None:
        pad = fs * pad_mul
        block = make_block(fs, mc)
        tw, th = block.width, block.height
        if kind == "narration":
            rx = tw / 2 + pad
            ry = th / 2 + pad
        else:
            rx = tw / 2 + pad * 1.12
            ry = th / 2 + pad * 1.12
            if kind in ("speech", "small", "shout", "box", "whisper", "shaky", "anger", "digital"):
                # minimum bubble size for tiny lines like "！" or "…？"
                rx = max(rx, fs * 1.75)
                ry = max(ry, fs * 1.25)
            # ellipse must contain the text rectangle
            need = (tw / 2 / max(rx, 1)) ** 2 + (th / 2 / max(ry, 1)) ** 2
            if need > 0.92:
                k = math.sqrt(need / 0.92)
                rx *= k
                ry *= k
        if 2 * rx <= w_lim and 2 * ry <= h_lim:
            return FittedBubble(block, rx, ry, kind, fs)
        return None

    def attempt(fs: int, w_lim: float, h_lim: float) -> FittedBubble | None:
        pad = fs * pad_mul
        if vertical:
            cell_h = fs * 1.04
            col_w = fs * 1.08
            max_mc = max(2, int((h_lim - 2 * pad) / cell_h))
            target = int(round(math.sqrt(n_chars * (h_lim / max(w_lim, 1.0)) * (col_w / cell_h))))
            target = max(2, min(max_mc, target))
        else:
            line_h = fs * 1.28
            char_w = fs * 1.0
            max_mc = max(2, int((w_lim - 2 * pad) / char_w))
            target = int(round(math.sqrt(n_chars * (w_lim / max(h_lim, 1.0)) * (line_h / char_w))))
            target = max(2, min(max_mc, target))
        # try the balanced wrap first, then nearby wrap widths (increasing mc = narrower/taller for vertical,
        # more chars per line = fewer lines for horizontal)
        order = [target]
        if vertical:
            order += list(range(target + 1, max_mc + 1)) + list(range(target - 1, 1, -1))
        else:
            order += list(range(target + 1, max_mc + 1)) + list(range(target - 1, 1, -1))
        for mc in order:
            got = check(fs, mc, w_lim, h_lim)
            if got:
                return got
        return None

    # first pass inside the requested size budget
    for fs in range(fs0, fs_min - 1, -1):
        got = attempt(fs, avail_w, avail_h)
        if got:
            return got
    # second pass: relax to the whole panel/area
    for fs in range(fs0, 9, -1):
        got = attempt(fs, avail_w * 1.45, avail_h * 1.45)
        if got:
            return got
    # last resort: minimum size
    got = attempt(9, 10000, 10000)
    return got


def _ellipse_mask(size: tuple[int, int], cx: float, cy: float, rx: float, ry: float) -> Image.Image:
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    return m


def _star_points(cx: float, cy: float, rx: float, ry: float, n: int = 16, inner: float = 0.80,
                 phase: float = 0.0) -> list[tuple[float, float]]:
    pts = []
    for i in range(n * 2):
        ang = phase + math.pi * i / n
        r = 1.0 if i % 2 == 0 else inner
        if i % 2 == 1:
            r = inner * (0.94 + 0.10 * ((i // 2) % 2))
        pts.append((cx + math.cos(ang) * rx * r, cy + math.sin(ang) * ry * r))
    return pts


def _tail_triangle(cx: float, cy: float, rx: float, ry: float, tx: float, ty: float,
                   half_w: float | None = None) -> list[tuple[float, float]] | None:
    dx, dy = tx - cx, ty - cy
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return None
    ux, uy = dx / dist, dy / dist
    # boundary point of ellipse in direction (ux, uy)
    r = 1.0 / math.sqrt((ux / rx) ** 2 + (uy / ry) ** 2)
    if dist < r * 1.12:
        return None
    bx, by = cx + ux * r * 0.90, cy + uy * r * 0.90
    hw = half_w if half_w is not None else max(13.0, min(34.0, min(rx, ry) * 0.42))
    px, py = -uy, ux
    return [(bx + px * hw, by + py * hw), (bx - px * hw, by - py * hw), (tx, ty)]


def _wobble_points(cx: float, cy: float, rx: float, ry: float, n: int = 72, amp: float = 0.014,
                   phase: float = 0.0) -> list[tuple[float, float]]:
    """Hand-drawn slightly irregular ellipse outline (deterministic)."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1.0 + amp * (math.sin(3 * a + phase) * 0.55 + math.sin(5 * a + phase * 1.7) * 0.30
                         + math.sin(8 * a + phase * 0.6) * 0.15)
        pts.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
    return pts


def _octagon_points(cx: float, cy: float, rx: float, ry: float, cut: float = 0.20) -> list[tuple[float, float]]:
    kx, ky = rx * cut, ry * cut
    return [(cx - rx + kx, cy - ry), (cx + rx - kx, cy - ry), (cx + rx, cy - ry + ky), (cx + rx, cy + ry - ky),
            (cx + rx - kx, cy + ry), (cx - rx + kx, cy + ry), (cx - rx, cy + ry - ky), (cx - rx, cy - ry + ky)]


def _apply_avoid(item: dict, rect: tuple[float, float, float, float], rx: float, ry: float,
                 cx: float, cy: float) -> tuple[float, float]:
    """Shift the bubble centre minimally so it avoids forbidden face/prop regions."""
    avoid = item.get("avoid") or item.get("avoid_regions") or []
    if not avoid:
        return cx, cy
    rx0, ry0, rw, rh = rect
    boxes = []
    for a in avoid:
        if len(a) == 4:
            boxes.append((rx0 + a[0] * rw, ry0 + a[1] * rh, rx0 + (a[0] + a[2]) * rw, ry0 + (a[1] + a[3]) * rh))
    if not boxes:
        return cx, cy
    m = 5.0

    def ok(x: float, y: float) -> bool:
        if x - rx - m < rx0 or x + rx + m > rx0 + rw or y - ry - m < ry0 or y + ry + m > ry0 + rh:
            return False
        for (ax0, ay0, ax1, ay1) in boxes:
            if x + rx > ax0 and x - rx < ax1 and y + ry > ay0 and y - ry < ay1:
                return False
        return True

    if ok(cx, cy):
        return cx, cy
    step = 0.022
    best = None
    for ring in range(1, 26):
        for i in range(-ring, ring + 1):
            for j in (-ring, ring):
                for (di, dj) in ((i, j), (j, i)):
                    x, y = cx + di * step * rw, cy + dj * step * rh
                    if ok(x, y):
                        d = (x - cx) ** 2 + (y - cy) ** 2
                        if best is None or d < best[0]:
                            best = (d, x, y)
        if best is not None:
            return best[1], best[2]
    return cx, cy


def draw_bubble(page: Image.Image, item: dict, rect: tuple[float, float, float, float], edition: str,
                fonts: FontBook, scale: float = 1.0) -> None:
    """Draw a bubble / narration box on page (in place).

    rect = (x, y, w, h) of the panel in page pixels (or page content rect for page-level bubbles).
    """
    cfg = fonts.cfg
    kind = item.get("type", "speech")
    rx0, ry0, rw, rh = rect
    size_factor = float(item.get("size", 1.0))
    # available size budget
    if kind == "narration":
        avail_w, avail_h = rw * 0.72, rh * 0.60
    elif kind == "small":
        avail_w, avail_h = rw * 0.42 * size_factor, rh * 0.34 * size_factor
    else:
        avail_w, avail_h = rw * 0.62 * size_factor, rh * 0.58 * size_factor
    fit = fit_bubble_text(item, kind, edition, fonts, avail_w, avail_h, cfg)
    rx, ry = fit.rx, fit.ry
    px, py = item.get("pos", [0.5, 0.35])
    cx = rx0 + px * rw
    cy = ry0 + py * rh
    # clamp to the rect if possible
    margin = 6
    if 2 * rx + 2 * margin <= rw:
        cx = min(max(cx, rx0 + rx + margin), rx0 + rw - rx - margin)
    else:
        cx = rx0 + rw / 2
    if 2 * ry + 2 * margin <= rh:
        cy = min(max(cy, ry0 + ry + margin), ry0 + rh - ry - margin)
    else:
        cy = ry0 + rh / 2
    cx, cy = _apply_avoid(item, rect, rx, ry, cx, cy)
    outline = int(round(cfg.get("outline", 5) * (0.8 if kind == "small" else 1.0)))
    W, H = page.size
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    tail = item.get("tail")
    tx = ty = None
    if tail is not None:
        tx = rx0 + tail[0] * rw
        ty = ry0 + tail[1] * rh
    dashed = False
    if kind == "narration":
        x0, y0, x1, y1 = cx - rx, cy - ry, cx + rx, cy + ry
        fill_black = item.get("style", "white") == "black"
        d = ImageDraw.Draw(page)
        if fill_black:
            d.rectangle((x0, y0, x1, y1), fill=(15, 15, 15))
        else:
            d.rectangle((x0, y0, x1, y1), fill=(255, 255, 255), outline=(0, 0, 0), width=max(3, outline - 1))
        block = fit.block
        if fill_black:
            block = _recolor_block(block, edition, fonts, cfg, item, fit.font_size, (255, 255, 255, 255))
        _paste_text(page, block, cx, cy)
        return
    elif kind == "thought":
        # cloud = union of circles around the ellipse + centre
        md.ellipse((cx - rx * 0.86, cy - ry * 0.86, cx + rx * 0.86, cy + ry * 0.86), fill=255)
        n = 10
        rc = max(16.0, min(rx, ry) * 0.34)
        for i in range(n):
            a = 2 * math.pi * i / n + 0.2
            ccx, ccy = cx + math.cos(a) * rx * 0.80, cy + math.sin(a) * ry * 0.80
            md.ellipse((ccx - rc, ccy - rc, ccx + rc, ccy + rc), fill=255)
        if tx is not None:
            ang = math.atan2(ty - cy, tx - cx)
            for k, (dist_mul, rad_mul) in enumerate([(1.18, 0.26), (1.42, 0.17)]):
                r2 = max(8.0, min(rx, ry) * rad_mul)
                bx = cx + math.cos(ang) * rx * dist_mul
                by = cy + math.sin(ang) * ry * dist_mul
                md.ellipse((bx - r2, by - r2, bx + r2, by + r2), fill=255)
    elif kind == "shout":
        pts = _star_points(cx, cy, rx * 1.10, ry * 1.10, n=16, inner=0.80, phase=0.15)
        md.polygon(pts, fill=255)
        tri = _tail_triangle(cx, cy, rx * 1.02, ry * 1.02, tx if tx is not None else cx, ty if ty is not None else cy,
                             half_w=max(16.0, min(rx, ry) * 0.40))
        if tri:
            md.polygon(tri, fill=255)
    elif kind == "anger":
        pts = _star_points(cx, cy, rx * 1.14, ry * 1.14, n=20, inner=0.70, phase=0.25)
        md.polygon(pts, fill=255)
        tri = _tail_triangle(cx, cy, rx * 1.02, ry * 1.02, tx if tx is not None else cx, ty if ty is not None else cy,
                             half_w=max(15.0, min(rx, ry) * 0.36))
        if tri:
            md.polygon(tri, fill=255)
    elif kind == "digital":
        md.polygon(_octagon_points(cx, cy, rx, ry, 0.20), fill=255)
        tri = _tail_triangle(cx, cy, rx * 0.96, ry * 0.96, tx if tx is not None else cx, ty if ty is not None else cy,
                             half_w=max(9.0, min(rx, ry) * 0.22))
        if tri:
            md.polygon(tri, fill=255)
    elif kind == "shaky":
        phase = (sum(ord(c) for c in str(item.get("text_jp", ""))) % 360) * math.pi / 180.0
        md.polygon(_wobble_points(cx, cy, rx, ry, n=64, amp=0.032, phase=phase), fill=255)
        tri = _tail_triangle(cx, cy, rx, ry, tx if tx is not None else cx, ty if ty is not None else cy)
        if tri:
            md.polygon(tri, fill=255)
    elif kind == "whisper":
        dashed = True
        md.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    elif kind == "box":
        md.rounded_rectangle((cx - rx, cy - ry, cx + rx, cy + ry), radius=14, fill=255)
        tri = _tail_triangle(cx, cy, rx * 0.95, ry * 0.95, tx if tx is not None else cx, ty if ty is not None else cy)
        if tri:
            md.polygon(tri, fill=255)
    else:  # speech / small
        if item.get("rough", True):
            phase = (sum(ord(c) for c in str(item.get("text_jp", ""))) % 360) * math.pi / 180.0
            md.polygon(_wobble_points(cx, cy, rx, ry, n=72, amp=0.012, phase=phase), fill=255)
        else:
            md.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
        tri = _tail_triangle(cx, cy, rx, ry, tx if tx is not None else cx, ty if ty is not None else cy)
        if tri:
            md.polygon(tri, fill=255)
    if dashed:
        # white fill, dashed outline instead of solid dilation
        page.paste(Image.new("RGB", (W, H), (255, 255, 255)), mask=mask)
        d = ImageDraw.Draw(page)
        n = 40
        for i in range(0, n, 2):
            a0 = 360.0 * i / n
            a1 = 360.0 * (i + 1) / n
            d.arc((cx - rx, cy - ry, cx + rx, cy + ry), a0, a1, fill=(0, 0, 0), width=max(3, outline - 2))
        if tx is not None:
            dist = math.hypot(tx - cx, ty - cy)
            r = 1.0 / math.sqrt(((tx - cx) / max(dist, 1) / rx) ** 2 + ((ty - cy) / max(dist, 1) / ry) ** 2) if dist else 0
            ux, uy = (tx - cx) / max(dist, 1), (ty - cy) / max(dist, 1)
            for frac in (0.2, 0.5, 0.8):
                px_, py_ = cx + ux * (r + (dist - r) * frac), cy + uy * (r + (dist - r) * frac)
                d.ellipse((px_ - 2, py_ - 2, px_ + 2, py_ + 2), fill=(0, 0, 0))
    else:
        dilated = mask.filter(ImageFilter.MaxFilter(2 * outline + 1))
        page.paste(Image.new("RGB", (W, H), (0, 0, 0)), mask=dilated)
        page.paste(Image.new("RGB", (W, H), (255, 255, 255)), mask=mask)
    _paste_text(page, fit.block, cx, cy)


def _recolor_block(block: TextBlock, edition: str, fonts: FontBook, cfg: dict, item: dict, fs: int, color) -> TextBlock:
    text = item.get("text_jp", "") if edition == "ja" else (item.get("text_zh") or item.get("text_jp", ""))
    vertical = (edition == "ja")
    keys = ["jp_dialogue", "jp_dialogue_fallback"] if vertical else ["zh_dialogue", "zh_dialogue_fallback"]
    if vertical:
        max_chars = max(len(c) for c in block.meta.get("cols", [text]))
        return render_vertical(text, fs, color, fonts, keys, max_chars)
    max_chars = max(len(l) for l in block.meta.get("lines", [text]))
    return render_horizontal(text, fs, color, fonts, keys, max_chars)


def _paste_text(page: Image.Image, block: TextBlock, cx: float, cy: float) -> None:
    x = int(round(cx - block.width / 2))
    y = int(round(cy - block.height / 2))
    page.paste(block.image, (x, y), block.image)


# ---------------------------------------------------------------------------
# SFX
# ---------------------------------------------------------------------------
def render_sfx(text: str, fs: int, fill, stroke_fill, fonts: FontBook, keys: list[str], vertical: bool = False,
               jitter: float = 0.055) -> Image.Image:
    rng = random.Random(hash(text) & 0xFFFF)
    sw = max(4, int(fs * 0.11))
    stroke_w = sw
    chars = list(text)
    if vertical:
        cell_h = fs * 0.98
        box = int(fs * 1.7)
        W = box
        H = int(cell_h * len(chars) + fs * 0.6)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        y = 0.0
        for ch in chars:
            key = fonts.pick(keys, ch)
            if ch in ROTATE_V or ch in SHIFT_TR:
                # punctuation in vertical SFX: rotate or shift
                g = _glyph(ch, fs, fill, fonts, keys, stroke_w, stroke_fill, jitter=jitter, rng=rng)
                img.alpha_composite(g, (int(W / 2 - g.width / 2), int(y + cell_h / 2 - g.height / 2)))
            else:
                tmp = Image.new("RGBA", (box, box), (0, 0, 0, 0))
                td = ImageDraw.Draw(tmp)
                td.text((box / 2, box / 2), ch, font=fonts.font(key, fs), fill=fill, anchor="mm",
                        stroke_width=stroke_w, stroke_fill=stroke_fill)
                tmp = tmp.rotate(rng.uniform(-9, 9), resample=Image.BICUBIC)
                scale = rng.uniform(0.92, 1.08)
                if abs(scale - 1) > 0.01:
                    tmp = tmp.resize((int(tmp.width * scale), int(tmp.height * scale)), Image.LANCZOS)
                img.alpha_composite(tmp, (int(W / 2 - tmp.width / 2 + rng.uniform(-0.05, 0.05) * fs),
                                          int(y + cell_h / 2 - tmp.height / 2)))
            y += cell_h
        return img
    # horizontal, per-char
    cell_w = fs * 0.92
    box = int(fs * 1.7)
    W = int(cell_w * len(chars) + fs * 0.8)
    H = box
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i, ch in enumerate(chars):
        key = fonts.pick(keys, ch)
        tmp = Image.new("RGBA", (box, box), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        td.text((box / 2, box / 2), ch, font=fonts.font(key, fs), fill=fill, anchor="mm",
                stroke_width=stroke_w, stroke_fill=stroke_fill)
        tmp = tmp.rotate(rng.uniform(-10, 10), resample=Image.BICUBIC)
        scale = rng.uniform(0.92, 1.08)
        if abs(scale - 1) > 0.01:
            tmp = tmp.resize((int(tmp.width * scale), int(tmp.height * scale)), Image.LANCZOS)
        img.alpha_composite(tmp, (int(fs * 0.4 + i * cell_w + rng.uniform(-0.05, 0.05) * fs - tmp.width / 2 + box / 2),
                                  int(H / 2 - tmp.height / 2 + rng.uniform(-0.04, 0.04) * fs)))
    return img


def draw_sfx(page: Image.Image, item: dict, rect: tuple[float, float, float, float], edition: str,
             fonts: FontBook, default_scale: float = 1.0) -> None:
    text = item.get("text_jp", "") if edition == "ja" else (item.get("text_zh") or item.get("text_jp", ""))
    if not text:
        return
    vertical = (edition == "ja")
    keys = ["jp_sfx", "jp_sfx_fallback"] if vertical else ["zh_sfx", "zh_sfx_fallback"]
    if item.get("font") == "pop":
        keys = (["jp_sfx_fallback", "jp_sfx"] if vertical else ["zh_sfx_fallback", "zh_sfx"])
    fs = int(round(item.get("size", 84) * default_scale))
    style = item.get("style", "black")
    if style == "white":
        fill, stroke = (255, 255, 255, 255), (0, 0, 0, 255)
    else:
        fill, stroke = (0, 0, 0, 255), (255, 255, 255, 255)
    sfx_vertical = item.get("vertical", vertical)
    img = render_sfx(text, fs, fill, stroke, fonts, keys, vertical=sfx_vertical)
    angle = float(item.get("angle", 0))
    if angle:
        img = img.rotate(angle, resample=Image.BICUBIC, expand=True)
    rx0, ry0, rw, rh = rect
    px, py = item.get("pos", [0.5, 0.5])
    cx = rx0 + px * rw
    cy = ry0 + py * rh
    x = int(cx - img.width / 2)
    y = int(cy - img.height / 2)
    # never let a sound effect run off the edge of the page
    W, H = page.size
    margin = 10
    if img.width <= W - 2 * margin:
        x = max(margin, min(W - img.width - margin, x))
    else:
        x = (W - img.width) // 2
    if img.height <= H - 2 * margin:
        y = max(margin, min(H - img.height - margin, y))
    else:
        y = (H - img.height) // 2
    page.paste(img, (x, y), img)


def draw_folio(page: Image.Image, number: int, fonts: FontBook, edition: str) -> None:
    d = ImageDraw.Draw(page)
    key = "jp_dialogue" if edition == "ja" else "zh_dialogue"
    font = fonts.font(key, 20)
    d.text((PAGE_W // 2, PAGE_H - 30), str(number), font=font, fill=(60, 60, 60), anchor="mm")
