#!/usr/bin/env python3
"""
Frame Extractor: RealSense .bag → Image Sequence
=================================================
Extracts color frames from a recorded .bag file into a folder of JPEG/PNG images,
ready for COLMAP or 3D Gaussian Splatting ingestion.

Features:
  - Configurable frame sampling rate (every N frames or every K seconds)
  - Automatic blur detection — discards motion-blurred frames
  - Saves camera intrinsics to cameras.json (used by COLMAP / 3DGS loaders)
  - Optional progress bar (requires tqdm)

Usage:
    python extract_frames.py --bag data/raw_bags/session_001.bag --output data/images
    python extract_frames.py --bag data/raw_bags/session_001.bag --output data/images \\
        --every-n 3 --blur-threshold 80 --format png
"""

import argparse
import json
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

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False


# ───────────────────────────── Blur Detection ─────────────────────────────────
def laplacian_variance(img_bgr: "np.ndarray") -> float:
    """
    Estimate image sharpness via Laplacian variance.
    Higher = sharper. Blurry frames have variance < ~80.
    """
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


# ─────────────────────────── Intrinsics Serialiser ────────────────────────────
def intrinsics_to_dict(intr: "rs.intrinsics") -> dict:
    return {
        "width":  intr.width,
        "height": intr.height,
        "fx":     intr.fx,
        "fy":     intr.fy,
        "cx":     intr.ppx,
        "cy":     intr.ppy,
        "model":  str(intr.model),
        "coeffs": list(intr.coeffs),
    }


# ──────────────────────────── Core Extractor ──────────────────────────────────
class BagFrameExtractor:
    """Streams a RealSense .bag file and saves color frames as images."""

    def __init__(
        self,
        bag_path: Path,
        output_dir: Path,
        every_n_frames: int = 1,
        blur_threshold: float = 60.0,
        image_format: str = "jpg",
        jpeg_quality: int = 95,
    ):
        self.bag_path        = bag_path
        self.output_dir      = output_dir
        self.every_n_frames  = every_n_frames
        self.blur_threshold  = blur_threshold
        self.image_format    = image_format.lower().lstrip(".")
        self.jpeg_quality    = jpeg_quality

        self.output_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> dict:
        """Run extraction. Returns a summary dict."""
        pipeline = rs.pipeline()
        cfg = rs.config()
        cfg.enable_device_from_file(str(self.bag_path), repeat_playback=False)

        profile = pipeline.start(cfg)

        # Slow down playback to real-time for IMU sync correctness
        playback = profile.get_device().as_playback()
        playback.set_real_time(False)

        align = rs.align(rs.stream.color)

        total_read   = 0
        saved        = 0
        skipped_blur = 0
        intrinsics_saved = False
        cameras_info: dict = {}

        print(f"\n🔍  Extracting frames from: {self.bag_path.name}")
        print(f"    Output dir  : {self.output_dir}")
        print(f"    Sample rate : every {self.every_n_frames} frame(s)")
        print(f"    Blur cutoff : Laplacian variance ≥ {self.blur_threshold}\n")

        encode_params: list = []
        if self.image_format in ("jpg", "jpeg"):
            encode_params = [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality]

        try:
            while True:
                try:
                    frames = pipeline.wait_for_frames(timeout_ms=5000)
                except RuntimeError:
                    # End of bag file
                    break

                aligned = align.process(frames)
                color_frame = aligned.get_color_frame()
                if not color_frame:
                    continue

                total_read += 1

                # Save intrinsics once
                if not intrinsics_saved:
                    intr = color_frame.profile.as_video_stream_profile().intrinsics
                    cameras_info = intrinsics_to_dict(intr)
                    intrinsics_saved = True

                # Sampling
                if (total_read - 1) % self.every_n_frames != 0:
                    continue

                img = np.asanyarray(color_frame.get_data())

                # Blur check
                sharpness = laplacian_variance(img)
                if sharpness < self.blur_threshold:
                    skipped_blur += 1
                    print(f"  [skip] frame {total_read:05d}  blur={sharpness:.1f} < {self.blur_threshold}")
                    continue

                # Save
                fname = self.output_dir / f"frame_{saved:05d}.{self.image_format}"
                cv2.imwrite(str(fname), img, encode_params)
                saved += 1

                if saved % 50 == 0:
                    print(f"  Saved {saved} frames  (read {total_read}, blur-skipped {skipped_blur})")

        finally:
            pipeline.stop()

        # Write camera intrinsics
        if cameras_info:
            cam_path = self.output_dir.parent / "cameras.json"
            with open(cam_path, "w") as f:
                json.dump(cameras_info, f, indent=2)
            print(f"\n  ✓ Camera intrinsics saved to {cam_path}")

        summary = {
            "total_read":    total_read,
            "saved":         saved,
            "skipped_blur":  skipped_blur,
            "output_dir":    str(self.output_dir),
        }
        self._print_summary(summary)
        return summary

    @staticmethod
    def _print_summary(s: dict) -> None:
        print("\n" + "─" * 50)
        print("✅  Extraction complete")
        print(f"    Total frames read : {s['total_read']}")
        print(f"    Frames saved      : {s['saved']}")
        print(f"    Blur-discarded    : {s['skipped_blur']}")
        print(f"    Output directory  : {s['output_dir']}")
        print("─" * 50)
        print("\nNext step:  run scripts/run_colmap.sh to compute camera poses")


# ─────────────────────────────── CLI ──────────────────────────────────────────
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Extract color frames from a RealSense .bag file",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--bag", "-b", type=Path, required=True,
                   help=".bag file recorded by bag_recorder.py")
    p.add_argument("--output", "-o", type=Path, default=Path("data/images"),
                   help="Directory to save extracted frames")
    p.add_argument("--every-n", type=int, default=1,
                   help="Save every N-th frame (e.g. 2 = halve the count)")
    p.add_argument("--blur-threshold", type=float, default=60.0,
                   help="Laplacian variance minimum; frames below are discarded")
    p.add_argument("--format", choices=["jpg", "png"], default="jpg",
                   help="Output image format")
    p.add_argument("--quality", type=int, default=95,
                   help="JPEG quality (0-100, ignored for PNG)")
    return p.parse_args()


def main() -> None:
    args = parse_args()

    if not args.bag.exists():
        print(f"ERROR: bag file not found: {args.bag}")
        sys.exit(1)

    extractor = BagFrameExtractor(
        bag_path=args.bag,
        output_dir=args.output,
        every_n_frames=args.every_n,
        blur_threshold=args.blur_threshold,
        image_format=args.format,
        jpeg_quality=args.quality,
    )
    extractor.extract()


if __name__ == "__main__":
    main()
