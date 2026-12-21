# -*- coding: utf-8 -*-
"""Minimal ComfyUI HTTP client for the manga-forge pipeline."""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Iterable

import requests


class ComfyError(RuntimeError):
    pass


class Comfy:
    def __init__(self, base_url: str = "http://127.0.0.1:8001", client_id: str | None = None):
        self.base = base_url.rstrip("/")
        self.client_id = client_id or uuid.uuid4().hex
        self.session = requests.Session()

    # ---------- files ----------
    def upload(self, path: str | Path, subfolder: str = "mangaforge") -> str:
        """Upload a local image and return the name to use with LoadImage."""
        path = Path(path)
        with path.open("rb") as fh:
            r = self.session.post(
                f"{self.base}/upload/image",
                files={"image": (path.name, fh, "image/png")},
                data={"overwrite": "true", "type": "input", "subfolder": subfolder},
                timeout=120,
            )
        if r.status_code != 200:
            raise ComfyError(f"upload failed {r.status_code}: {r.text[:500]}")
        info = r.json()
        name = info.get("name", path.name)
        sub = info.get("subfolder", "")
        return f"{sub}/{name}" if sub else name

    # ---------- queue ----------
    def submit(self, graph: dict) -> str:
        r = self.session.post(
            f"{self.base}/prompt",
            json={"prompt": graph, "client_id": self.client_id},
            timeout=60,
        )
        if r.status_code != 200:
            raise ComfyError(f"prompt rejected {r.status_code}: {r.text[:3000]}")
        return r.json()["prompt_id"]

    def history(self, prompt_id: str) -> dict | None:
        # ComfyUI's HTTP loop can stall while a heavy batch is on the GPU; wait longer
        # and let the polling loops below retry transient client timeouts.
        r = self.session.get(f"{self.base}/history/{prompt_id}", timeout=120)
        r.raise_for_status()
        return r.json().get(prompt_id)

    def run(self, graph: dict, out_paths: str | Path | Iterable[str | Path], save_node: str = "save",
            timeout: float = 1800, poll: float = 1.5) -> list[Path]:
        """Submit a graph and wait until it finishes.

        out_paths can be one path or a list of paths. If more outputs are
        produced than paths given, extra outputs overwrite the last path.
        """
        if isinstance(out_paths, (str, Path)):
            out_paths = [out_paths]
        out_paths = [Path(p) for p in out_paths]
        for p in out_paths:
            p.parent.mkdir(parents=True, exist_ok=True)
        pid = self.submit(graph)
        started = time.time()
        while time.time() - started < timeout:
            try:
                h = self.history(pid)
            except requests.RequestException:
                if time.time() - started >= timeout:
                    raise
                time.sleep(poll)
                continue
            if h:
                status = h.get("status", {})
                if status.get("status_str") == "error":
                    raise ComfyError(json.dumps(status, ensure_ascii=False)[:3000])
                imgs = h.get("outputs", {}).get(save_node, {}).get("images", [])
                if imgs:
                    saved = []
                    for i, info in enumerate(imgs):
                        v = self.session.get(f"{self.base}/view", params=info, timeout=180)
                        v.raise_for_status()
                        target = out_paths[min(i, len(out_paths) - 1)]
                        target.write_bytes(v.content)
                        saved.append(target)
                    return saved
            time.sleep(poll)
        raise TimeoutError(f"ComfyUI prompt {pid} timed out after {timeout}s")

    def run_multi(self, graph: dict, save_nodes: dict[str, str | Path], timeout: float = 3600,
                  poll: float = 2.0) -> dict[str, Path]:
        """Submit a graph with several SaveImage nodes and download every output.

        save_nodes maps node id -> output path.
        """
        targets = {nid: Path(p) for nid, p in save_nodes.items()}
        for p in targets.values():
            p.parent.mkdir(parents=True, exist_ok=True)
        pid = self.submit(graph)
        started = time.time()
        while time.time() - started < timeout:
            try:
                h = self.history(pid)
            except requests.RequestException:
                if time.time() - started >= timeout:
                    raise
                time.sleep(poll)
                continue
            if h:
                status = h.get("status", {})
                if status.get("status_str") == "error":
                    raise ComfyError(json.dumps(status, ensure_ascii=False)[:3000])
                outputs = h.get("outputs", {})
                if all(nid in outputs and outputs[nid].get("images") for nid in targets):
                    saved = {}
                    for nid, target in targets.items():
                        info = outputs[nid]["images"][0]
                        v = self.session.get(f"{self.base}/view", params=info, timeout=180)
                        v.raise_for_status()
                        target.write_bytes(v.content)
                        saved[nid] = target
                    return saved
            time.sleep(poll)
        raise TimeoutError(f"ComfyUI prompt {pid} timed out after {timeout}s")

    def object_info(self, node: str) -> dict:
        r = self.session.get(f"{self.base}/object_info/{node}", timeout=30)
        r.raise_for_status()
        return r.json()


