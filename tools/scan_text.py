# -*- coding: utf-8 -*-
"""Detect AI-drawn bubbles / text blocks on raw panel art (v10 QA gate).

Uses MangaShot's comic-speech-bubble-detector (YOLO: text_bubble / text_free) and optionally
runs MangaOCR on each detected box to dump a readable snippet as evidence.
Raw generated panel art must have ZERO detections (all real text is typeset in code).

Usage:
  python tools/scan_text.py --work works/<work> [--candidates] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_MODEL = Path(r"F:\TEMP\anime\MangaShot\repo\models\detector\comic-speech-bubble-detector.pt")
DEFAULT_OCR = Path(r"F:\TEMP\anime\MangaShot\repo\models\ocr\manga-ocr-base")
CLASS_NAMES = {0: "text_bubble", 1: "text_free"}

_MODEL = None
_OCR = None


def get_model(model_path: str | None = None):
    global _MODEL
    if _MODEL is None:
        from ultralytics import YOLO
        _MODEL = YOLO(str(model_path or DEFAULT_MODEL))
    return _MODEL


def get_ocr(ocr_path: str | None = None):
    global _OCR
    if _OCR is None:
        from manga_ocr import MangaOcr
        _OCR = MangaOcr(pretrained_model_name_or_path=str(ocr_path or DEFAULT_OCR))
    return _OCR


def scan_image(path: Path, conf: float = 0.30, read_text: bool = True) -> list[dict]:
    model = get_model()
    res = model.predict(str(path), conf=conf, verbose=False)[0]
    hits = []
    if res.boxes is None:
        return hits
    img = None
    for b in res.boxes:
        xyxy = [float(v) for v in b.xyxy[0].tolist()]
        cid = int(b.cls[0])
        score = float(b.conf[0])
        hit = {"class": CLASS_NAMES.get(cid, str(cid)), "conf": round(score, 3),
               "box": [round(v, 1) for v in xyxy]}
        if read_text:
            try:
                if img is None:
                    img = Image.open(path).convert("RGB")
                x0, y0, x1, y1 = [int(max(0, v)) for v in xyxy]
                pad = 6
                crop = img.crop((max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)))
                hit["ocr"] = get_ocr()(crop).strip()
            except Exception as e:  # pragma: no cover
                hit["ocr_error"] = str(e)[:80]
        hits.append(hit)
    return hits


def iter_targets(work_dir: Path, candidates: bool = False, pages: bool = False):
    if candidates:
        for p in sorted((work_dir / "panels" / "candidates").glob("*.png")):
            yield p
    elif pages:
        for p in sorted((work_dir / "pages").glob("p[0-9][0-9]*.png")):
            yield p
    else:
        for p in sorted((work_dir / "panels").glob("*.png")):
            if p.parent.name != "candidates":
                yield p


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--candidates", action="store_true")
    ap.add_argument("--pages", action="store_true")
    ap.add_argument("--conf", type=float, default=0.30)
    ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    work_dir = Path(args.work)
    if not work_dir.is_absolute():
        work_dir = ROOT / work_dir
    report = {}
    flagged = 0
    total = 0
    for p in iter_targets(work_dir, args.candidates, args.pages):
        total += 1
        hits = scan_image(p, conf=args.conf, read_text=not args.no_ocr)
        if hits:
            flagged += 1
            report[p.name] = hits
            print(f"[FLAG] {p.name}: " + "; ".join(f"{h['class']} {h['conf']} {h.get('ocr', '')!r}" for h in hits))
    print(f"scanned {total} images, flagged {flagged}")
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
