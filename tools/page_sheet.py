# -*- coding: utf-8 -*-
"""Build one compact comparison sheet per page: rows = panels, cols = candidates."""
import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--page", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cell-w", type=int, default=440)
    ap.add_argument("--cols", type=int, default=2)
    args = ap.parse_args()
    wd = ROOT / "works" / args.work
    cdir = wd / "panels" / "candidates"
    prefix = f"p{args.page:02d}_"
    groups: dict[str, list[tuple[int, Path]]] = {}
    for p in sorted(cdir.glob(f"{prefix}*.png")):
        m = re.match(rf"{prefix}(\d+)_c(\d+)_s(\d+)\.png$", p.name)
        if not m:
            continue
        gid = f"{prefix}{m.group(1)}"
        groups.setdefault(gid, []).append((int(m.group(2)), p))
    if not groups:
        print("no candidates")
        return 1
    cell_w = args.cell_w
    pad = 8
    label_h = 26
    rows = []
    for gid in sorted(groups):
        items = sorted(groups[gid])
        ims = []
        for ci, path in items:
            im = Image.open(path).convert("RGB")
            h = int(im.height * cell_w / im.width)
            im = im.resize((cell_w, h), Image.LANCZOS)
            ims.append((ci, path, im))
        row_h = max(im.height for _, _, im in ims) + label_h
        rows.append((gid, ims, row_h))
    cols = max(args.cols, max(len(v) for v in groups.values()))
    W = cols * cell_w + (cols + 1) * pad
    H = sum(r[2] + pad for r in rows) + pad
    sheet = Image.new("RGB", (W, H), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    y = pad
    for gid, ims, row_h in rows:
        for idx, (ci, path, im) in enumerate(ims):
            x = pad + idx * (cell_w + pad)
            sheet.paste(im, (x, y + label_h))
            draw.text((x + 4, y + 3), f"{gid}  c{ci}", fill=(10, 10, 10), font=font)
        y += row_h + pad
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out, quality=90)
    print("wrote", args.out, sheet.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
