# -*- coding: utf-8 -*-
"""Generate character reference sheets and manga panel art with ComfyUI (Krea2 Turbo reference path)."""
from __future__ import annotations

import argparse
import json
import sys
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.comfy import Comfy, ComfyError, even_aspect_pick, krea_ref, krea_t2i, krea_t2i_batch  # noqa: E402
from pipeline.layout import compute_layout  # noqa: E402
from pipeline.prompt_v11 import build_v11_panel_prompt  # noqa: E402

SHOT_PHRASES = {
    "wide": "wide establishing shot",
    "medium": "medium shot",
    "close": "dramatic close-up",
    "reaction": "extreme close-up reaction shot",
    "detail": "insert close-up detail shot",
    "insert": "insert close-up",
    "splash": "large dramatic splash illustration",
}
ANGLE_PHRASES = {
    "eye": "eye-level camera",
    "low": "low angle looking up at the subject",
    "high": "high angle looking down",
    "dutch": "Dutch tilted camera angle",
    "over_shoulder": "over-the-shoulder framing",
    "top": "top-down bird's-eye view",
    "worm": "extreme worm's-eye view",
}


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def iter_panels_with_boxes(name: dict, work: dict):
    """Yield (panel, box, page) in reading order for every panel of the work."""
    for page in name["pages"]:
        layout = page.get("layout", "yonkoma" if "strips" in page else "splash")
        boxes = compute_layout(layout)
        idx = 0
        if "strips" in page:
            for strip in page["strips"]:
                for panel in strip["panels"]:
                    yield panel, boxes[idx], page
                    idx += 1
        else:
            for panel in page.get("panels", []):
                yield panel, boxes[idx], page
                idx += 1


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Generator:
    def __init__(self, work_dir: Path, comfy_url: str):
        self.work_dir = work_dir
        self.work = load_json(work_dir / "work.json")
        self.cast = load_json(work_dir / "cast.json") if (work_dir / "cast.json").exists() else {"characters": {}, "locations": {}}
        self.name = load_json(work_dir / "name.json")
        self.c = Comfy(comfy_url)
        self.log_path = work_dir / "generation_log.jsonl"
        self.uploaded: dict[str, str] = {}
        (work_dir / "refs").mkdir(exist_ok=True)
        (work_dir / "panels").mkdir(exist_ok=True)
        (work_dir / "panels" / "candidates").mkdir(parents=True, exist_ok=True)
        (work_dir / "panels" / "prompts").mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ logging
    def log(self, rec: dict) -> None:
        rec = {"timestamp": now_iso(), **rec}
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def up(self, path: Path) -> str:
        key = str(path.resolve())
        if key not in self.uploaded:
            self.uploaded[key] = self.c.upload(path)
        return self.uploaded[key]

    # ------------------------------------------------------------------ refs
    def ref_paths(self, cid: str) -> list[Path]:
        refs_dir = self.work_dir / "refs"
        out = []
        sheet = refs_dir / f"{cid}_sheet.png"
        if sheet.exists():
            out.append(sheet)
        for a in sorted(refs_dir.glob(f"{cid}_a*.png")):
            out.append(a)
        return out

    def generate_refs(self, force: bool = False, only: str = "", dry_run: bool = False) -> None:
        style_neg = "monochrome, greyscale, black and white, 3d, cgi, blurry, lowres, text, letters, watermark, extra fingers, bad anatomy, multiple characters, multiple views, reference sheet grid, frame, speech bubbles"
        ref_steps = int(self.work.get("ref_steps", 10))
        ref_size = self.work.get("ref_size", [1024, 1536])
        wanted = {x.strip() for x in only.split(",") if x.strip()}
        jobs: list[dict] = []
        for cid, c in self.cast.get("characters", {}).items():
            items = [(f"{cid}_sheet", c.get("sheet_prompt", ""), ref_size)]
            for i, prompt in enumerate(c.get("anchor_prompts", []) or []):
                items.append((f"{cid}_a{i + 1}", prompt, ref_size))
            for name, prompt, (w, h) in items:
                if not prompt:
                    continue
                if wanted and name not in wanted and cid not in wanted:
                    continue
                out = self.work_dir / "refs" / f"{name}.png"
                if out.exists() and not force:
                    print("skip ref", name)
                    continue
                seed = int(self.work.get("seed_base", 1000)) + (zlib.crc32(name.encode("utf-8")) % 9000)
                jobs.append({"name": name, "prompt": prompt, "negative": style_neg,
                             "width": w, "height": h, "seed": seed, "out": out,
                             "type": "text-to-image character reference"})
        for lid, loc in self.cast.get("locations", {}).items():
            if wanted and f"loc_{lid}" not in wanted and lid not in wanted:
                continue
            out = self.work_dir / "refs" / f"loc_{lid}.png"
            if out.exists() and not force:
                print("skip location", lid)
                continue
            prompt = loc.get("prompt", "")
            if not prompt:
                continue
            w, h = self.work.get("loc_ref_size", [1216, 832])
            seed = int(self.work.get("seed_base", 1000)) + (zlib.crc32(("loc_" + lid).encode("utf-8")) % 9000)
            jobs.append({"name": f"loc_{lid}", "prompt": prompt,
                         "negative": "monochrome, greyscale, black and white, people, characters, blurry, lowres, text, letters, watermark, frame, speech bubbles",
                         "width": w, "height": h, "seed": seed, "out": out,
                         "type": "text-to-image background reference"})
        if dry_run:
            for j in jobs:
                print(f"[dry ref] {j['name']} {j['width']}x{j['height']} seed={j['seed']}")
            return
        batch = int(self.work.get("ref_batch", 5))
        for i in range(0, len(jobs), batch):
            chunk = jobs[i:i + batch]
            graph_jobs = [{**j, "steps": ref_steps, "prefix": f"mf_{self.work.get('work_id', 'work')}_{j['name']}"} for j in chunk]
            graph, save_map = krea_t2i_batch(graph_jobs)
            save_nodes = {nid: chunk[ji]["out"] for nid, ji in save_map.items()}
            t0 = time.time()
            print(f"[refs batch] {', '.join(j['name'] for j in chunk)}", flush=True)
            self.c.run_multi(graph, save_nodes, timeout=3600)
            elapsed = round(time.time() - t0, 1)
            per = round(elapsed / len(chunk), 1)
            print(f"  done {elapsed}s ({per}s/image)", flush=True)
            for j in chunk:
                self.log({"stage": "ref", "id": j["name"], "model": "krea2_turbo_int8_convrot.safetensors",
                          "type": j["type"], "width": j["width"], "height": j["height"],
                          "steps": ref_steps, "cfg": 1.0, "scheduler": "beta", "seed": j["seed"],
                          "prompt": j["prompt"], "negative": j["negative"], "refs": [],
                          "output": str(j["out"].relative_to(self.work_dir)), "seconds": per})
                print(f"    {j['name']} -> {j['out'].name}", flush=True)

    def generate_covers(self, force: bool = False, dry_run: bool = False) -> None:
        prompt = self.work.get("cover_prompt")
        if not prompt:
            return
        cdir = self.work_dir / "covers" / "candidates"
        cdir.mkdir(parents=True, exist_ok=True)
        w, h = self.work.get("cover_size", [1024, 1536])
        n = int(self.work.get("cover_candidates", 2))
        base_seed = int(self.work.get("seed_base", 1000)) + 777
        neg = self.work.get("cover_negative", "3d, cgi, blurry, lowres, text, watermark, extra fingers, bad anatomy")
        steps = int(self.work.get("cover_steps", 9))
        use_lora = bool(self.work.get("cover_lora", True))
        lora_name = "krea2_anime_v4nsoul.safetensors" if use_lora else ""
        lora_strength = float(self.work.get("cover_lora_strength", 0.6))
        jobs = []
        for ci in range(n):
            seed = base_seed + ci * 101
            out = cdir / f"cover_c{ci}_s{seed}.png"
            if out.exists() and not force:
                print("skip cover candidate", out.name)
                continue
            if dry_run:
                print(f"[dry cover] c{ci} {w}x{h} steps={steps} seed={seed}")
                continue
            jobs.append({"ci": ci, "seed": seed, "out": out})
        if dry_run or not jobs:
            return
        graph_jobs = [{"prompt": prompt, "negative": neg, "width": w, "height": h, "seed": j["seed"],
                       "steps": steps, "prefix": f"mf_{self.work.get('work_id', 'work')}_cover_c{j['ci']}",
                       "lora": lora_name, "lora_strength": lora_strength} for j in jobs]
        tmp_graph, save_map = krea_t2i_batch(graph_jobs)
        save_nodes = {nid: jobs[ji]["out"] for nid, ji in save_map.items()}
        t0 = time.time()
        print(f"[cover batch] {len(jobs)} candidates {w}x{h} steps={steps} lora={lora_name or '-'}", flush=True)
        self.c.run_multi(tmp_graph, save_nodes, timeout=3600)
        elapsed = round(time.time() - t0, 1)
        per = round(elapsed / len(jobs), 1)
        for j in jobs:
            self.log({"stage": "cover", "id": f"cover_c{j['ci']}", "model": "krea2_turbo_int8_convrot.safetensors",
                      "type": "text-to-image color cover illustration (candidate)", "width": w, "height": h,
                      "steps": steps, "seed": j["seed"], "prompt": prompt, "negative": neg,
                      "lora": lora_name, "lora_strength": lora_strength,
                      "output": str(j["out"].relative_to(self.work_dir)), "seconds": per})
            print(f"  cover candidate c{j['ci']} -> {j['out'].name}", flush=True)
        print(f"  cover batch done {elapsed}s ({per}s/image)", flush=True)
        # convenience copy if cover_raw does not exist yet
        raw = self.work_dir / "covers" / "cover_raw.png"
        first = cdir / f"cover_c0_s{base_seed}.png"
        if not raw.exists() and first.exists():
            raw.write_bytes(first.read_bytes())

    # ------------------------------------------------------------------ prompts
    @staticmethod
    def bubble_composition_hint(panel: dict) -> str:
        """Turn planned speech-bubble positions into negative-space guidance for the art.

        Bubbles are typeset later from name.json. Planning their area *before* drawing
        stops balloons from landing on faces or key props.
        """
        bubbles = panel.get("bubbles") or []
        if not bubbles:
            return ""
        spots = []
        for b in bubbles:
            pos = b.get("pos") or [0.5, 0.22]
            x, y = pos[0], pos[1]
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                continue
            spots.append((float(x), float(y)))
        if not spots:
            return ""
        n = len(spots)
        top_ys = [y for x, y in spots if y < 0.42]
        left_xs = [x for x, y in spots if x < 0.42]
        right_xs = [x for x, y in spots if x > 0.58]
        if n == 1:
            x, y = spots[0]
            hx = "left" if x < 0.42 else ("right" if x > 0.58 else "center")
            vy = "top" if y < 0.40 else ("upper-middle" if y < 0.65 else "middle")
            where = f"{vy} {hx}" if hx != "center" else f"{vy} center"
            return f"Leave clean negative space at the {where} for a later speech balloon; keep faces and key props clear of it."
        if len(top_ys) >= max(1, n - 1):
            if left_xs and right_xs:
                where = "upper-left and upper-right corners"
            elif left_xs:
                where = "upper-left area"
            elif right_xs:
                where = "upper-right area"
            else:
                where = "top strip"
            return f"Leave clean negative space in the {where} for later speech balloons; keep faces and action lower and clear."
        return "Leave clean negative space around the main figures, especially upper corners, for later speech balloons; keep faces fully visible."

    def build_panel_prompt(self, panel: dict, refs: list[Path], ref_labels: list[str]) -> str:
        if str(self.work.get("prompt_version", "")).lower() == "v11":
            return build_v11_panel_prompt(panel, self.cast, self.work)
        chars = panel.get("characters", [])
        cast = self.cast.get("characters", {})
        locs = self.cast.get("locations", {})
        shot = SHOT_PHRASES.get(panel.get("shot", "medium"), "medium shot")
        angle = ANGLE_PHRASES.get(panel.get("angle", "eye"), "eye-level camera")
        base_style = self.work.get("style_prompt", "Style: Master Mangaka hand-inked full-color manga panel.")
        extra_style = (panel.get("style_override") or "").strip()
        if extra_style:
            # per-panel emotion/lighting emphasis first (early tokens weigh more), master style right after
            style = extra_style.rstrip(".") + ". Overall art style: " + base_style.rstrip(".")
        else:
            style = base_style
        parts = [style.rstrip(".") + ".", f"{shot}, {angle}."]
        if panel.get("camera"):
            parts.append(str(panel["camera"]).strip().rstrip(".") + ".")
        action = panel.get("action", "").strip()
        if action:
            parts.append(action.rstrip(".") + ".")
        if panel.get("composition"):
            parts.append("Composition: " + str(panel["composition"]).strip().rstrip(".") + ".")
        emo = panel.get("emotion", "").strip()
        if emo:
            parts.append(f"Mood: {emo.rstrip('.')}.")
        if chars:
            descs = []
            overrides = panel.get("appearance_override", {}) or {}
            for cid in chars:
                c = cast.get(cid, {})
                desc = overrides.get(cid) or c.get("appearance", cid)
                descs.append(f"{c.get('name_jp', cid)} ({cid}): {desc}")
            parts.append("Characters: " + " | ".join(descs) + ".")
            parts.append("Keep each character's face, hair, accessories and outfit consistent.")
            if "expected_people" in panel:
                n = panel["expected_people"]
                parts.append(f"Cast count: exactly {n} figure(s) visible in the frame, no additional people."
                             if n else "Cast count: no people in frame.")
            elif self.work.get("crowd_policy", "clean") == "clean":
                parts.append("No extra unnamed people; any distant background crowd is tiny simplified silhouettes with no detailed faces.")
        elif panel.get("shot") in ("detail", "insert") and not panel.get("allow_people"):
            parts.append("This is an object/scenery detail shot: no people, no faces, no full characters in frame.")
        loc = panel.get("location")
        if loc and not any(r.name == f"loc_{loc}.png" for r in refs):
            description = locs.get(loc, {}).get("description")
            if description:
                parts.append("Setting: " + description.rstrip(".") + ".")
        if panel.get("lighting"):
            parts.append("Lighting: " + str(panel["lighting"]).strip().rstrip(".") + ".")
        bg = panel.get("background", "").strip()
        if bg:
            parts.append("Background: " + bg.rstrip(".") + ".")
        if panel.get("prompt"):
            parts.append(panel["prompt"].strip().rstrip(".") + ".")
        if panel.get("flashback"):
            parts.append("Soft white memory vignette around the edges, slightly lighter dreamlike flashback mood.")
        if self.work.get("bubble_safe", True) and not panel.get("no_bubble_hint", False):
            hint = self.bubble_composition_hint(panel)
            if hint:
                parts.append(hint)
        if refs:
            hints = []
            for i, (label, ref) in enumerate(zip(ref_labels, refs), start=1):
                if label.startswith("loc:"):
                    lid = label.split(":", 1)[1]
                    hints.append(f"Picture {i} is only a background/location reference for {lid} (do not copy any people from it; restage the camera as described)")
                elif label.endswith(":sheet"):
                    cid = label.split(":", 1)[0]
                    hints.append(f"Picture {i} is the character design reference for {cid} (keep the same face, hairstyle, glasses/accessories and outfit; do not copy its standing pose, framing or white background)")
                else:
                    cid = label.split(":", 1)[0]
                    hints.append(f"Picture {i} is an additional expression/style anchor for {cid} (do not copy its framing)")
            parts.append("Reference usage: " + "; ".join(hints) + ".")
        if self.work.get("detail_boost", True):
            parts.append(self.work.get(
                "detail_boost_text",
                "Finished Master Mangaka hand-inked manga panel: confident varied-weight brush-pen contours, lively expressive faces and hands, flat cel color fills with hard-edged shadows, subtle screentone dots and printed paper grain, traditional hand-drawn manga craftsmanship, not glossy airbrushing, not a 3D render, not generic AI anime sheen."
            ))
        if self.work.get("text_guard", True):
            parts.append("All signs, wooden boards, papers, books, notebooks, screens and labels are completely blank and unmarked.")
        parts.append("Single scene, no panel border, no text, no letters, no speech bubbles, no watermark.")
        trigger = str(self.work.get("panel_lora_trigger", "")).strip()
        if trigger:
            parts.append(trigger.rstrip(".") + ".")
        return " ".join(parts)

    def select_refs(self, panel: dict) -> tuple[list[Path], list[str]]:
        refs: list[Path] = []
        labels: list[str] = []
        if self.work.get("panel_mode", "ref") == "t2i" and not panel.get("use_refs"):
            # On this 6 GB GPU the reference-latent path is much slower per step than plain T2I.
            # v10 keeps pure T2I for normal panels and allows per-panel "use_refs": true for hero shots.
            return [], []
        limit = int(self.work.get("max_refs", 3))
        chars = panel.get("characters", [])
        # 1) one primary sheet per character
        for cid in chars:
            rp = self.ref_paths(cid)
            if rp:
                refs.append(rp[0])
                labels.append(f"{cid}:sheet")
        # 2) location reference if budget allows
        loc = panel.get("location")
        if loc and len(refs) < limit:
            lp = self.work_dir / "refs" / f"loc_{loc}.png"
            if lp.exists():
                refs.append(lp)
                labels.append(f"loc:{loc}")
        # 3) extra anchors for characters until budget is full
        for cid in chars:
            for rp in self.ref_paths(cid)[1:]:
                if len(refs) >= limit:
                    break
                if rp not in refs:
                    refs.append(rp)
                    labels.append(f"{cid}:anchor")
        return refs[:limit], labels[:limit]

    # ------------------------------------------------------------------ panels
    def panel_profile(self, panel: dict, box, candidates_override: int = 0) -> tuple[str, float, int, int]:
        """Return (tier, megapixels, steps, candidates) for a panel under the v10 quality system."""
        share = (box.w * box.h) / (1400.0 * 2000.0)
        tier = panel.get("quality")
        if not tier:
            if share >= 0.42:
                tier = "hero"
            elif share <= 0.075:
                tier = "small"
            else:
                tier = "normal"
        if tier == "hero":
            mp = float(self.work.get("hero_megapixels", 0.72))
            steps = int(self.work.get("hero_steps", 9))
            cdef = int(self.work.get("hero_candidates", 3))
        elif tier == "small":
            mp = float(self.work.get("small_megapixels", 0.38))
            steps = int(self.work.get("small_steps", 7))
            cdef = int(self.work.get("small_candidates", 2))
        else:
            mp = float(self.work.get("panel_megapixels", 0.5))
            steps = int(self.work.get("panel_steps", 8))
            cdef = int(self.work.get("candidate_default", 2))
        mp = min(float(self.work.get("max_megapixels", 0.95)), max(float(self.work.get("min_megapixels", 0.34)), mp))
        cands = int(candidates_override) if candidates_override and candidates_override > 0 else cdef
        return tier, mp, steps, max(1, cands)

    def generate_panels(self, only: str = "", force: bool = False, candidates: int = 0,
                        seed_override: int | None = None, pages: str = "", dry_run: bool = False) -> None:
        wanted_ids = {x.strip() for x in only.split(",") if x.strip()}
        wanted_pages = {int(x) for x in pages.split(",") if x.strip()} if pages else set()
        base_seed = int(seed_override if seed_override is not None else self.work.get("seed_base", 1000))
        neg_base = self.work.get("negative", "blurry, lowres, text, watermark, bad anatomy")
        mode = self.work.get("panel_mode", "ref")
        manifest_path = self.work_dir / "art_manifest.json"
        manifest = load_json(manifest_path) if manifest_path.exists() else []
        by_id = {r["id"]: r for r in manifest if r.get("id")}
        pending: list[list[dict]] = []
        for i, (panel, box, page) in enumerate(iter_panels_with_boxes(self.name, self.work)):
            pid = panel["id"]
            if wanted_ids and pid not in wanted_ids and pid.split("_")[0] not in wanted_ids:
                continue
            if wanted_pages and page["page"] not in wanted_pages:
                continue
            final = self.work_dir / "panels" / f"{pid}.png"
            if final.exists() and not force and pid not in wanted_ids:
                print("skip", pid)
                continue
            refs, labels = self.select_refs(panel)
            prompt = self.build_panel_prompt(panel, refs, labels)
            neg = neg_base + ("" if not panel.get("negative") else ", " + panel["negative"])
            tier, mp, steps, ncand = self.panel_profile(panel, box, candidates)
            w, h = even_aspect_pick(box.w, box.h, megapixels=mp)
            (self.work_dir / "panels" / "prompts" / f"{pid}.txt").write_text(
                f"PROFILE: tier={tier} mp={mp} steps={steps} candidates={ncand} size={w}x{h} prompt_version={self.work.get('prompt_version', 'v10')}\n\nPROMPT:\n{prompt}\n\nNEGATIVE:\n{neg}\n\nREFS:\n" + "\n".join(f"- {l}: {r.name}" for l, r in zip(labels, refs)),
                encoding="utf-8")
            if dry_run:
                print(f"[dry] {pid} {tier:6s} {w}x{h} steps={steps} cands={ncand} refs={labels or '-'}")
                continue
            # clean stale candidates so that candidate sheets only show the current generation
            for old in (self.work_dir / "panels" / "candidates").glob(f"{pid}_c*_s*.png"):
                try:
                    old.unlink()
                except OSError:
                    pass
            seed0 = base_seed + i * 17
            grp = []
            for ci in range(ncand):
                seed = seed0 + ci * 101
                cand = self.work_dir / "panels" / "candidates" / f"{pid}_c{ci}_s{seed}.png"
                grp.append({"pid": pid, "ci": ci, "cand": cand, "prompt": prompt, "negative": neg,
                            "width": w, "height": h, "seed": seed, "steps": steps,
                            "prefix": f"mf_{self.work.get('work_id', 'work')}_{pid}_c{ci}", "refs": refs, "labels": labels,
                            "lora": str(self.work.get("panel_lora", "")), "lora_strength": float(self.work.get("panel_lora_strength", 0.0)),
                            "page": page["page"], "box": (round(box.w), round(box.h)),
                            "tier": tier, "cand_count": ncand, "mp": mp})
            pending.append(grp)
        if dry_run or not pending:
            return

        def record(job: dict, seconds: float) -> None:
            pid = job["pid"]
            final = self.work_dir / "panels" / f"{pid}.png"
            if not final.exists() or (force and job["ci"] == 0):
                final.write_bytes(job["cand"].read_bytes())
            by_id[pid] = {
                "id": pid, "page": job["page"], "path": f"panels/{pid}.png",
                "type": "text-to-image full-color manga panel" + (" (reference-conditioned)" if job["refs"] else ""),
                "model": "krea2_turbo_int8_convrot.safetensors",
                "conditioning": "krea2_style_reference.safetensors + TextEncodeQwenImageEditPlus" if job["refs"] else "none",
                "width": job["width"], "height": job["height"], "steps": job["steps"], "cfg": 1.0,
                "scheduler": "simple" if job["refs"] else "beta", "seed": job["seed"],
                "candidates_generated": job.get("cand_count", 1), "quality_tier": job.get("tier", "normal"),
                "lora": job.get("lora", ""), "lora_strength": job.get("lora_strength", 0.0),
                "refs": [str(r.relative_to(self.work_dir)) for r in job["refs"]],
                "prompt_file": f"panels/prompts/{pid}.txt",
                "license": "CC0-1.0 (original AI-generated project asset)",
            }
            self.log({"stage": "panel", "id": pid, "candidate": job["ci"],
                      "model": "krea2_turbo_int8_convrot.safetensors", "quality_tier": job.get("tier", "normal"),
                      "conditioning": by_id[pid]["conditioning"], "width": job["width"], "height": job["height"],
                      "steps": job["steps"], "seed": job["seed"],
                      "lora": job.get("lora", ""), "lora_strength": job.get("lora_strength", 0.0),
                      "refs": [str(r.relative_to(self.work_dir)) for r in job["refs"]],
                      "prompt": job["prompt"], "negative": job["negative"], "seconds": seconds,
                      "output": str(job["cand"].relative_to(self.work_dir))})
            manifest_path.write_text(json.dumps(list(by_id.values()), ensure_ascii=False, indent=2), encoding="utf-8")

        def run_ref_groups(groups: list[list[dict]]) -> None:
            for grp in groups:
                for job in grp:
                    ref_names = [self.up(r) for r in job["refs"]]
                    t0 = time.time()
                    print(f"[ref {job['pid']}] {job['width']}x{job['height']} steps={job['steps']} seed={job['seed']} refs={job['labels']}", flush=True)
                    graph = krea_ref(job["prompt"], ref_names, job["width"], job["height"], job["seed"],
                                     steps=job["steps"], prefix=job["prefix"])
                    self.c.run(graph, job["cand"], timeout=1800)
                    elapsed = round(time.time() - t0, 1)
                    # record only the first candidate of a ref group as the default final; all are candidates
                    record(job, elapsed)
                    print(f"  done {elapsed}s -> {job['cand'].name}", flush=True)

        if mode == "t2i":
            # Panels without reference images share one ComfyUI graph per chunk. Panels explicitly
            # marked use_refs go through the slower krea_ref graph.
            t2i_pending = [g for g in pending if not g[0]["refs"]]
            ref_pending = [g for g in pending if g[0]["refs"]]
            batch_panels = int(self.work.get("panel_batch", 4))
            idx = 0
            while idx < len(t2i_pending):
                chunk = t2i_pending[idx: idx + batch_panels]
                idx += batch_panels
                flat = [j for g in chunk for j in g]
                graph, save_map = krea_t2i_batch(flat)
                save_nodes = {nid: flat[ji]["cand"] for nid, ji in save_map.items()}
                t0 = time.time()
                prof = ",".join(sorted({f"{j['tier']}:{j['width']}x{j['height']}@{j['steps']}" for j in flat}))
                print(f"[batch] {chunk[0][0]['pid']}..{chunk[-1][-1]['pid']} images={len(flat)} [{prof}]", flush=True)
                self.c.run_multi(graph, save_nodes, timeout=10800)
                elapsed = round(time.time() - t0, 1)
                per = round(elapsed / len(flat), 1)
                print(f"  batch done {elapsed}s ({per}s/image)", flush=True)
                for j in flat:
                    record(j, per)
                    print(f"    {j['pid']} c{j['ci']} seed={j['seed']}", flush=True)
            if ref_pending:
                run_ref_groups(ref_pending)
            return

        # reference-conditioned mode (all panels use refs when available)
        run_ref_groups(pending)

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--comfy", default="http://127.0.0.1:8001")
    ap.add_argument("--stage", default="all", choices=["refs", "panels", "covers", "all"])
    ap.add_argument("--only", default="")
    ap.add_argument("--pages", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--candidates", type=int, default=0, help="0 = auto by quality tier (normal 2 / hero 3)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    g = Generator(Path(args.work), args.comfy)
    if args.stage in ("refs", "all"):
        g.generate_refs(force=args.force, only=args.only, dry_run=args.dry_run)
    if args.stage in ("panels", "all"):
        g.generate_panels(only=args.only, force=args.force, candidates=args.candidates,
                          seed_override=args.seed, pages=args.pages, dry_run=args.dry_run)
    if args.stage == "covers":
        g.generate_covers(force=args.force, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
