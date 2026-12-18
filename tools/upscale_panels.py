# -*- coding: utf-8 -*-
"""Upscale picked panels with Real-ESRGAN (anime 6B) through ComfyUI.

Reads panels/<id>.png, writes panels_hd/<id>.png at 2x the original dimensions.
pipeline.assemble automatically prefers panels_hd/ when present.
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


def upscale_graph(image_name: str, model_name: str, prefix: str) -> dict:
    return {
        "load": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "model": {"class_type": "UpscaleModelLoader", "inputs": {"model_name": model_name}},
        "up": {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["model", 0], "image": ["load", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["up", 0], "filename_prefix": prefix}},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="work id or path, e.g. oneshot_lost")
    ap.add_argument("--pages", default="", help="comma separated page numbers; default all picked panels")
    ap.add_argument("--only", default="", help="comma separated panel ids")
    ap.add_argument("--model", default="RealESRGAN_x4plus_anime_6B.pth")
    ap.add_argument("--out-factor", type=float, default=2.0, help="final scale relative to original panel (model is 4x)")
    ap.add_argument("--url", default="http://127.0.0.1:8001")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    work_dir = Path(args.work)
    if not work_dir.is_absolute():
        work_dir = ROOT / "works" / args.work
    name = json.loads((work_dir / "name.json").read_text(encoding="utf-8"))
    wanted_pages = {int(x) for x in args.pages.split(",") if x.strip()} if args.pages else None
    wanted_ids = {x.strip() for x in args.only.split(",") if x.strip()}
    out_dir = work_dir / "panels_hd"
    out_dir.mkdir(exist_ok=True)
    log_path = work_dir / "upscale_log.jsonl"
    tmp_dir = Path(tempfile.gettempdir()) / "manga_forge_upscale"
    tmp_dir.mkdir(exist_ok=True)

    ids: list[str] = []
    for page in name["pages"]:
        if wanted_pages and page["page"] not in wanted_pages:
            continue
        for strip in page.get("strips", []):
            for p in strip["panels"]:
                ids.append(p["id"])
        for p in page.get("panels", []):
            ids.append(p["id"])
    c = Comfy(args.url)
    done = 0
    for pid in ids:
        if wanted_ids and pid not in wanted_ids:
            continue
        src = work_dir / "panels" / f"{pid}.png"
        if not src.exists():
            print("skip (no picked panel)", pid)
            continue
        dst = out_dir / f"{pid}.png"
        if dst.exists() and not args.force:
            print("skip (exists)", pid)
            continue
        if args.dry_run:
            print(f"[dry upscale] {pid} {Image.open(src).size} -> x{args.out_factor:g}")
            continue
        t0 = time.time()
        try:
            up_name = c.upload(src, subfolder="mangaforge_hd")
            graph = upscale_graph(up_name, args.model, f"hd_{work_dir.name}_{pid}")
            tmp_out = tmp_dir / f"{pid}_x4.png"
            c.run(graph, tmp_out, save_node="save", timeout=1200)
            with Image.open(tmp_out) as im:
                im = im.convert("RGB")
                w = int(round(src_w := Image.open(src).width * args.out_factor))
                h = int(round(Image.open(src).height * args.out_factor))
                if im.size != (w, h):
                    im = im.resize((w, h), Image.LANCZOS)
                im.save(dst, optimize=True)
        except (ComfyError, TimeoutError, OSError) as exc:
            print("ERROR", pid, type(exc).__name__, str(exc)[:300])
            continue
        elapsed = round(time.time() - t0, 1)
        print(f"upscaled {pid}: {Image.open(src).size} -> {Image.open(dst).size} in {elapsed}s", flush=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": pid, "source": f"panels/{pid}.png", "output": f"panels_hd/{pid}.png",
                                 "model": args.model, "out_factor": args.out_factor, "seconds": elapsed},
                                ensure_ascii=False) + "\n")
        done += 1
    print("done", done)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