def even_aspect_pick(w: float, h: float, megapixels: float = 1.0) -> tuple[int, int]:
    """Pick a Krea-friendly (multiple of 32) generation size matching a panel aspect."""
    a = w / h
    area = megapixels * 1000 * 1000
    gw = (area * a) ** 0.5
    gh = area / gw
    gw = max(512, min(1536, int(round(gw / 32) * 32)))
    gh = max(512, min(1536, int(round(gh / 32) * 32)))
    return gw, gh


# ---------------------------------------------------------------------------
# Graph building helpers
# ---------------------------------------------------------------------------
KREA = "krea2_turbo_int8_convrot.safetensors"
KREA_CLIP = "qwen3vl_4b_fp8_scaled.safetensors"
KREA_VAE = "qwen_image_vae.safetensors"
MOSS_SFT = "moss_image_sft_int8_convrot.safetensors"
MOSS_BASE = "moss_image_base_int8_convrot.safetensors"
MOSS_CLIP = "qwen3.5_9b_w4a8_gptq.safetensors"
MOSS_VAE = "flux2-vae_small.safetensors"
MOSS_EDIT_LORA = "moss_image_edit_lora_rank_64_bf16.safetensors"


def krea_t2i(prompt: str, negative: str, width: int, height: int, seed: int,
             steps: int = 10, cfg: float = 1.0, sampler: str = "euler", scheduler: str = "beta",
             lora: str = "", lora_strength: float = 0.0, prefix: str = "mf") -> dict:
    """Plain Krea2 Turbo text-to-image graph (same path as earlier synthetic art)."""
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": KREA, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": KREA_CLIP, "type": "krea2", "device": "cpu"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": KREA_VAE}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["2", 0]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["2", 0]}},
        "6": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
        "7": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["4", 0], "negative": ["5", 0], "latent_image": ["6", 0],
            "seed": seed, "steps": steps, "cfg": cfg, "sampler_name": sampler, "scheduler": scheduler,
            "denoise": 1.0}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["3", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": prefix}},
    }
    if lora:
        g["10"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["1", 0], "lora_name": lora, "strength_model": lora_strength}}
        g["7"]["inputs"]["model"] = ["10", 0]
    return g


