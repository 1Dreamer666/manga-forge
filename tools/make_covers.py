# -*- coding: utf-8 -*-
"""Overlay titles on generated cover art for both editions."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.layout import PAGE_H, PAGE_W  # noqa: E402
from pipeline.lettering import FONT_DIR  # noqa: E402


def font(name: str, size: int):
    return ImageFont.truetype(str(FONT_DIR / name), size)


def fit_text(draw, text, font_name, size, max_w):
    while size > 40:
        f = font(font_name, size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 6
    return font(font_name, size)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    args = ap.parse_args()
    wd = Path(args.work)
    work = json.loads((wd / "work.json").read_text(encoding="utf-8"))
    raw = wd / "covers" / "cover_raw.png"
    if not raw.exists():
        print("no cover_raw.png yet")
        return 1
    base = ImageOps.fit(Image.open(raw).convert("RGB"), (PAGE_W, PAGE_H), method=Image.LANCZOS, centering=(0.5, 0.45))
    for ed, title, jp_font, zh_font in (
        ("ja", work.get("title_jp", ""), "MochiyPopOne-Regular.ttf" if work.get("style") == "yonkoma" else "ZenAntique-Regular.ttf", None),
        ("zh", work.get("title_zh", ""), None, "LXGWWenKai-Regular.ttf"),
    ):
        img = base.copy().convert("RGBA")
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        # translucent title panel at the top
        d.rounded_rectangle((60, 50, PAGE_W - 60, 330), radius=28, fill=(255, 255, 255, 205), outline=(20, 20, 20, 255), width=5)
        fname = jp_font if ed == "ja" else zh_font
        f = fit_text(d, title, fname, 118, PAGE_W - 220)
        bbox = d.textbbox((PAGE_W // 2, 165), title, font=f, anchor="mm")
        d.text((PAGE_W // 2, 165), title, font=f, fill=(15, 15, 15, 255), anchor="mm")
        sub = "manga-forge original" if ed == "ja" else "manga-forge 原创漫画"
        f2 = font("LXGWWenKai-Regular.ttf" if ed == "zh" else "ZenAntique-Regular.ttf", 30)
        d.text((PAGE_W // 2, 282), sub, font=f2, fill=(70, 70, 70, 255), anchor="mm")
        img = Image.alpha_composite(img, overlay).convert("RGB")
        out = wd / "covers" / f"cover_{ed}.png"
        img.save(out, optimize=True)
        print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
