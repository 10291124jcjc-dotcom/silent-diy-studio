#!/usr/bin/env python3
"""Silent DIY Studio — Gemini Omni 1.2 Flash & Nano Banana API Batch Runner.

Automates the 3-layer Silent DIY pipeline directly via Google's Gemini API
(`google-genai` SDK, v1beta Interactions API + Files API) without needing a browser:
  Layer 1 (`assets`): Fixed Asset Bible (character turnaround, prop/tool sheet, pet, empty rooms)
  Layer 2 (`grids`):  Physically verified 2x2 storyboard grids referencing ONLY clean Layer-1 assets
  Layer 3 (`videos`): Multi-shot 3s–15s native-ASMR videos via `gemini-omni-1.2-flash`

Usage:
  export GEMINI_API_KEY="your-key"
  python scripts/omni_api_runner.py project_manifest.json --stage assets
  python scripts/omni_api_runner.py project_manifest.json --stage grids
  python scripts/omni_api_runner.py project_manifest.json --stage videos --resolution 720p
  python scripts/omni_api_runner.py project_manifest.json --stage all --dry-run

Dependencies: pip install google-genai pillow
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
import time
from pathlib import Path
from typing import Any

# Mandatory full-screen guardrail prepended to every Omni video prompt when a 2x2 grid is attached
FULLSCREEN_GUARDRAIL = (
    "IMPORTANT FORMAT RULE: Render as ONE continuous FULL-SCREEN {aspect_ratio} vertical "
    "single-camera video edge-to-edge (NEVER split-screen, NEVER 2x2 grid, NEVER black divider lines). "
    "Use the attached reference sheets strictly for visual identity and shot progression.\n\n"
)


def load_manifest(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def resolve_ref_paths(ref_ids: list[str], id_to_path: dict[str, Path], base_dir: Path) -> list[Path]:
    paths: list[Path] = []
    for rid in ref_ids:
        if rid in id_to_path:
            p = id_to_path[rid]
        else:
            p = (base_dir / rid).resolve()
        if not p.exists():
            raise FileNotFoundError(
                f"Reference asset '{rid}' not found at {p}. Generate its earlier stage first!"
            )
        paths.append(p)
    return paths


def init_client(api_key: str | None, base_url: str | None):
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError(
            "Missing dependency `google-genai`. Install with: pip install google-genai pillow"
        ) from exc

    key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError(
            "No API key found. Set GEMINI_API_KEY environment variable or pass --api-key."
        )

    http_opts: dict[str, Any] = {"api_version": "v1beta"}
    if base_url:
        http_opts["base_url"] = base_url.rstrip("/")

    return genai.Client(api_key=key, http_options=http_opts)


def generate_image_gemini(
    client,
    model: str,
    prompt: str,
    aspect_ratio: str,
    ref_paths: list[Path],
    out_path: Path,
) -> None:
    """Generate a single Asset Bible or 2x2 Storyboard Grid image via Gemini Image model."""
    from google.genai import types
    from PIL import Image

    contents: list[Any] = []
    for rp in ref_paths:
        contents.append(Image.open(rp))
    contents.append(prompt)

    config_kwargs: dict[str, Any] = {
        "response_modalities": ["IMAGE"],
    }
    if hasattr(types, "ImageConfig"):
        config_kwargs["image_config"] = types.ImageConfig(aspect_ratio=aspect_ratio)

    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(**config_kwargs),
    )

    saved = False
    for cand in getattr(response, "candidates", []) or []:
        for part in getattr(cand.content, "parts", []) or []:
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                out_path.parent.mkdir(parents=True, exist_ok=True)
                raw = inline.data
                if isinstance(raw, str):
                    raw = base64.b64decode(raw)
                out_path.write_bytes(raw)
                saved = True
                break
        if saved:
            break

    if not saved:
        raise RuntimeError(
            f"Model '{model}' returned no image bytes for {out_path.name}. "
            f"Response text: {getattr(response, 'text', '')[:300]}"
        )


def upload_and_wait_file(client, file_path: Path, poll_sec: float = 3.0):
    """Upload reference asset via Gemini Files API and wait until ACTIVE."""
    mime, _ = mimetypes.guess_type(str(file_path))
    mime = mime or "image/jpeg"
    uploaded = client.files.upload(file=str(file_path))
    while not uploaded.state or uploaded.state.name != "ACTIVE":
        if uploaded.state and uploaded.state.name == "FAILED":
            raise RuntimeError(f"File upload failed for {file_path}")
        time.sleep(poll_sec)
        uploaded = client.files.get(name=uploaded.name)
    return uploaded, mime


def generate_video_omni(
    client,
    model: str,
    prompt: str,
    duration_sec: int,
    aspect_ratio: str,
    resolution: str,
    ref_paths: list[Path],
    out_path: Path,
    poll_sec: float = 8.0,
) -> None:
    """Generate a 3s–15s native-ASMR video clip via Gemini Omni 1.2 Flash Interactions API."""
    if not (3 <= duration_sec <= 15):
        raise ValueError(f"Omni 1.2 Flash duration must be between 3 and 15 seconds, got {duration_sec}")
    if len(ref_paths) > 6:
        raise ValueError(f"Omni 1.2 Flash supports at most 6 reference images, got {len(ref_paths)}")

    inputs: list[dict[str, Any]] = []
    for rp in ref_paths:
        print(f"    Uploading reference: {rp.name} ...", flush=True)
        uploaded, mime = upload_and_wait_file(client, rp)
        inputs.append({"type": "image", "uri": uploaded.uri, "mime_type": mime})

    full_prompt = prompt
    if "NEVER split-screen" not in prompt:
        full_prompt = FULLSCREEN_GUARDRAIL.format(aspect_ratio=aspect_ratio) + prompt
    inputs.append({"type": "text", "text": full_prompt})

    print(
        f"    Submitting to {model} ({duration_sec}s, {aspect_ratio}, {resolution}, {len(ref_paths)} refs)...",
        flush=True,
    )
    interaction = client.interactions.create(
        model=model,
        background=True,
        input=inputs,
        response_format={
            "type": "video",
            "duration": f"{duration_sec}s",
            "aspect_ratio": aspect_ratio,
            "resolution": resolution,
        },
    )

    print(f"    Interaction ID: {interaction.id} (status: {interaction.status})", flush=True)
    while interaction.status in ("queued", "in_progress"):
        time.sleep(poll_sec)
        interaction = client.interactions.get(id=interaction.id)
        print(f"    Polling {interaction.id}: {interaction.status}", flush=True)

    if interaction.status != "completed":
        err = getattr(interaction, "error", "Unknown error")
        raise RuntimeError(f"Omni interaction {interaction.id} ended with status={interaction.status}: {err}")

    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Handle both `output_video.data` and generic `outputs` list across SDK minor versions
    video_bytes: bytes | None = None
    out_vid = getattr(interaction, "output_video", None)
    if out_vid and getattr(out_vid, "data", None):
        raw = out_vid.data
        video_bytes = base64.b64decode(raw) if isinstance(raw, str) else raw
    else:
        for item in getattr(interaction, "outputs", []) or []:
            if getattr(item, "type", "") == "video" and getattr(item, "data", None):
                raw = item.data
                video_bytes = base64.b64decode(raw) if isinstance(raw, str) else raw
                break

    if not video_bytes:
        raise RuntimeError(f"Interaction {interaction.id} completed but no video payload found.")

    out_path.write_bytes(video_bytes)
    print(f"    Saved video: {out_path} ({len(video_bytes) / (1024 * 1024):.2f} MB)", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Silent DIY Studio — Gemini Omni 1.2 Flash & Image API Runner"
    )
    parser.add_argument("manifest", help="Path to project_manifest.json")
    parser.add_argument(
        "--stage",
        choices=["assets", "grids", "videos", "all"],
        default="all",
        help="Which layer to run (default: all)",
    )
    parser.add_argument("--only", default=None, help="Run only a single item ID (e.g. GRID_A or CLIP_01)")
    parser.add_argument("--work-dir", default=None, help="Output project folder (defaults to manifest folder)")
    parser.add_argument(
        "--image-model",
        default=os.environ.get("SILENT_DIY_IMAGE_MODEL", "gemini-2.5-flash-image"),
        help="Gemini image model ID for assets & 2x2 grids",
    )
    parser.add_argument(
        "--video-model",
        default=os.environ.get("SILENT_DIY_VIDEO_MODEL", "gemini-omni-1.2-flash"),
        help="Video model ID (default: gemini-omni-1.2-flash)",
    )
    parser.add_argument(
        "--resolution",
        choices=["360p", "720p", "1080p", "4k"],
        default=None,
        help="Override video resolution for all clips (e.g. 720p for cheap drafts, 1080p for final)",
    )
    parser.add_argument("--api-key", default=None, help="Gemini API key (or set GEMINI_API_KEY)")
    parser.add_argument("--base-url", default=os.environ.get("GEMINI_BASE_URL"), help="Optional custom proxy base URL")
    parser.add_argument("--force", action="store_true", help="Regenerate files even if they already exist")
    parser.add_argument("--dry-run", action="store_true", help="Print resolved execution plan without calling API")
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    manifest = load_manifest(manifest_path)
    work_dir = Path(args.work_dir).resolve() if args.work_dir else manifest_path.parent

    # Build lookup of ID -> output Path across all layers
    id_to_path: dict[str, Path] = {}
    for item in manifest.get("assets", []):
        id_to_path[item["id"]] = work_dir / item["output"]
    for item in manifest.get("grids", []):
        id_to_path[item["id"]] = work_dir / item["output"]
    for item in manifest.get("videos", []):
        id_to_path[item["id"]] = work_dir / item["output"]

    stages = ["assets", "grids", "videos"] if args.stage == "all" else [args.stage]
    client = None if args.dry_run else init_client(args.api_key, args.base_url)

    for stage in stages:
        items = manifest.get(stage, [])
        print(f"\n=== Stage: {stage.upper()} ({len(items)} items) ===", flush=True)
        for item in items:
            iid = item["id"]
            if args.only and iid != args.only:
                continue
            out_path = id_to_path[iid]
            if out_path.exists() and not args.force and not args.dry_run:
                print(f"  [SKIP] {iid} already exists at {out_path} (use --force to overwrite)", flush=True)
                continue

            ref_ids = item.get("references", [])
            if args.dry_run:
                print(
                    f"  [DRY-RUN] {iid} -> {out_path} | aspect={item.get('aspect_ratio', '9:16')} "
                    f"| refs={ref_ids} | dur={item.get('duration_sec', '-')}",
                    flush=True,
                )
                continue

            ref_paths = resolve_ref_paths(ref_ids, id_to_path, work_dir)
            print(f"  [RUN] {iid} -> {out_path.name} (refs: {[p.name for p in ref_paths]})", flush=True)

            if stage in ("assets", "grids"):
                generate_image_gemini(
                    client=client,
                    model=item.get("model", args.image_model),
                    prompt=item["prompt"],
                    aspect_ratio=item.get("aspect_ratio", "16:9" if stage == "assets" else "9:16"),
                    ref_paths=ref_paths,
                    out_path=out_path,
                )
                print(f"    Saved image: {out_path}", flush=True)
            else:
                res = args.resolution or item.get("resolution", "1080p")
                generate_video_omni(
                    client=client,
                    model=item.get("model", args.video_model),
                    prompt=item["prompt"],
                    duration_sec=int(item.get("duration_sec", 8)),
                    aspect_ratio=item.get("aspect_ratio", "9:16"),
                    resolution=res,
                    ref_paths=ref_paths,
                    out_path=out_path,
                )

    print("\n[DONE] Requested stage(s) finished cleanly.")


if __name__ == "__main__":
    main()
