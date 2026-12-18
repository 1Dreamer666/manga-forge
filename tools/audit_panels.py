# -*- coding: utf-8 -*-
"""v10 automated panel audit: text/bubble scan, duplicate hash, resolution, sharpness, contact facts.

Usage:
  python tools/audit_panels.py --work works/<work> [--candidates] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.scan_text import scan_image  # noqa: E402


def dhash(img: Image.Image, hash_size: int = 8) -> int:
    img = img.convert("L").resize((hash_size + 1, hash_size), Image.LANCZOS)
    a = np.asarray(img, dtype=np.int16)
    bits = 0
    for v in (a[:, 1:] > a[:, :-1]).flatten():
        bits = (bits << 1) | int(v)
    return bits


def sharpness(path: Path) -> float:
    g = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if g is None:
        return 0.0
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--candidates", action="store_true")
    ap.add_argument("--json", default="")
    ap.add_argument("--no-text", action="store_true")
    args = ap.parse_args()
    work_dir = Path(args.work)
    if not work_dir.is_absolute():
        work_dir = ROOT / work_dir
    if args.candidates:
        files = sorted((work_dir / "panels" / "candidates").glob("*.png"))
    else:
        files = sorted(p for p in (work_dir / "panels").glob("*.png") if p.is_file())
    hashes = {}
    rows = []
    for p in files:
        im = Image.open(p)
        w, h = im.size
        row = {"file": p.name, "w": w, "h": h, "mp": round(w * h / 1e6, 2),
               "sharp": round(sharpness(p), 1)}
        if not args.no_text:
            hits = scan_image(p, read_text=False)
            row["text_hits"] = [(h["class"], h["conf"]) for h in hits]
        hashes[p.name] = dhash(im)
        rows.append(row)
    # near duplicates
    names = list(hashes)
    dups = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            d = bin(hashes[names[i]] ^ hashes[names[j]]).count("1")
            if d <= 4:
                dups.append((names[i], names[j], d))
    flagged = [r for r in rows if r.get("text_hits")]
    small = [r for r in rows if min(r["w"], r["h"]) < 448]
    blur = [r for r in rows if r["sharp"] < 12.0]
    report = {"work": work_dir.name, "count": len(rows), "text_flagged": flagged,
              "small": small, "blurry": blur, "near_duplicates": dups}
    for r in flagged:
        print(f"[TEXT] {r['file']}: {r['text_hits']}")
    for r in small:
        print(f"[SMALL] {r['file']}: {r['w']}x{r['h']}")
    for r in blur[:15]:
        print(f"[BLUR?] {r['file']}: sharp={r['sharp']}")
    for d in dups:
        print(f"[DUP] {d}")
    print(f"audited {len(rows)} images: text={len(flagged)} small={len(small)} blur={len(blur)} dups={len(dups)}")
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
