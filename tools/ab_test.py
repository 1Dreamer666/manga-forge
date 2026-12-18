# -*- coding: utf-8 -*-
"""A/B test generation quality/speed settings on an existing panel prompt (v10).

Usage:
  python tools/ab_test.py --work works/oneshot_lost --id p01_01 --out D:/.../v10_ab
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline.comfy import Comfy, even_aspect_pick, krea_t2i_batch  # noqa: E402
from pipeline.generate import Generator, iter_panels_with_boxes  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--id", required=True)
    ap.add_argument("--out", default=r"D:\Datum\TEMPDIR\opencode\forge_tests\v10_ab")
    ap.add_argument("--preset", default="quality")
    args = ap.parse_args()
    wd = Path(args.work)
    if not wd.is_absolute():
        wd = ROOT / wd
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    g = Generator(wd, "http://127.0.0.1:8001")
    panel = box = None
    idx = 0
    for p, b, page in iter_panels_with_boxes(g.name, g.work):
        if p["id"] == args.id:
            panel, box, idx = p, b, idx
            break
        idx += 1
    if panel is None:
        print("panel not found")
        return 1
    prompt = g.build_panel_prompt(panel, [], [])
    neg = g.work.get("negative", "")
    variants = [
        # name, mp, steps, lora, lora_strength
        ("A_base_036mp_6st", 0.36, 6, "", 0.0),
        ("B_050mp_8st", 0.50, 8, "", 0.0),
        ("C_072mp_9st", 0.72, 9, "", 0.0),
        ("D_090mp_10st", 0.90, 10, "", 0.0),
        ("E_colorfix_070_050mp_8st", 0.50, 8, "krea2_manga_colorize_fix.safetensors", 0.7),
        ("F_v4nsoul_055_050mp_8st", 0.50, 8, "krea2_anime_v4nsoul.safetensors", 0.55),
    ]
    c = Comfy("http://127.0.0.1:8001")
    results = []
    # group by lora (krea_t2i_batch applies one LoRA per graph)
    by_lora: dict[str, list] = {}
    for v in variants:
        by_lora.setdefault(v[3], []).append(v)
    for lora, group in by_lora.items():
        jobs = []
        meta = []
        for i, (name, mp, steps, lname, lstr) in enumerate(group):
            w, h = even_aspect_pick(box.w, box.h, megapixels=mp)
            pr = prompt
            if "v4nsoul" in lname:
                pr = pr.rstrip(". ") + ". in the style of V4NSOUL, 2d, drawing, anime."
            job = {"prompt": pr, "negative": neg, "width": w, "height": h, "seed": 12345,
                   "steps": steps, "prefix": f"ab_{args.id}_{name}", "lora": lname,
                   "lora_strength": lstr}
            jobs.append(job)
            meta.append((name, w, h, steps))
        graph, save_map = krea_t2i_batch(jobs)
        save_nodes = {}
        for nid, ji in save_map.items():
            save_nodes[nid] = out / f"{args.id}_{jobs[ji]['prefix'].split('_', 2)[-1]}.png"
        t0 = time.time()
        print(f"[ab] group lora={lora or 'none'} images={len(jobs)}", flush=True)
        c.run_multi(graph, save_nodes, timeout=7200)
        elapsed = round(time.time() - t0, 1)
        print(f"  done {elapsed}s ({round(elapsed/len(jobs),1)}s/img)", flush=True)
        for (name, w, h, steps), (nid, path) in zip(meta, save_nodes.items()):
            results.append({"name": name, "w": w, "h": h, "steps": steps, "lora": lora,
                            "seconds_total_group": elapsed, "file": path.name})
    (out / f"{args.id}_ab.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    # contact sheet
    cell_w, cell_h = 520, 560
    cols = 2
    rows = (len(results) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * (cell_h + 26)), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(str(ROOT / "fonts" / "LXGWWenKai-Regular.ttf"), 18)
    except Exception:
        font = ImageFont.load_default()
    for i, r in enumerate(results):
        im = Image.open(out / r["file"]).convert("RGB")
        im.thumbnail((cell_w - 10, cell_h - 10), Image.LANCZOS)
        x = (i % cols) * cell_w
        y = (i // cols) * (cell_h + 26)
        sheet.paste(im, (x + (cell_w - im.width) // 2, y + 24 + (cell_h - im.height) // 2))
        d.text((x + 6, y + 3), f"{r['name']} {r['w']}x{r['h']} {r['steps']}st", font=font, fill=(20, 20, 20))
    sheet.save(out / f"{args.id}_ab_sheet.jpg", quality=88)
    print("sheet:", out / f"{args.id}_ab_sheet.jpg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
