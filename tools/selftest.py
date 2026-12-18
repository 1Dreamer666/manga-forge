# -*- coding: utf-8 -*-
"""CPU self-tests for layouts, wrapping, name validation and placeholder assembly."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.layout import PAGE_H, PAGE_W, SPECIAL_TEMPLATES, TEMPLATES, compute_layout  # noqa: E402
from pipeline.lettering import NO_LINE_START, wrap_horizontal, wrap_vertical  # noqa: E402
from pipeline.qa import validate_name  # noqa: E402
from pipeline.assemble import compose_page  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)
        print("FAIL", msg)


# 1) layout templates
for name, spec in TEMPLATES.items():
    boxes = compute_layout(name)
    want = sum(len(t["cols"]) for t in spec["tiers"])
    check(len(boxes) == want, f"{name}: expected {want}, got {len(boxes)}")
    for b in boxes:
        check(b.x >= -1 and b.y >= -1 and b.x + b.w <= PAGE_W + 1 and b.y + b.h <= PAGE_H + 1, f"{name}: box out of page")
    # no overlap between any pair
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            ox = min(a.x + a.w, b.x + b.w) - max(a.x, b.x)
            oy = min(a.y + a.h, b.y + b.h) - max(a.y, b.y)
            check(not (ox > 1 and oy > 1), f"{name}: boxes {i} and {j} overlap")
for name, spec in SPECIAL_TEMPLATES.items():
    boxes = compute_layout(name)
    check(len(boxes) == len(spec["panels"]), f"{name}: panel count mismatch")

# 2) wrapping invariants
for text, mc in [("嗷嗷嗷！！怕了吗！！", 3), ("うるさい！！ソウタ！！ごめん！！", 4), ("これはテストです。", 2)]:
    lines = wrap_horizontal(text, mc)
    check("".join(lines) == text, f"wrap_horizontal lost chars: {text}")
    for ln in lines[1:]:
        check(ln[0] not in NO_LINE_START, f"wrap_horizontal bad line start: {ln}")
    cols = wrap_vertical(text, mc)
    check("".join(cols) == text, f"wrap_vertical lost chars: {text}")
    for c in cols[1:]:
        check(c[0] not in NO_LINE_START, f"wrap_vertical bad column start: {c}")

# 3) works: name validation + placeholder assembly of page 1
for wd in sorted((ROOT / "works").iterdir()):
    if not (wd / "work.json").exists():
        continue
    work = json.loads((wd / "work.json").read_text(encoding="utf-8"))
    name = json.loads((wd / "name.json").read_text(encoding="utf-8"))
    rep = validate_name(work, name)
    check(not rep["errors"], f"{wd.name}: name errors {rep['errors'][:3]}")
    for ed in ("ja", "zh"):
        img, warns = compose_page(work, name["pages"][0], ed, lambda p: None, wd, placeholder=True)
        check(img.size == (PAGE_W, PAGE_H), f"{wd.name}: page size")

print("selftest done; failures:", len(fails))
sys.exit(1 if fails else 0)
