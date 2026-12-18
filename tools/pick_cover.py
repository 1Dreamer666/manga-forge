# -*- coding: utf-8 -*-
"""Pick a cover candidate and copy it to covers/cover_raw.png."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="work id, e.g. oneshot_lost")
    ap.add_argument("--candidate", type=int, required=True)
    args = ap.parse_args()
    wd = ROOT / "works" / args.work / "covers"
    matches = sorted((wd / "candidates").glob(f"cover_c{args.candidate}_s*.png"))
    if not matches:
        print("no cover candidate", args.candidate)
        return 1
    src = matches[0]
    dst = wd / "cover_raw.png"
    dst.write_bytes(src.read_bytes())
    print("picked", src.name, "->", dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
