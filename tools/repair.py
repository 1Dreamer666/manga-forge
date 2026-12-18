# -*- coding: utf-8 -*-
"""Targeted image repair with MOSS-Image Edit (keep composition, edit only what is asked).

Usage:
  python tools/repair.py --src panel.png --out fixed.png --instruction "Remove all text..."
  python tools/repair.py --src panel.png --out fixed.png --instruction "..." --ref refs/A_sheet.png
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline.comfy import Comfy, moss_edit  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--instruction", required=True)
    ap.add_argument("--negative", default="lowres, blurry, distorted, extra people, extra fingers, text, watermark, jpeg artifacts")
    ap.add_argument("--ref", action="append", default=[], help="extra reference images (optional, can repeat)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--steps", type=int, default=30)
    ap.add_argument("--cfg", type=float, default=4.0)
    ap.add_argument("--mp", type=float, default=1.0)
    ap.add_argument("--format", default="Moss-Image-Edit")
    ap.add_argument("--comfy", default="http://127.0.0.1:8001")
    args = ap.parse_args()
    c = Comfy(args.comfy)
    src_name = c.upload(args.src)
    ref_names = [c.upload(r) for r in args.ref]
    graph = moss_edit(args.instruction, args.negative, ref_names, 1024, 1024, args.seed, steps=args.steps,
                      cfg=args.cfg, edit_format=args.format, reference_image=src_name, megapixels=args.mp)
    t0 = time.time()
    print("[moss] editing", Path(args.src).name, "->", args.out, flush=True)
    c.run(graph, args.out, timeout=3600)
    print(f"[moss] done {round(time.time() - t0, 1)}s -> {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
