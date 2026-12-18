# -*- coding: utf-8 -*-
"""Batch Real-ESRGAN 2x upscale of all picked panels missing an HD copy, in ONE ComfyUI prompt.

One shared UpscaleModelLoader; one LoadImage -> ImageUpscaleWithModel -> SaveImage branch per panel.
Avoids queue races with running generation jobs and model reloads.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image  # noqa: E402
from pipeline.comfy import Comfy, ComfyError  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--works", default="oneshot_lost,serial_tuesday")
    ap.add_argument("--model", default="RealESRGAN_x4plus_anime_6B.pth")
    ap.add_argument("--url", default="http://127.0.0.1:8001")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="", help="comma separated work:panel ids")
    ap.add_argument("--out-factor", type=float, default=2.0)
    args = ap.parse_args()

    only = {x.strip() for x in args.only.split(",") if x.strip()}
    tmp_dir = Path(tempfile.gettempdir()) / "manga_forge_upscale_batch"
    tmp_dir.mkdir(exist_ok=True)
    c = Comfy(args.url)
    jobs = []
    for wid in [x.strip() for x in args.works.split(",") if x.strip()]:
        wd = ROOT / "works" / wid
        name = json.loads((wd / "name.json").read_text(encoding="utf-8"))
        for pg in name["pages"]:
            page_panels = list(pg.get("panels", []))
            for strip in pg.get("strips", []):
                page_panels.extend(strip.get("panels", []))
            for pn in page_panels:
                pid = pn["id"]
                if only and f"{wid}:{pid}" not in only and pid not in only:
                    continue
                src = wd / "panels" / f"{pid}.png"
                dst = wd / "panels_hd" / f"{pid}.png"
                if not src.exists():
                    continue
                if dst.exists() and not args.force:
                    continue
                jobs.append({"work": wid, "pid": pid, "src": src, "dst": dst})
    if not jobs:
        print("nothing to upscale")
        return 0
    t0 = time.time()
    graph: dict = {"model": {"class_type": "UpscaleModelLoader", "inputs": {"model_name": args.model}}}
    save_nodes: dict[str, Path] = {}
    for i, j in enumerate(jobs):
        upname = c.upload(j["src"], subfolder=f"mf_hd_{j['work']}")
        graph[f"load_{i}"] = {"class_type": "LoadImage", "inputs": {"image": upname}}
        graph[f"up_{i}"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["model", 0], "image": [f"load_{i}", 0]}}
        graph[f"save_{i}"] = {"class_type": "SaveImage", "inputs": {"images": [f"up_{i}", 0], "filename_prefix": f"hdb_{j['work']}_{j['pid']}"}}
        save_nodes[f"save_{i}"] = tmp_dir / f"{j['work']}_{j['pid']}_x4.png"
    print(f"[hd batch] {len(jobs)} panels: " + ", ".join(f"{j['work']}:{j['pid']}" for j in jobs), flush=True)
    try:
        c.run_multi(graph, save_nodes, timeout=2400, poll=2.0)
    except (ComfyError, TimeoutError, OSError) as exc:
        print("ERROR", type(exc).__name__, str(exc)[:500])
        return 1
    for i, j in enumerate(jobs):
        try:
            with Image.open(save_nodes[f"save_{i}"]) as im:
                im = im.convert("RGB")
                with Image.open(j["src"]) as s:
                    w, h = int(round(s.width * args.out_factor)), int(round(s.height * args.out_factor))
                if im.size != (w, h):
                    im = im.resize((w, h), Image.LANCZOS)
                j["dst"].parent.mkdir(exist_ok=True)
                im.save(j["dst"], compress_level=1)
            print(f"  hd {j['work']}:{j['pid']} -> {j['dst'].name} {Image.open(j['dst']).size}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print("  ERROR saving", j, type(exc).__name__, str(exc)[:200])
    print(f"[hd batch] done {len(jobs)} in {round(time.time() - t0, 1)}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
