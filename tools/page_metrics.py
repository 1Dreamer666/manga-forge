# -*- coding: utf-8 -*-
"""Report name.json structural metrics vs the classic reference profile (v10).

Usage: python tools/page_metrics.py --work works/<work> [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline.qa import iter_panels, layout_stats, validate_name  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    wd = Path(args.work)
    if not wd.is_absolute():
        wd = ROOT / wd
    work = json.loads((wd / "work.json").read_text(encoding="utf-8"))
    name = json.loads((wd / "name.json").read_text(encoding="utf-8"))
    rep = validate_name(work, name)
    m = rep["metrics"]
    print(f"== {wd.name} ({work.get('title_jp')}) ==")
    print(json.dumps(m, ensure_ascii=False, indent=1))
    rows = []
    for page in name["pages"]:
        st = layout_stats(page)
        rows.append({"page": page["page"], "layout": page.get("layout"), "role": page.get("page_role"),
                     "panels": st["panels"], "dominant": st["dominant"], "max_over_mean": st["max_over_mean"],
                     "slant": st.get("slant_panels", 0), "bleed": st.get("bleed_panels", 0),
                     "scene": page.get("scene")})
    print("page table:")
    for r in rows:
        print(f"  p{r['page']:02d} {str(r['layout']):18s} role={str(r['role']):10s} n={r['panels']} "
              f"dom={r['dominant']:.2f} m/m={r['max_over_mean']:.2f} slant={r['slant']} bleed={r['bleed']}")
    if args.json:
        Path(args.json).write_text(json.dumps({"metrics": m, "pages": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
