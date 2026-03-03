#!/usr/bin/env python3
"""
Depth Frame Extractor: RealSense .bag → 16-bit PNG Depth Maps
=============================================================
Extracts depth frames from a .bag file and saves them as 16-bit PNG images,
aligned to the color stream. Compatible with depth-prior Gaussian Splatting
variants (e.g., Depth-regularized 3DGS, DN-Splatter).

Output format:
  - 16-bit PNG, values in millimetres (matching the D455's depth unit)
  - Aligned to corresponding color frames (same indices as extract_frames.py)

Usage:
    python extract_depth.py --bag data/raw_bags/session_001.bag \\
                            --output data/depth \\
                            --every-n 1
"""

import argparse
import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
    import pyrealsense2 as rs
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Install with:  pip install pyrealsense2 opencv-python numpy")
    sys.exit(1)


# ─────────────────────── Depth Colorisation Helper ────────────────────────────
def colorize_depth(depth_mm: "np.ndarray", max_depth_mm: int = 6000) -> "np.ndarray":
    """Create a false-colour depth preview image (BGR) for visual inspection."""
    clipped = np.clip(depth_mm, 0, max_depth_mm).astype(np.float32)
    normalized = (clipped / max_depth_mm * 255).astype(np.uint8)
    return cv2.applyColorMap(normalized, cv2.COLORMAP_JET)


# ────────────────────────── Core Extractor ────────────────────────────────────
class DepthExtractor:
    """Extract depth maps from a RealSense .bag file, aligned to color."""

    def __init__(
        self,
        bag_path: Path,
        output_dir: Path,
        every_n_frames: int = 1,
        save_preview: bool = False,
    ):
        self.bag_path       = bag_path
        self.output_dir     = output_dir
        self.every_n_frames = every_n_frames
        self.save_preview   = save_preview

        self.output_dir.mkdir(parents=True, exist_ok=True)
        if save_preview:
            (self.output_dir / "preview").mkdir(exist_ok=True)

    def extract(self) -> dict:
        pipeline = rs.pipeline()
        cfg = rs.config()
        cfg.enable_device_from_file(str(self.bag_path), repeat_playback=False)

        profile = pipeline.start(cfg)
        playback = profile.get_device().as_playback()
        playback.set_real_time(False)

        # Spatial + temporal filters improve depth quality
        spatial_filter  = rs.spatial_filter()
        temporal_filter = rs.temporal_filter()
        hole_filling    = rs.hole_filling_filter()

        align = rs.align(rs.stream.color)

        total_read = 0
        saved      = 0

        print(f"\n🔍  Extracting depth maps from: {self.bag_path.name}")
        print(f"    Output dir  : {self.output_dir}")
        print(f"    Sample rate : every {self.every_n_frames} frame(s)\n")

        try:
            while True:
                try:
                    frames = pipeline.wait_for_frames(timeout_ms=5000)
                except RuntimeError:
                    break  # End of file

                aligned = align.process(frames)
                depth_frame = aligned.get_depth_frame()
                if not depth_frame:
                    continue

                total_read += 1
                if (total_read - 1) % self.every_n_frames != 0:
                    continue

                # Apply post-processing filters
                depth_frame = spatial_filter.process(depth_frame)
                depth_frame = temporal_filter.process(depth_frame)
                depth_frame = hole_filling.process(depth_frame)

                # Raw depth array (in depth units, default 0.001 m = 1 mm)
                depth_mm = np.asanyarray(depth_frame.get_data())  # uint16

                # Save as 16-bit PNG (lossless, preserves full mm precision)
                out_path = self.output_dir / f"depth_{saved:05d}.png"
                cv2.imwrite(str(out_path), depth_mm)

                # Optional false-colour preview
                if self.save_preview:
                    preview = colorize_depth(depth_mm)
                    cv2.imwrite(
                        str(self.output_dir / "preview" / f"preview_{saved:05d}.jpg"),
                        preview,
                        [cv2.IMWRITE_JPEG_QUALITY, 85],
                    )

                saved += 1
                if saved % 50 == 0:
                    print(f"  Saved {saved} depth maps  (read {total_read})")

        finally:
            pipeline.stop()

        summary = {
            "total_read": total_read,
            "saved":      saved,
            "output_dir": str(self.output_dir),
        }
        self._print_summary(summary)
        return summary

    @staticmethod
    def _print_summary(s: dict) -> None:
        print("\n" + "─" * 50)
        print("✅  Depth extraction complete")
        print(f"    Total frames read : {s['total_read']}")
        print(f"    Depth maps saved  : {s['saved']}")
        print(f"    Output directory  : {s['output_dir']}")
        print("─" * 50)
        print(
            "\nDepth maps are 16-bit PNG files (values in mm).\n"
            "To use with depth-prior 3DGS, reference them in your training config."
        )


# ────────────────────────────── CLI ───────────────────────────────────────────
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Extract 16-bit depth maps from a RealSense .bag file",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--bag", "-b", type=Path, required=True,
                   help=".bag file recorded by bag_recorder.py")
    p.add_argument("--output", "-o", type=Path, default=Path("data/depth"),
                   help="Directory to save depth PNG files")
    p.add_argument("--every-n", type=int, default=1,
                   help="Save every N-th frame (should match extract_frames.py --every-n)")
    p.add_argument("--preview", action="store_true",
                   help="Also save false-colour JPEG previews for visual inspection")
    return p.parse_args()


def main() -> None:
    args = parse_args()

    if not args.bag.exists():
        print(f"ERROR: bag file not found: {args.bag}")
        sys.exit(1)

    extractor = DepthExtractor(
        bag_path=args.bag,
        output_dir=args.output,
        every_n_frames=args.every_n,
        save_preview=args.preview,
    )
    extractor.extract()


if __name__ == "__main__":
    main()
