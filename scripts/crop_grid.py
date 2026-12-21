#!/usr/bin/env python3
"""Crop a 2x2 storyboard grid image cleanly into 4 borderless 9:16 single panels.

Uses numpy.fromfile + cv2.imdecode / cv2.imencode so Unicode Windows paths work reliably.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


def crop_2x2_grid(grid_path: Path, out_dir: Path, prefix: str = "panel", pad: int = 12) -> list[Path]:
    raw = np.fromfile(str(grid_path), dtype=np.uint8)
    img = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"Failed to read image: {grid_path}")

    h, w = img.shape[:2]
    mx, my = w // 2, h // 2
    boxes = [
        (0, my - pad, 0, mx - pad),      # top-left
        (0, my - pad, mx + pad, w),      # top-right
        (my + pad, h, 0, mx - pad),      # bottom-left
        (my + pad, h, mx + pad, w),      # bottom-right
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for i, (y0, y1, x0, x1) in enumerate(boxes, start=1):
        crop = img[y0:y1, x0:x1]
        out_p = out_dir / f"{prefix}_{i:02d}.jpg"
        ok, buf = cv2.imencode(".jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
        if not ok:
            raise RuntimeError(f"Failed to encode panel {i}")
        out_p.write_bytes(buf.tobytes())
        saved.append(out_p)
    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description="Split a 4K 2x2 storyboard grid into 4 clean single frames")
    parser.add_argument("grid", help="Path to 2x2 grid image")
    parser.add_argument("-o", "--out-dir", required=True, help="Output directory")
    parser.add_argument("--prefix", default="panel", help="Filename prefix (default: panel)")
    parser.add_argument("--pad", type=int, default=12, help="Pixels to trim around center divider (default: 12)")
    args = parser.parse_args()

    paths = crop_2x2_grid(Path(args.grid), Path(args.out_dir), prefix=args.prefix, pad=args.pad)
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()
