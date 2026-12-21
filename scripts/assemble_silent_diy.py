#!/usr/bin/env python3
"""Silent DIY Studio — Precision Multi-Clip Assembler, ASMR Audio Master & QA Tool.

Solves two real-world AI DIY post-production pain points:
  1. Frame-accurate multi-segment trimming (snip out 1-2s AI micro-glitches inside an 8s clip
     using exact scene-cut boundaries detected by `--detect-cuts`).
  2. Broadcast ASMR audio mastering: Omni 1.2 Flash native ASMR often arrives at -41 dB mean
     with 0 dB staple-gun spikes, making naive FFmpeg loudnorm sound whisper-quiet (-24 LUFS).
     Our soft-knee tanh + RMS mastering brings crisp sizzles, twine rubs, footsteps, meows,
     and cat purring cleanly to -14.5 LUFS without clipping!

Dependencies: numpy, scipy, opencv-python, ffmpeg / ffprobe on PATH.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from scipy.io import wavfile


def detect_scene_cuts(video_path: Path, threshold: float = 10.0) -> list[tuple[float, float]]:
    """Run ffmpeg scdet filter and return list of (timestamp_sec, score)."""
    cmd = [
        "ffmpeg",
        "-i", str(video_path),
        "-vf", f"scdet=threshold={threshold}",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    cuts: list[tuple[float, float]] = []
    pattern = re.compile(r"lavfi\.scd\.score:\s*([\d.]+),\s*lavfi\.scd\.time:\s*([\d.]+)")
    for line in proc.stderr.splitlines():
        m = pattern.search(line)
        if m:
            cuts.append((float(m.group(2)), float(m.group(1))))
    return cuts


def measure_lufs(video_path: Path) -> dict[str, str]:
    """Measure integrated LUFS and LRA via ffmpeg ebur128."""
    cmd = ["ffmpeg", "-i", str(video_path), "-vn", "-af", "ebur128", "-f", "null", "-"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    summary: dict[str, str] = {}
    lines = proc.stderr.splitlines()
    for line in lines[-15:]:
        m_i = re.search(r"^\s+I:\s+([-\d.]+ LUFS)", line)
        m_lra = re.search(r"^\s+LRA:\s+([-\d.]+ LU)", line)
        if m_i:
            summary["integrated"] = m_i.group(1)
        if m_lra:
            summary["lra"] = m_lra.group(1)
    return summary


def master_asmr_wav(raw_wav: Path, out_wav: Path, target_rms: float = 0.155, drive: float = 1.35) -> None:
    """Lift whisper-quiet native AI ASMR cleanly to ~-14.5 LUFS while taming sharp tool spikes."""
    sr, data = wavfile.read(str(raw_wav))
    x = data.astype(np.float64) / 32768.0
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)

    rms1 = float(np.sqrt(np.mean(x * x)))
    if rms1 > 1e-7:
        # Stage 1: normalize pre-drive RMS & apply gentle musical tanh saturation on loud tool hits
        x = x * (0.14 / rms1)
        x = np.tanh(x * drive) / math.tanh(drive)
        # Stage 2: final RMS calibration capped safely below -0.7 dBFS peak
        rms2 = float(np.sqrt(np.mean(x * x)))
        peak = float(np.max(np.abs(x)))
        gain = min(target_rms / max(rms2, 1e-7), 0.92 / max(peak, 1e-7))
        x = x * gain

    pcm = (np.clip(x, -1.0, 1.0) * 32767.0).astype(np.int16)
    wavfile.write(str(out_wav), sr, pcm)


def save_cover_and_qa_sheet(video_path: Path, cover_sec: float | None = None) -> tuple[Path, Path]:
    """Generate a 1fps QA contact sheet and crisp cover JPEG (Unicode-path safe)."""
    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        capture_output=True, text=True, check=True,
    )
    dur = float(probe.stdout.strip())
    n_frames = max(1, int(math.ceil(dur)))
    cols = min(7, max(4, int(math.ceil(math.sqrt(n_frames * 1.5)))))
    rows = int(math.ceil(n_frames / cols))

    qa_path = video_path.with_name(f"{video_path.stem}_qa_1fps.jpg")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(video_path),
            "-vf", f"fps=1,scale=270:480,tile={cols}x{rows}",
            "-frames:v", "1", "-loglevel", "error", str(qa_path),
        ],
        check=True,
    )

    # Extract cover frame (default: 88% into video where finished DIY + pet/hero payoff shines)
    t_cov = cover_sec if cover_sec is not None else max(0.5, dur - 1.2)
    cap = cv2.VideoCapture(str(video_path))
    cap.set(cv2.CAP_PROP_POS_MSEC, t_cov * 1000.0)
    ok, frame = cap.read()
    cap.release()
    cover_path = video_path.with_name(f"{video_path.stem}_cover.jpg")
    if ok and frame is not None:
        enc_ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 94])
        if enc_ok:
            cover_path.write_bytes(buf.tobytes())

    return qa_path, cover_path


def assemble_from_manifest(
    manifest_path: Path,
    out_path: Path,
    work_dir: Path,
    watermark: Path | None = None,
    target_rms: float = 0.155,
    cover_sec: float | None = None,
) -> dict[str, Any]:
    with manifest_path.open("r", encoding="utf-8") as f:
        manifest = json.load(f)

    vid_map = {v["id"]: work_dir / v["output"] for v in manifest.get("videos", [])}
    cut_list = manifest.get("assembly", {}).get("cuts", [])
    if not cut_list:
        # Default: concatenate all videos in manifest order untouched
        cut_list = [{"video_id": v["id"]} for v in manifest.get("videos", [])]

    input_paths: list[Path] = []
    path_to_idx: dict[Path, int] = {}
    segments: list[tuple[int, float | None, float | None]] = []

    for entry in cut_list:
        if "video_id" in entry and entry["video_id"] in vid_map:
            vp = vid_map[entry["video_id"]]
        elif "file" in entry:
            vp = (work_dir / entry["file"]).resolve()
        else:
            raise ValueError(f"Cut entry missing valid video_id or file: {entry}")

        if not vp.exists():
            raise FileNotFoundError(f"Clip not found for assembly: {vp}")

        if vp not in path_to_idx:
            path_to_idx[vp] = len(input_paths)
            input_paths.append(vp)
        idx = path_to_idx[vp]

        if "ranges" in entry:
            for r in entry["ranges"]:
                segments.append((idx, float(r[0]), float(r[1])))
        else:
            st = float(entry["start"]) if "start" in entry and entry["start"] is not None else None
            en = float(entry["end"]) if "end" in entry and entry["end"] is not None else None
            segments.append((idx, st, en))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="silent_diy_asm_"))
    raw_mkv = tmp_dir / "stitched_raw.mkv"
    raw_wav = tmp_dir / "raw.wav"
    master_wav = tmp_dir / "master.wav"

    # Build FFmpeg filter_complex with uniform 1080x1920 @ 24fps + 48kHz stereo normalization
    ff_inputs: list[str] = []
    for p in input_paths:
        ff_inputs.extend(["-i", str(p)])
    wm_idx: int | None = None
    if watermark is not None:
        wm_idx = len(input_paths)
        ff_inputs.extend(["-i", str(watermark)])

    filters: list[str] = []
    concat_labels: list[str] = []
    for si, (in_i, st, en) in enumerate(segments):
        v_chain = [f"[{in_i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=24,setsar=1"]
        a_chain = [f"[{in_i}:a]aresample=48000,aformat=channel_layouts=stereo"]
        if st is not None or en is not None:
            t_args = []
            if st is not None:
                t_args.append(f"start={st:.3f}")
            if en is not None:
                t_args.append(f"end={en:.3f}")
            ts = ":".join(t_args)
            v_chain.append(f"trim={ts},setpts=PTS-STARTPTS")
            a_chain.append(f"atrim={ts},asetpts=PTS-STARTPTS")
        else:
            v_chain.append("setpts=PTS-STARTPTS")
            a_chain.append("asetpts=PTS-STARTPTS")

        vl, al = f"v{si}", f"a{si}"
        filters.append(",".join(v_chain) + f"[{vl}]")
        filters.append(",".join(a_chain) + f"[{al}]")
        concat_labels.append(f"[{vl}][{al}]")

    filters.append(f"{''.join(concat_labels)}concat=n={len(segments)}:v=1:a=1[vcat][acat]")

    final_v = "vcat"
    if wm_idx is not None:
        filters.append(f"[{wm_idx}:v]scale=135:-1[wm]")
        filters.append(f"[vcat][wm]overlay=W-w-28:H-h-28[vout]")
        final_v = "vout"

    # Step 1: Stitch video + uncompressed PCM audio
    subprocess.run(
        [
            "ffmpeg", "-y",
            *ff_inputs,
            "-filter_complex", ";".join(filters),
            "-map", f"[{final_v}]",
            "-map", "[acat]",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
            "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "fast",
            "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
            "-loglevel", "error",
            str(raw_mkv),
        ],
        check=True,
    )

    # Step 2: Extract PCM WAV & master ASMR audio cleanly to ~-14.5 LUFS
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_mkv), "-vn", "-c:a", "pcm_s16le", "-loglevel", "error", str(raw_wav)],
        check=True,
    )
    master_asmr_wav(raw_wav, master_wav, target_rms=target_rms)

    # Step 3: Final social-universal mux (H.264 High L4.1 + AAC-LC 48kHz + faststart)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(raw_mkv),
            "-i", str(master_wav),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart",
            "-loglevel", "error",
            str(out_path),
        ],
        check=True,
    )

    # Step 4: QA contact sheet, cover JPEG & LUFS measurement
    qa_path, cover_path = save_cover_and_qa_sheet(out_path, cover_sec=cover_sec)
    lufs = measure_lufs(out_path)

    # Cleanup temp files
    for p in (raw_mkv, raw_wav, master_wav):
        if p.exists():
            p.unlink()
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    return {
        "output": str(out_path),
        "size_mb": round(out_path.stat().st_size / (1024 * 1024), 2),
        "segments_stitched": len(segments),
        "loudness": lufs,
        "qa_contact_sheet": str(qa_path),
        "cover": str(cover_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Silent DIY Studio — Precision Assembler & ASMR Audio Master")
    parser.add_argument("manifest", nargs="?", help="Path to project_manifest.json")
    parser.add_argument("-o", "--output", default=None, help="Output MP4 path")
    parser.add_argument("--work-dir", default=None, help="Base folder resolving relative paths in manifest")
    parser.add_argument("--watermark", default=None, help="Optional PNG logo watermark for bottom-right corner")
    parser.add_argument("--target-rms", type=float, default=0.155, help="ASMR mastering RMS target (0.155 ≈ -14.5 LUFS)")
    parser.add_argument("--cover-sec", type=float, default=None, help="Timestamp (s) for _cover.jpg extraction")
    parser.add_argument("--detect-cuts", default=None, help="Inspect exact scdet scene cut timestamps of a single MP4")
    parser.add_argument("--threshold", type=float, default=10.0, help="scdet threshold (default: 10.0)")
    args = parser.parse_args()

    if args.detect_cuts:
        cuts = detect_scene_cuts(Path(args.detect_cuts), threshold=args.threshold)
        print(json.dumps({"file": args.detect_cuts, "cuts_sec": [{"time": t, "score": s} for t, s in cuts]}, indent=2))
        return

    if not args.manifest or not args.output:
        parser.error("Provide both `manifest` and `-o/--output` (or use `--detect-cuts <clip.mp4>`).")

    manifest_path = Path(args.manifest).resolve()
    work_dir = Path(args.work_dir).resolve() if args.work_dir else manifest_path.parent
    wm = Path(args.watermark).resolve() if args.watermark else None

    result = assemble_from_manifest(
        manifest_path=manifest_path,
        out_path=Path(args.output).resolve(),
        work_dir=work_dir,
        watermark=wm,
        target_rms=args.target_rms,
        cover_sec=args.cover_sec,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
