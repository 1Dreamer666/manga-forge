# -*- coding: utf-8 -*-
"""Compose finished manga pages: panel art -> frames -> bubbles -> SFX -> page."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.effects import apply_effects  # noqa: E402
from pipeline.layout import (PAGE_H, PAGE_W, PanelBox, compute_layout, yonkoma_header_boxes)  # noqa: E402
from pipeline.lettering import FontBook, draw_bubble, draw_folio, draw_sfx  # noqa: E402
from pipeline.overlay import draw_overlay  # noqa: E402


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def load_work(work_dir: Path) -> tuple[dict, dict]:
    work = json.loads((work_dir / "work.json").read_text(encoding="utf-8"))
    name = json.loads((work_dir / "name.json").read_text(encoding="utf-8"))
    return work, name


def iter_panels(page: dict):
    if "strips" in page:
        for si, strip in enumerate(page["strips"]):
            for pi, p in enumerate(strip["panels"]):
                yield p, si, pi
    else:
        for pi, p in enumerate(page.get("panels", [])):
            yield p, 0, pi


def page_panel_count(page: dict) -> int:
    if "strips" in page:
        return sum(len(s["panels"]) for s in page["strips"])
    return len(page.get("panels", []))


def make_placeholder(panel: dict, size: tuple[int, int], page_no: int) -> Image.Image:
    w, h = size
    # soft vertical gradient + panel text
    top = np.array([232, 232, 236], dtype=np.float32)
    bot = np.array([196, 198, 206], dtype=np.float32)
    ramp = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = (top[None, None, :] * (1 - ramp) + bot[None, None, :] * ramp).astype(np.uint8)
    arr = np.repeat(arr, w, axis=1)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    try:
        from PIL import ImageFont
        font_path = Path(__file__).resolve().parent.parent / "fonts" / "LXGWWenKai-Regular.ttf"
        font = ImageFont.truetype(str(font_path), max(18, int(min(w, h) * 0.055)))
        small = ImageFont.truetype(str(font_path), max(14, int(min(w, h) * 0.035)))
    except Exception:
        font = small = None
    lines = [panel.get("id", "panel"), f"p{page_no:02d} | {panel.get('shot', '')} / {panel.get('angle', '')}"]
    action = panel.get("action", "")
    # wrap action text roughly
    wrap = max(18, int(w / max(12, (font.size if font else 20)))) * 2
    chunks = [action[i:i + wrap] for i in range(0, len(action), wrap)][:6]
    y = h * 0.30
    for ln in lines:
        d.text((w / 2, y), ln, font=font, fill=(70, 70, 80), anchor="mm")
        y += (font.size if font else 20) * 1.6
    for ln in chunks:
        d.text((w / 2, y), ln, font=small, fill=(90, 90, 100), anchor="mm")
        y += (small.size if small else 16) * 1.45
    return img


def normalize_art(img: Image.Image, monochrome: bool = True) -> Image.Image:
    img = img.convert("RGB")
    if monochrome:
        arr = np.asarray(img.convert("L"), dtype=np.float32) / 255.0
        # gentle auto-levels so scans look like clean ink pages
        lo, hi = np.percentile(arr, 1.0), np.percentile(arr, 99.0)
        if hi - lo > 0.1:
            arr = np.clip((arr - lo) / (hi - lo), 0, 1)
        arr = np.clip((arr - 0.5) * 1.06 + 0.5, 0, 1)
        out = Image.fromarray((arr * 255).astype(np.uint8), "L").convert("RGB")
        return out
    return img


def fit_rect(img: Image.Image, box_w: int, box_h: int, focus: tuple[float, float] = (0.5, 0.38)) -> Image.Image:
    return ImageOps.fit(img, (box_w, box_h), method=Image.LANCZOS, centering=focus)


def fit_poly(img: Image.Image, pb: PanelBox, page_canvas: Image.Image, focus: tuple[float, float]):
    x0, y0 = int(round(pb.x)), int(round(pb.y))
    w, h = int(round(pb.w)), int(round(pb.h))
    fitted = fit_rect(img, w, h, focus)
    poly = [(px - x0, py - y0) for px, py in pb.poly]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    page_canvas.paste(fitted, (x0, y0), mask)
    return x0, y0, w, h, poly


# ---------------------------------------------------------------------------
# page composition
# ---------------------------------------------------------------------------
def compose_page(work: dict, page: dict, edition: str, panel_loader, work_dir: Path,
                 placeholder: bool = False, font_overrides: dict | None = None) -> tuple[Image.Image, list[str]]:
    warnings: list[str] = []
    style = work.get("style", "story")
    fonts = FontBook(style, font_overrides or work.get("fonts_override"))
    cfg = fonts.cfg
    mono = bool(work.get("monochrome", True))
    border = int(work.get("panel_border", 5))
    page_img = Image.new("RGB", (PAGE_W, PAGE_H), (255, 255, 255))
    layout = page.get("layout", "yonkoma" if "strips" in page else "splash")
    boxes = compute_layout(layout)
    panels = [p for p, _, _ in iter_panels(page)]
    if len(panels) != len(boxes):
        raise ValueError(f"page {page['page']}: layout {layout} expects {len(boxes)} panels, name has {len(panels)}")
    for pb, panel in zip(boxes, panels):
        pid = panel["id"]
        bw, bh = max(1, int(round(pb.w))), max(1, int(round(pb.h)))
        img = panel_loader(panel)
        if img is None:
            if not placeholder:
                raise FileNotFoundError(f"missing panel art for {pid}")
            img = make_placeholder(panel, (bw, bh), page["page"])
            warnings.append(f"placeholder used for {pid}")
        img = normalize_art(img, mono)
        focus = panel.get("crop", work.get("default_crop", [0.5, 0.38]))
        focus = (float(focus[0]), float(focus[1]))
        if pb.poly:
            x0, y0, w, h, poly = fit_poly(img, pb, page_img, focus)
            if not pb.bleed:
                d = ImageDraw.Draw(page_img)
                pts = [(x0 + px, y0 + py) for px, py in poly]
                d.line(pts + [pts[0]], fill=(0, 0, 0), width=border, joint="curve")
        else:
            fitted = fit_rect(img, bw, bh, focus)
            page_img.paste(fitted, (int(round(pb.x)), int(round(pb.y))))
            if not pb.bleed:
                d = ImageDraw.Draw(page_img)
                d.rectangle((pb.x, pb.y, pb.x + pb.w - 1, pb.y + pb.h - 1), outline=(0, 0, 0), width=border)
        rect = (pb.x, pb.y, pb.w, pb.h)
        # procedural speed/focus lines, flash, glow, vignette (clipped to the panel mask)
        if panel.get("effects"):
            page_img = apply_effects(page_img, panel.get("effects"), pb)
        # diegetic text overlays (signs / papers / screens / stamps) rendered in code
        for ov in panel.get("overlays", []):
            draw_overlay(page_img, ov, rect, edition, fonts)
        # bubbles / captions (auto-dodge the panel's avoid_regions unless the bubble has its own)
        avoid = panel.get("avoid_regions")
        for b in panel.get("bubbles", []):
            b = dict(b)
            if avoid and "avoid" not in b:
                b["avoid"] = avoid
            draw_bubble(page_img, b, rect, edition, fonts)
        # sfx
        for s in panel.get("sfx", []):
            draw_sfx(page_img, s, rect, edition, fonts, default_scale=float(work.get("sfx_scale", 1.0)))
        # frame-level narration (drawn from panel key 'captions')
        for cap in panel.get("captions", []):
            cap = dict(cap)
            cap["type"] = "narration"
            if avoid and "avoid" not in cap:
                cap["avoid"] = avoid
            draw_bubble(page_img, cap, rect, edition, fonts)

    # page-level overlays / bubbles / sfx (straddling panels)
    for ov in page.get("overlays", []):
        draw_overlay(page_img, ov, (0, 0, PAGE_W, PAGE_H), edition, fonts)
    for b in page.get("bubbles", []):
        draw_bubble(page_img, b, (0, 0, PAGE_W, PAGE_H), edition, fonts)
    for s in page.get("sfx", []):
        draw_sfx(page_img, s, (0, 0, PAGE_W, PAGE_H), edition, fonts, default_scale=float(work.get("sfx_scale", 1.0)))

    # yonkoma strip headers
    if "strips" in page:
        headers = yonkoma_header_boxes()
        d = ImageDraw.Draw(page_img)
        for si, strip in enumerate(page["strips"]):
            hx, hy, hw, hh = headers[si]
            d.rectangle((hx, hy, hx + hw, hy + hh), fill=(255, 255, 255), outline=(0, 0, 0), width=3)
            title = strip.get("title_jp", "") if edition == "ja" else strip.get("title_zh") or strip.get("title_jp", "")
            if edition == "ja":
                # vertical or horizontal fit
                fs = 30
                f = fonts.font("jp_sfx", fs)
                if d.textlength(title, font=f) > hw - 24:
                    fs = 24
                    f = fonts.font("jp_sfx", fs)
                d.text((hx + hw / 2, hy + hh / 2), title, font=f, fill=(0, 0, 0), anchor="mm")
            else:
                fs = 30
                f = fonts.font("zh_dialogue", fs)
                if d.textlength(title, font=f) > hw - 24:
                    fs = 24
                    f = fonts.font("zh_dialogue", fs)
                d.text((hx + hw / 2, hy + hh / 2), title, font=f, fill=(0, 0, 0), anchor="mm")

    # chapter label / page number
    if page.get("chapter_label"):
        label = page["chapter_label"]
        f = fonts.font("jp_dialogue" if edition == "ja" else "zh_dialogue", 20)
        ImageDraw.Draw(page_img).text((PAGE_W - 46, PAGE_H - 28), label, font=f, fill=(90, 90, 90), anchor="rm")
    if work.get("show_folio", True):
        draw_folio(page_img, page["page"], fonts, edition)
    return page_img, warnings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--edition", default="both", choices=["ja", "zh", "both"])
    ap.add_argument("--placeholder", action="store_true")
    ap.add_argument("--pages", default="")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    work_dir = Path(args.work)
    work, name = load_work(work_dir)
    out_dir = Path(args.out) if args.out else work_dir / "pages"
    out_dir.mkdir(parents=True, exist_ok=True)
    editions = ["ja", "zh"] if args.edition == "both" else [args.edition]
    wanted = {int(x) for x in args.pages.split(",") if x.strip()} if args.pages else None
    for page in name["pages"]:
        if wanted and page["page"] not in wanted:
            continue
        for ed in editions:
            def loader(panel, _ed=ed):
                # prefer the Real-ESRGAN-upscaled panel when available (crisper print output)
                for sub in ("panels_hd", "panels"):
                    p = work_dir / sub / f"{panel['id']}.png"
                    if p.exists():
                        return Image.open(p)
                return None
            img, warns = compose_page(work, page, ed, loader, work_dir, placeholder=args.placeholder)
            suffix = "" if ed == "ja" else "_zh"
            p = out_dir / f"p{page['page']:02d}{suffix}.png"
            img.save(p, optimize=True)
            print("wrote", p, "warnings", len(warns))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
