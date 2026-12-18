# -*- coding: utf-8 -*-
"""Build per-character contact sheets across all panels (visual identity QA).

Usage:
  python tools/char_consistency.py --work works/<work> [--characters A,B] [--cols 6]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline.qa import iter_panels  # noqa: E402

FONT = ROOT / "fonts" / "LXGWWenKai-Regular.ttf"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--characters", default="")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--cell", type=int, default=300)
    args = ap.parse_args()
    wd = Path(args.work)
    if not wd.is_absolute():
        wd = ROOT / wd
    name = json.loads((wd / "name.json").read_text(encoding="utf-8"))
    wanted = {c.strip() for c in args.characters.split(",") if c.strip()}
    by_char: dict[str, list[tuple[str, Path, str]]] = {}
    for page in name["pages"]:
        for panel, _, _ in iter_panels(page):
            for c in panel.get("characters", []):
                if wanted and c not in wanted:
                    continue
                art = wd / "panels" / f"{panel['id']}.png"
                if art.exists():
                    by_char.setdefault(c, []).append((panel["id"], art, f"{panel.get('shot', '')}/{panel.get('angle', '')}"))
    qa = wd / "qa"
    qa.mkdir(exist_ok=True)
    try:
        font = ImageFont.truetype(str(FONT), 18)
    except Exception:
        font = ImageFont.load_default()
    for cid, items in sorted(by_char.items()):
        cell = args.cell
        cols = args.cols
        rows = (len(items) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell, rows * (cell + 28)), (242, 242, 242))
        d = ImageDraw.Draw(sheet)
        for i, (pid, art, tag) in enumerate(items):
            im = Image.open(art).convert("RGB")
            im.thumbnail((cell - 8, cell - 8), Image.LANCZOS)
            x = (i % cols) * cell
            y = (i // cols) * (cell + 28)
            sheet.paste(im, (x + (cell - im.width) // 2, y + 26 + (cell - 8 - im.height) // 2))
            d.text((x + 6, y + 3), f"{pid} {tag}", font=font, fill=(20, 20, 20))
        out = qa / f"char_{cid}.jpg"
        sheet.save(out, quality=88)
        print("wrote", out, f"({len(items)} panels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
