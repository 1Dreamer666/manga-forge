# -*- coding: utf-8 -*-
"""Compile assembled pages into PDFs (one per edition), optionally with book furniture pages.

Order: cover -> book_title -> pages -> book_credits -> book_afterword.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--no-book", action="store_true", help="only cover + pages (legacy behavior)")
    args = ap.parse_args()
    wd = Path(args.work)
    work = json.loads((wd / "work.json").read_text(encoding="utf-8"))
    out = wd / "out"
    out.mkdir(exist_ok=True)
    for ed, suffix in (("ja", ""), ("zh", "_zh")):
        files = sorted((wd / "pages").glob(f"p[0-9][0-9]{suffix}.png"))
        if not files:
            continue
        cover = wd / "covers" / f"cover_{ed}.png"
        imgs = []
        if cover.exists():
            imgs.append(Image.open(cover).convert("RGB"))
        book = wd / "book"
        if not args.no_book and (book / f"book_title_{ed}.png").exists():
            imgs.append(Image.open(book / f"book_title_{ed}.png").convert("RGB"))
        imgs += [Image.open(f).convert("RGB") for f in files]
        if not args.no_book and (book / f"book_credits_{ed}.png").exists():
            imgs.append(Image.open(book / f"book_credits_{ed}.png").convert("RGB"))
        if not args.no_book and (book / f"book_afterword_{ed}.png").exists():
            imgs.append(Image.open(book / f"book_afterword_{ed}.png").convert("RGB"))
        pdf = out / f"{work['work_id']}_{ed}.pdf"
        imgs[0].save(pdf, "PDF", resolution=144.0, save_all=True, append_images=imgs[1:])
        print("wrote", pdf, len(imgs), "pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
