# -*- coding: utf-8 -*-
"""Build QA contact sheets: panels per page, candidate rows, and page thumbnails."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.qa import iter_panels  # noqa: E402

FONT = Path(__file__).resolve().parent.parent / "fonts" / "LXGWWenKai-Regular.ttf"


def load_font(size: int):
    try:
        return ImageFont.truetype(str(FONT), size)
    except Exception:
        return ImageFont.load_default()


def thumb(img: Image.Image, w: int, h: int) -> Image.Image:
    img = img.convert("RGB")
    img.thumbnail((w, h), Image.LANCZOS)
    return img


def candidates_sheet(work_dir: Path, pid: str, out: Path, max_w: int = 360) -> None:
    cands = sorted((work_dir / "panels" / "candidates").glob(f"{pid}_c*_s*.png"))
    if not cands:
        return
    imgs = [Image.open(c) for c in cands]
    tw = max_w
    th = int(max_w * 1.25)
    sheet = Image.new("RGB", (tw * len(imgs) + 12 * (len(imgs) + 1), th + 46), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    f = load_font(18)
    for i, (c, im) in enumerate(zip(cands, imgs)):
        t = thumb(im, tw, th)
        x = 12 + i * (tw + 12)
        sheet.paste(t, (x + (tw - t.width) // 2, 34 + (th - t.height) // 2))
        label = f"{pid} #{i}  {c.name.split('_s')[-1][:-4]}"
        d.text((x + 4, 6), label, font=f, fill=(20, 20, 20))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--candidates", action="store_true")
    ap.add_argument("--pages", action="store_true")
    args = ap.parse_args()
    wd = Path(args.work)
    name = json.loads((wd / "name.json").read_text(encoding="utf-8"))
    qa = wd / "qa"
    qa.mkdir(exist_ok=True)
    # 1) per page final panel sheet
    for page in name["pages"]:
        panels = [p for p, _, _ in iter_panels(page)]
        imgs = []
        for p in panels:
            fp = wd / "panels" / f"{p['id']}.png"
            if fp.exists():
                imgs.append((p, Image.open(fp)))
        if not imgs:
            continue
        cols = min(3, len(imgs))
        rows = (len(imgs) + cols - 1) // cols
        cw, ch = 430, 470
        sheet = Image.new("RGB", (cw * cols, ch * rows), (240, 240, 240))
        d = ImageDraw.Draw(sheet)
        f = load_font(17)
        for i, (p, im) in enumerate(imgs):
            t = thumb(im, cw - 16, ch - 46)
            x = (i % cols) * cw
            y = (i // cols) * ch
            sheet.paste(t, (x + (cw - t.width) // 2, y + 34 + (ch - 46 - t.height) // 2))
            d.text((x + 8, y + 6), f"{p['id']}  {p.get('shot')}/{p.get('angle')}", font=f, fill=(0, 0, 0))
        sheet.save(qa / f"panels_p{page['page']:02d}.jpg", quality=88)
    # 2) candidate rows
    if args.candidates:
        for page in name["pages"]:
            for p, _, _ in iter_panels(page):
                cs = list((wd / "panels" / "candidates").glob(f"{p['id']}_c*_s*.png"))
                if len(cs) > 1:
                    candidates_sheet(wd, p["id"], qa / "candidates" / f"{p['id']}.jpg")
    # 3) pages thumbnails
    if args.pages:
        for ed, suffix in (("ja", ""), ("zh", "_zh")):
            files = sorted((wd / "pages").glob(f"p[0-9][0-9]{suffix}.png"))
            if not files:
                continue
            tw, th, cols = 280, 400, 5
            rows = (len(files) + cols - 1) // cols
            sheet = Image.new("RGB", (tw * cols, th * rows), (235, 235, 235))
            d = ImageDraw.Draw(sheet)
            for i, fp in enumerate(files):
                t = thumb(Image.open(fp), tw - 8, th - 24)
                x = (i % cols) * tw
                y = (i // cols) * th
                sheet.paste(t, (x + (tw - t.width) // 2, y + 20))
                d.text((x + 6, y + 2), fp.stem, font=load_font(15), fill=(0, 0, 0))
            sheet.save(qa / f"pages_{ed}.jpg", quality=86)
    print("qa sheets written to", qa)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