def krea_t2i_batch(jobs: list[dict]) -> tuple[dict, dict[str, int]]:
    """Build one ComfyUI graph with shared loaders and one KSampler branch per job.

    Each job: prompt, negative, width, height, seed, steps, prefix.
    Returns (graph, save_node_to_job_index). Model is loaded once for the whole batch.
    """
    g: dict = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": KREA, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": KREA_CLIP, "type": "krea2", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": KREA_VAE}},
    }
    save_map: dict[str, int] = {}
    lora = next((j.get("lora") for j in jobs if j.get("lora")), "")
    model_ref = ["unet", 0]
    if lora:
        g["lora"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["unet", 0], "lora_name": lora,
            "strength_model": float(jobs[0].get("lora_strength", 0.6))}}
        model_ref = ["lora", 0]
    for i, job in enumerate(jobs):
        p = f"j{i}"
        g[f"{p}_pos"] = {"class_type": "CLIPTextEncode", "inputs": {"text": job["prompt"], "clip": ["clip", 0]}}
        g[f"{p}_neg"] = {"class_type": "CLIPTextEncode", "inputs": {"text": job.get("negative", ""), "clip": ["clip", 0]}}
        g[f"{p}_lat"] = {"class_type": "EmptyLatentImage", "inputs": {"width": job["width"], "height": job["height"], "batch_size": 1}}
        g[f"{p}_ks"] = {"class_type": "KSampler", "inputs": {
            "model": model_ref, "positive": [f"{p}_pos", 0], "negative": [f"{p}_neg", 0],
            "latent_image": [f"{p}_lat", 0], "seed": int(job["seed"]), "steps": int(job.get("steps", 9)),
            "cfg": 1.0, "sampler_name": "euler", "scheduler": "beta", "denoise": 1.0}}
        g[f"{p}_dec"] = {"class_type": "VAEDecode", "inputs": {"samples": [f"{p}_ks", 0], "vae": ["vae", 0]}}
        g[f"{p}_save"] = {"class_type": "SaveImage", "inputs": {"images": [f"{p}_dec", 0], "filename_prefix": job.get("prefix", "mf_batch")}}
        save_map[f"{p}_save"] = i
    return g, save_map


def krea_ref(prompt: str, ref_images: list[str], width: int, height: int, seed: int,
             steps: int = 8, ref_method: str = "index_timestep_zero",
             style_ref_strength: float = 1.0, extra_lora: str = "", extra_lora_strength: float = 0.0,
             prefix: str = "mf_ref") -> dict:
    """Krea2 Turbo + style/identity reference graph (mirrors the official style-ref template).

    ref_images: list of ComfyUI input names (from Comfy.upload), up to 3.
    """
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": KREA, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": KREA_CLIP, "type": "krea2", "device": "cpu"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": KREA_VAE}},
        "latent": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
        "encode": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["clip", 0], "vae": ["vae", 0], "prompt": prompt}},
        "refmethod": {"class_type": "FluxKontextMultiReferenceLatentMethod", "inputs": {
            "conditioning": ["encode", 0], "reference_latents_method": ref_method}},
        "zero": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["refmethod", 0]}},
        "guider": {"class_type": "CFGGuider", "inputs": {
            "model": ["sampling", 0], "positive": ["refmethod", 0], "negative": ["zero", 0], "cfg": 1.0}},
        "sampling": {"class_type": "ModelSamplingFlux", "inputs": {
            "model": ["lora", 0], "max_shift": 1.15, "base_shift": 0.5, "width": width, "height": height}},
        "lora": {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["unet", 0], "lora_name": "krea2_style_reference.safetensors", "strength_model": style_ref_strength}},
        "noise": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed, "control_after_generate": "fixed"}},
        "sampler": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "sigmas": {"class_type": "BasicScheduler", "inputs": {"model": ["sampling", 0], "scheduler": "simple", "steps": steps, "denoise": 1.0}},
        "sample": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0],
            "sigmas": ["sigmas", 0], "latent_image": ["latent", 0]}},
        "decode": {"class_type": "VAEDecode", "inputs": {"samples": ["sample", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["decode", 0], "filename_prefix": prefix}},
    }
    for i, name in enumerate(ref_images[:3]):
        g[f"ref{i}"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        g["encode"]["inputs"][f"image{i + 1}"] = [f"ref{i}", 0]
    if extra_lora:
        # chain an extra style LoRA before the sampling patch
        g["extra"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["lora", 0], "lora_name": extra_lora, "strength_model": extra_lora_strength}}
        g["sampling"]["inputs"]["model"] = ["extra", 0]
    return g


