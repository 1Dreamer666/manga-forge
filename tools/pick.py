# -*- coding: utf-8 -*-
"""Pick a candidate image as the final panel art (or copy first candidates).

Usage:
  python tools/pick.py --work works/serial_tuesday --id p01_01 --candidate 1
  python tools/pick.py --work works/serial_tuesday --all-first
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


def candidates(work_dir: Path, pid: str) -> list[Path]:
    return sorted((work_dir / "panels" / "candidates").glob(f"{pid}_c*_s*.png"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--id", default="")
    ap.add_argument("--candidate", type=int, default=0)
    ap.add_argument("--note", default="", help="why this candidate was chosen (stored in picks.jsonl)")
    ap.add_argument("--all-first", action="store_true")
    args = ap.parse_args()
    wd = Path(args.work)
    if args.all_first:
        n = 0
        for first in sorted((wd / "panels" / "candidates").glob("*_c0_s*.png")):
            pid = first.name.split("_c0_s")[0]
            dst = wd / "panels" / f"{pid}.png"
            shutil.copyfile(first, dst)
            n += 1
        print("copied first candidates:", n)
        return 0
    if not args.id:
        print("need --id or --all-first")
        return 2
    cands = candidates(wd, args.id)
    if not cands:
        print("no candidates for", args.id)
        return 1
    idx = max(0, min(args.candidate, len(cands) - 1))
    dst = wd / "panels" / f"{args.id}.png"
    shutil.copyfile(cands[idx], dst)
    rec = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"), "id": args.id,
           "candidate": idx, "src": cands[idx].name, "note": args.note,
           "candidates": [c.name for c in cands]}
    with (wd / "picks.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"picked {cands[idx].name} -> {dst.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
