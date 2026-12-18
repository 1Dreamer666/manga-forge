# -*- coding: utf-8 -*-
"""Name validation and automated quality checks for manga-forge."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.layout import compute_layout, panel_count  # noqa: E402

SHOTS = {"wide", "medium", "close", "reaction", "detail", "insert", "splash"}
ANGLES = {"eye", "low", "high", "dutch", "over_shoulder", "top", "worm"}


def iter_panels(page: dict):
    if "strips" in page:
        for si, strip in enumerate(page["strips"]):
            for pi, p in enumerate(strip["panels"]):
                yield p, si, pi
    else:
        for pi, p in enumerate(page.get("panels", [])):
            yield p, 0, pi


def _text_len(s: str) -> int:
    return len("".join(ch for ch in s if not ch.isspace()))


def layout_stats(page: dict) -> dict:
    layout = page.get("layout", "yonkoma" if "strips" in page else "splash")
    boxes = compute_layout(layout)
    areas = [(b.w * b.h) / (1400 * 2000) for b in boxes]
    tiers = len({b.tier for b in boxes})
    slant = 0
    for b in boxes:
        if b.poly:
            xs = {round(x, 1) for x, _ in b.poly}
            ys = {round(y, 1) for _, y in b.poly}
            if len(xs) > 2 or len(ys) > 2:
                slant += 1
    return {
        "panels": len(boxes),
        "tiers": tiers,
        "areas": [round(a, 3) for a in areas],
        "dominant": round(max(areas), 3) if areas else 0,
        "max_over_mean": round(max(areas) / (sum(areas) / len(areas)), 2) if areas else 0,
        "slant_panels": slant,
        "bleed_panels": sum(1 for b in boxes if b.bleed),
    }


PAGE_ROLES = {"hook", "establish", "dialogue", "escalate", "action", "quiet", "climax", "afterglow"}


def validate_name(work: dict, name: dict) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    pages = name.get("pages", [])
    kind = work.get("kind", name.get("kind", "oneshot"))
    is_story = kind in ("oneshot", "serial")
    is_yonkoma = kind == "yonkoma"
    seen_ids: set[str] = set()
    prev_scene = None
    all_shots: list[str] = []
    page_roles: list[str] = []
    page_stats = []
    bubble_count = 0
    bubble_chars_jp = 0
    bubble_chars_zh = 0
    for page in pages:
        pno = page.get("page")
        layout = page.get("layout", "yonkoma" if "strips" in page else None)
        if not layout:
            errors.append(f"p{pno}: missing layout")
            continue
        try:
            expected = panel_count(layout)
        except KeyError as e:
            errors.append(f"p{pno}: {e}")
            continue
        panels = [p for p, _, _ in iter_panels(page)]
        if len(panels) != expected:
            errors.append(f"p{pno}: layout {layout} needs {expected} panels, got {len(panels)}")
        if is_yonkoma:
            if "strips" in page:
                if len(page["strips"]) != 2 or any(len(s["panels"]) != 4 for s in page["strips"]):
                    errors.append(f"p{pno}: yonkoma page must have 2 strips x 4 panels")
            else:
                errors.append(f"p{pno}: yonkoma page needs 'strips'")
        stats = layout_stats(page)
        page_stats.append({"page": pno, **stats})
        shots_this_page: list[str] = []
        for panel, si, pi in iter_panels(page):
            pid = panel.get("id", f"p{pno}_{len(seen_ids)+1}")
            if pid in seen_ids:
                errors.append(f"p{pno}: duplicate panel id {pid}")
            seen_ids.add(pid)
            for key in ("shot", "angle", "action"):
                if not panel.get(key):
                    errors.append(f"{pid}: missing {key}")
            shot = panel.get("shot", "")
            if shot and shot not in SHOTS:
                warnings.append(f"{pid}: unusual shot '{shot}'")
            if panel.get("angle") and panel["angle"] not in ANGLES:
                warnings.append(f"{pid}: unusual angle '{panel['angle']}'")
            if "expected_people" in panel and not isinstance(panel.get("expected_people"), int):
                errors.append(f"{pid}: expected_people must be an integer")
            for ov in panel.get("overlays", []):
                if not ov.get("text_jp"):
                    errors.append(f"{pid}: overlay missing text_jp")
                if work.get("languages") and "zh" in work["languages"] and not ov.get("text_zh"):
                    warnings.append(f"{pid}: overlay missing text_zh")
            for tp in panel.get("text_plan", []):
                if not tp.get("text_jp"):
                    errors.append(f"{pid}: text_plan entry missing text_jp")
            for a in panel.get("avoid_regions", []):
                if not (isinstance(a, (list, tuple)) and len(a) == 4):
                    warnings.append(f"{pid}: avoid_region must be [x,y,w,h]")
            if panel.get("effects"):
                for ef in panel["effects"]:
                    if ef.get("type") not in ("focus_lines", "speed_lines", "flash", "glow", "vignette"):
                        warnings.append(f"{pid}: unknown effect '{ef.get('type')}'")
            shots_this_page.append(shot)
            all_shots.append(shot)
            for b in panel.get("bubbles", []):
                bubble_count += 1
                if not b.get("text_jp"):
                    errors.append(f"{pid}: bubble missing text_jp")
                if work.get("languages") and "zh" in work["languages"] and not b.get("text_zh"):
                    errors.append(f"{pid}: bubble missing text_zh")
                jp = b.get("text_jp", "")
                zh = b.get("text_zh", "")
                bubble_chars_jp += _text_len(jp)
                bubble_chars_zh += _text_len(zh)
                if b.get("type") not in ("narration", None) and _text_len(jp) > 80:
                    warnings.append(f"{pid}: long JP bubble ({_text_len(jp)} chars)")
                if b.get("type") not in ("narration", None) and _text_len(zh) > 70:
                    warnings.append(f"{pid}: long ZH bubble ({_text_len(zh)} chars)")
                if b.get("type", "speech") in ("speech", "shout", "thought", "box", "shaky", "anger", "digital") and "tail" not in b:
                    warnings.append(f"{pid}: {b.get('type')} bubble has no tail")
            for s in panel.get("sfx", []):
                if not s.get("text_jp"):
                    errors.append(f"{pid}: sfx missing text_jp")
        # shot variety: no three same shots in a row (story works, pages with >= 3 panels)
        if is_story and len(shots_this_page) >= 3:
            run = 1
            for a, b in zip(shots_this_page, shots_this_page[1:]):
                run = run + 1 if a == b else 1
                if run >= 3:
                    warnings.append(f"p{pno}: 3+ consecutive '{a}' shots")
                    break
        if is_story:
            scene = page.get("scene", f"scene_{pno}")
            if scene != prev_scene:
                first = panels[0] if panels else {}
                if first.get("shot") not in ("wide",) and not first.get("establishing"):
                    errors.append(f"p{pno}: new scene '{scene}' must open with a wide/establishing shot (got '{first.get('shot')}')")
            prev_scene = scene
            role = page.get("page_role")
            if role:
                if role not in PAGE_ROLES:
                    warnings.append(f"p{pno}: unusual page_role '{role}'")
                page_roles.append(role)
                if role == "climax" and len(panels) > 4:
                    warnings.append(f"p{pno}: climax page has {len(panels)} panels (>4); consider fewer bigger panels")
                if role == "climax" and stats["panels"] >= 2 and stats["dominant"] < 0.38:
                    warnings.append(f"p{pno}: climax page dominant panel share {stats['dominant']} < 0.38")
        if stats["panels"] >= 2:
            if is_story:
                if not (0.22 <= stats["dominant"] <= 0.72):
                    warnings.append(f"p{pno}: dominant panel share {stats['dominant']} outside 0.22-0.72")
                if stats["max_over_mean"] < 1.45:
                    warnings.append(f"p{pno}: max/mean panel size {stats['max_over_mean']} < 1.45 (too uniform)")
            if stats["panels"] > 7 and not is_yonkoma and isinstance(layout, str) and layout != "yonkoma":
                warnings.append(f"p{pno}: {stats['panels']} panels (>7) may be too dense")
        if is_story and not page.get("page_turn"):
            warnings.append(f"p{pno}: no page_turn hook documented")
    if is_story:
        # ending hook
        if pages and pages[-1].get("final_hook") is False:
            warnings.append("final page marked final_hook=false")
        # no 3+ consecutive pages with the same dramatic role
        run = 1
        for a, b in zip(page_roles, page_roles[1:]):
            run = run + 1 if a == b else 1
            if run >= 3:
                warnings.append(f"3+ consecutive pages with page_role '{a}'")
                break
    n_pages = max(1, len(pages))
    counts = [s["panels"] for s in page_stats if s["panels"] > 0]
    metrics = {
        "pages": len(pages),
        "panels_total": len(seen_ids),
        "panels_per_page_mean": round(float(np.mean(counts)), 2) if counts else 0,
        "panels_per_page_median": float(np.median(counts)) if counts else 0,
        "panels_per_page_max": max(counts) if counts else 0,
        "dominant_share_mean": round(float(np.mean([s["dominant"] for s in page_stats if s["panels"] >= 2])), 3) if any(s["panels"] >= 2 for s in page_stats) else 0,
        "max_over_mean": round(float(np.mean([s["max_over_mean"] for s in page_stats if s["panels"] >= 2])), 2) if any(s["panels"] >= 2 for s in page_stats) else 0,
        "tiers_mean": round(float(np.mean([s["tiers"] for s in page_stats])), 2) if page_stats else 0,
        "slant_panels": int(sum(s.get("slant_panels", 0) for s in page_stats)),
        "bleed_panels": int(sum(s.get("bleed_panels", 0) for s in page_stats)),
        "single_panel_pages": int(sum(1 for s in page_stats if s["panels"] == 1)),
        "shot_distribution": {s: all_shots.count(s) for s in sorted(set(all_shots))},
        "close_reaction_ratio": round(sum(1 for s in all_shots if s in ("close", "reaction", "detail")) / max(1, len(all_shots)), 2),
        "bubbles_total": bubble_count,
        "bubbles_per_page": round(bubble_count / n_pages, 1),
        "bubble_chars_jp_per_page": round(bubble_chars_jp / n_pages, 1),
        "bubble_chars_zh_per_page": round(bubble_chars_zh / n_pages, 1),
    }
    return {"errors": errors, "warnings": warnings, "metrics": metrics, "page_stats": page_stats}


def dhash(img: Image.Image, hash_size: int = 8) -> int:
    img = img.convert("L").resize((hash_size + 1, hash_size), Image.LANCZOS)
    a = np.asarray(img, dtype=np.int16)
    diff = a[:, 1:] > a[:, :-1]
    bits = 0
    for v in diff.flatten():
        bits = (bits << 1) | int(v)
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def check_panels(work_dir: Path, work: dict, name: dict) -> dict:
    panel_dir = work_dir / "panels"
    missing, small, hashes = [], [], {}
    for page in name.get("pages", []):
        for panel, _, _ in iter_panels(page):
            pid = panel["id"]
            p = panel_dir / f"{pid}.png"
            if not p.exists():
                missing.append(pid)
                continue
            im = Image.open(p)
            if min(im.size) < 512:
                small.append((pid, im.size))
            hashes[pid] = dhash(im)
    dups = []
    ids = list(hashes)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            d = hamming(hashes[ids[i]], hashes[ids[j]])
            if d <= 3:
                dups.append((ids[i], ids[j], d))
    return {"missing": missing, "small": small, "near_duplicates": dups}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--panels", action="store_true", help="also check generated panel files")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    work_dir = Path(args.work)
    work = json.loads((work_dir / "work.json").read_text(encoding="utf-8"))
    name = json.loads((work_dir / "name.json").read_text(encoding="utf-8"))
    report = validate_name(work, name)
    if args.panels:
        report["panels"] = check_panels(work_dir, work, name)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"== {work_dir.name}: {work.get('title_jp')} / {work.get('title_zh')}")
        print("metrics:", json.dumps(report["metrics"], ensure_ascii=False))
        print(f"errors: {len(report['errors'])}  warnings: {len(report['warnings'])}")
        for e in report["errors"]:
            print("  ERROR", e)
        for w in report["warnings"]:
            print("  WARN ", w)
        if args.panels:
            p = report["panels"]
            print(f"panel files: missing={len(p['missing'])} small={len(p['small'])} near_dups={len(p['near_duplicates'])}")
            for x in p["missing"][:20]:
                print("  MISSING", x)
            for x in p["near_duplicates"][:20]:
                print("  DUP", x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
