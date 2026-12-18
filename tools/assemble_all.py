# -*- coding: utf-8 -*-
"""Parallel page assembly: one subprocess per (work, page) with edition=both."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_page(work_dir: Path, page: int, edition: str) -> tuple[str, int, float, str]:
    t0 = time.time()
    cmd = [sys.executable, "-X", "utf8", "-m", "pipeline.assemble", "--work", str(work_dir),
           "--edition", edition, "--pages", str(page)]
    r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    return f"{work_dir.name}:p{page:02d}", r.returncode, round(time.time() - t0, 1), out.strip().splitlines()[-1] if out.strip() else ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--works", default="oneshot_lost,serial_tuesday")
    ap.add_argument("--edition", default="both", choices=["ja", "zh", "both"])
    ap.add_argument("--pages", default="", help="comma separated; default all")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    wanted = {int(x) for x in args.pages.split(",") if x.strip()} if args.pages else None
    jobs = []
    for wid in [x.strip() for x in args.works.split(",") if x.strip()]:
        wd = ROOT / "works" / wid
        d = json.loads((wd / "name.json").read_text(encoding="utf-8"))
        for pg in d["pages"]:
            n = pg["page"]
            if wanted and n not in wanted:
                continue
            jobs.append((wd, n, args.edition))
    t0 = time.time()
    fails = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(run_page, *j) for j in jobs]
        for f in as_completed(futs):
            name, code, sec, last = f.result()
            print(f"[{ 'ok' if code == 0 else 'FAIL' }] {name} {sec}s | {last}", flush=True)
            if code != 0:
                fails += 1
    print(f"assembled {len(jobs)} page-pairs in {round(time.time()-t0,1)}s, failures={fails}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