def moss_edit(prompt: str, negative: str, ref_images: list[str], width: int, height: int, seed: int,
              steps: int = 30, cfg: float = 4.0, edit_format: str = "Moss-Image-Edit",
              reference_image: str | None = None, image_strength: float = 1.0,
              lora_strength: float = 1.0, megapixels: float | None = None,
              prefix: str = "mf_moss") -> dict:
    """MOSS-Image Edit LoRA graph (mirrors ComfyUI template image_moss_image_edit.json).

    reference_image: uploaded source image to edit (scaled to `megapixels`, default 1.0).
    ref_images: optional EXTRA reference images (identity/props), passed after the source.
    """
    mp = float(megapixels or 1.0)
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": MOSS_SFT, "weight_dtype": "default"}},
        "lora": {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["unet", 0], "lora_name": MOSS_EDIT_LORA, "strength_model": lora_strength}},
        "slg": {"class_type": "SkipLayerGuidanceDiTSimple", "inputs": {
            "model": ["lora", 0], "double_layers": "", "single_layers": "22", "start_percent": 0.0, "end_percent": 1.0}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": MOSS_CLIP, "type": "moss_image", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": MOSS_VAE}},
        "positive": {"class_type": "TextEncodeMOSSImageEdit", "inputs": {
            "clip": ["clip", 0], "vae": ["vae", 0], "prompt": prompt, "edit_format": edit_format,
            "image_strength": image_strength}},
        "negative": {"class_type": "TextEncodeMOSSImageEdit", "inputs": {
            "clip": ["clip", 0], "vae": ["vae", 0], "prompt": negative, "edit_format": edit_format,
            "image_strength": image_strength}},
    }
    if reference_image:
        g["src"] = {"class_type": "LoadImage", "inputs": {"image": reference_image}}
        g["scale"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {
            "image": ["src", 0], "upscale_method": "lanczos", "megapixels": mp, "resolution_steps": 16}}
        g["size"] = {"class_type": "GetImageSize", "inputs": {"image": ["scale", 0]}}
        g["latent"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {
            "width": ["size", 0], "height": ["size", 1], "batch_size": 1}}
        g["positive"]["inputs"]["images.image_0"] = ["scale", 0]
        g["negative"]["inputs"]["images.image_0"] = ["scale", 0]
        for i, name in enumerate(ref_images):
            nid = f"ref{i}"
            g[nid] = {"class_type": "LoadImage", "inputs": {"image": name}}
            sc = f"refscale{i}"
            g[sc] = {"class_type": "ImageScaleToTotalPixels", "inputs": {
                "image": [nid, 0], "upscale_method": "lanczos", "megapixels": 0.5, "resolution_steps": 16}}
            g["positive"]["inputs"][f"images.image_{i + 1}"] = [sc, 0]
            g["negative"]["inputs"][f"images.image_{i + 1}"] = [sc, 0]
    else:
        for i, name in enumerate(ref_images):
            g[f"ref{i}"] = {"class_type": "LoadImage", "inputs": {"image": name}}
            g["positive"]["inputs"][f"images.image_{i}"] = [f"ref{i}", 0]
            g["negative"]["inputs"][f"images.image_{i}"] = [f"ref{i}", 0]
        g["latent"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}}
    g["sampler"] = {"class_type": "KSampler", "inputs": {
        "model": ["slg", 0], "positive": ["positive", 0], "negative": ["negative", 0],
        "latent_image": ["latent", 0], "seed": seed, "steps": steps, "cfg": cfg,
        "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0}}
    g["decode"] = {"class_type": "VAEDecode", "inputs": {"samples": ["sampler", 0], "vae": ["vae", 0]}}
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": ["decode", 0], "filename_prefix": prefix}}
    return g
