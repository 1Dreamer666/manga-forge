# -*- coding: utf-8 -*-
"""Estimate panel statistics from manga pages (for reference analysis and QA).

Usage: python tools/analyze_panels.py <folder> [--out stats.json] [--overlay dir] [--min-share 0.012]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")


def detect_panels(path: Path, min_share: float = 0.012):
    img = cv2.imread(str(path))
    if img is None:
        return None
    h0, w0 = img.shape[:2]
    scale = 1000.0 / max(h0, w0)
    if scale < 1:
        img_s = cv2.resize(img, (int(w0 * scale), int(h0 * scale)), interpolation=cv2.INTER_AREA)
    else:
        img_s = img
    h, w = img_s.shape[:2]
    gray = cv2.cvtColor(img_s, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(img_s, cv2.COLOR_BGR2HSV)
    if float(hsv[:, :, 1].mean()) > 55.0:
        return None  # colour illustration / cover, not a B&W manga page
    # outside = near-white pixels connected to the image border
    white = (gray > 225).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(white, connectivity=4)
    border_labels = set(labels[0, :].tolist()) | set(labels[-1, :].tolist()) | set(labels[:, 0].tolist()) | set(labels[:, -1].tolist())
    border_labels.discard(0)
    outside = np.isin(labels, list(border_labels))
    candidate = (~outside).astype(np.uint8)
    # small opening to cut thin bridged lines (bubble outlines crossing gutters)
    k = max(3, int(round(min(h, w) * 0.004)) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k))
    candidate = cv2.morphologyEx(candidate, cv2.MORPH_OPEN, kernel)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(candidate, connectivity=4)
    page_area = h * w
    boxes = []
    for i in range(1, n2):
        x, y, bw, bh, area = st2[i]
        if area / page_area < min_share:
            continue
        # skip page-frame remnants (almost full page with thin border)
        if bw > 0.97 * w and bh > 0.97 * h:
            continue
        boxes.append({"x": int(x), "y": int(y), "w": int(bw), "h": int(bh), "area_share": round(float(area) / page_area, 4)})
    # reading order: group into tiers by vertical overlap, right-to-left inside a tier
    boxes.sort(key=lambda b: b["y"])
    tiers: list[list[dict]] = []
    for b in boxes:
        placed = False
        for t in tiers:
            ty0 = min(x["y"] for x in t)
            ty1 = max(x["y"] + x["h"] for x in t)
            overlap = min(ty1, b["y"] + b["h"]) - max(ty0, b["y"])
            if overlap > 0.5 * min(b["h"], ty1 - ty0):
                t.append(b)
                placed = True
                break
        if not placed:
            tiers.append([b])
    tiers.sort(key=lambda t: min(x["y"] for x in t))
    ordered = []
    for t in tiers:
        t.sort(key=lambda b: -b["x"])
        ordered.extend(t)
    for idx, b in enumerate(ordered, 1):
        b["order"] = idx
    return {"size": [w0, h0], "boxes": ordered, "tiers": len(tiers)}


def summarize(pages: dict, min_panels: int = 2):
    rows = []
    for name, info in pages.items():
        if not info:
            continue
        b = info["boxes"]
        if len(b) < min_panels:
            continue
        areas = [x["area_share"] for x in b]
        rows.append({
            "name": name,
            "panels": len(b),
            "tiers": info["tiers"],
            "dominant": max(areas),
            "mean_area": sum(areas) / len(areas),
            "max_over_mean": max(areas) / (sum(areas) / len(areas)),
        })
    if not rows:
        return {}
    agg = {
        "pages": len(rows),
        "panels_mean": round(float(np.mean([r["panels"] for r in rows])), 2),
        "panels_median": float(np.median([r["panels"] for r in rows])),
        "panels_min": min(r["panels"] for r in rows),
        "panels_max": max(r["panels"] for r in rows),
        "tiers_mean": round(float(np.mean([r["tiers"] for r in rows])), 2),
        "dominant_mean": round(float(np.mean([r["dominant"] for r in rows])), 3),
        "max_over_mean": round(float(np.mean([r["max_over_mean"] for r in rows])), 2),
        "pages_ge6": sum(1 for r in rows if r["panels"] >= 6),
    }
    hist = {}
    for r in rows:
        hist[r["panels"]] = hist.get(r["panels"], 0) + 1
    agg["panel_count_hist"] = dict(sorted(hist.items()))
    return {"aggregate": agg, "pages": rows}


def overlay(path: Path, info: dict, out: Path):
    img = cv2.imread(str(path))
    h0, w0 = img.shape[:2]
    scale = 1000.0 / max(h0, w0)
    if scale < 1:
        img = cv2.resize(img, (int(w0 * scale), int(h0 * scale)), interpolation=cv2.INTER_AREA)
    for b in info["boxes"]:
        cv2.rectangle(img, (b["x"], b["y"]), (b["x"] + b["w"], b["y"] + b["h"]), (0, 0, 255), 2)
        cv2.putText(img, str(b["order"]), (b["x"] + 6, b["y"] + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 0, 0), 2)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), img)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--out", default="")
    ap.add_argument("--overlay", default="")
    ap.add_argument("--min-share", type=float, default=0.012)
    ap.add_argument("--min-panels", type=int, default=2)
    args = ap.parse_args()
    folder = Path(args.folder)
    files = sorted([p for p in folder.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
    pages = {}
    for p in files:
        info = detect_panels(p, args.min_share)
        pages[p.name] = info
        if args.overlay and info:
            overlay(p, info, Path(args.overlay) / p.name)
    summary = summarize(pages, args.min_panels)
    print(folder.name, "pages", len(files), "usable", len(summary.get("pages", [])), summary.get("aggregate"))
    for r in summary.get("pages", []):
        print(f"  {r['name']}: panels={r['panels']} tiers={r['tiers']} dominant={r['dominant']:.2f} max/mean={r['max_over_mean']:.2f}")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({"folder": str(folder), **summary}, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
