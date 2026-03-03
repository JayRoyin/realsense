#!/usr/bin/env python3
"""
D455 Exhibition Hall Data Capture Script
========================================
Records synchronized RGB + Depth + IMU streams from Intel RealSense D455
into a .bag file for subsequent 3D Gaussian Splatting reconstruction.

Usage:
    python bag_recorder.py --output data/raw_bags/session_001.bag --duration 120
    python bag_recorder.py --output data/raw_bags/session_001.bag  # manual stop with Ctrl+C

Requirements:
    pip install pyrealsense2 opencv-python numpy
"""

import argparse
import signal
import sys
import time
from pathlib import Path

import cv2
import numpy as np

try:
    import pyrealsense2 as rs
except ImportError:
    raise ImportError(
        "pyrealsense2 not found. Install with:\n"
        "  pip install pyrealsense2\n"
        "Or build from source: https://github.com/IntelRealSense/librealsense"
    )


# ────────────────────────── Default Camera Settings ──────────────────────────
# D455 optimal settings for exhibition-hall Gaussian Splatting capture
DEFAULT_CONFIG = {
    # Color stream
    "color_width": 1280,
    "color_height": 720,
    "color_fps": 15,  # Lower FPS → less motion blur, better quality frames
    # Depth stream (aligned to color)
    "depth_width": 1280,
    "depth_height": 720,
    "depth_fps": 15,
    # IMU
    "enable_imu": True,
    # Exposure (0 = auto, >0 = manual microseconds)
    # Manual exposure is STRONGLY recommended for consistent lighting in halls
    "color_exposure": 166,   # ~1/6000s; adjust for your venue lighting
    "color_gain": 64,
    # White balance (0 = auto)
    "color_white_balance": 4600,  # Warm indoor lighting; 0 for auto
    # Depth post-processing
    "depth_laser_power": 240,  # 0-360; higher = better range in bright environments
}


class D455Recorder:
    """RealSense D455 bag file recorder optimised for large-scene capture."""

    def __init__(self, output_path: Path, config: dict):
        self.output_path = output_path
        self.config = config
        self.pipeline: rs.pipeline | None = None
        self.running = False

        output_path.parent.mkdir(parents=True, exist_ok=True)

    # ───────────────────── Pipeline Configuration ─────────────────────────
    def _build_rs_config(self) -> rs.config:
        cfg = rs.config()

        # Color stream
        cfg.enable_stream(
            rs.stream.color,
            self.config["color_width"],
            self.config["color_height"],
            rs.format.bgr8,
            self.config["color_fps"],
        )

        # Depth stream
        cfg.enable_stream(
            rs.stream.depth,
            self.config["depth_width"],
            self.config["depth_height"],
            rs.format.z16,
            self.config["depth_fps"],
        )

        # IMU streams
        if self.config["enable_imu"]:
            cfg.enable_stream(rs.stream.accel, rs.format.motion_xyz32f, 200)
            cfg.enable_stream(rs.stream.gyro,  rs.format.motion_xyz32f, 400)

        # Record to bag file
        cfg.enable_record_to_file(str(self.output_path))

        return cfg

    def _apply_camera_settings(self, profile: rs.pipeline_profile) -> None:
        """Lock exposure, white balance, and laser power for consistent captures."""
        color_sensor = profile.get_device().first_color_sensor()

        # Disable auto-exposure and set manual values
        if self.config["color_exposure"] > 0:
            color_sensor.set_option(rs.option.enable_auto_exposure, 0)
            color_sensor.set_option(rs.option.exposure, self.config["color_exposure"])
            color_sensor.set_option(rs.option.gain, self.config["color_gain"])
            print(f"  ✓ Manual exposure: {self.config['color_exposure']} μs  "
                  f"gain: {self.config['color_gain']}")
        else:
            color_sensor.set_option(rs.option.enable_auto_exposure, 1)
            print("  ✓ Auto exposure enabled")

        # Disable auto-white balance
        if self.config["color_white_balance"] > 0:
            color_sensor.set_option(rs.option.enable_auto_white_balance, 0)
            color_sensor.set_option(rs.option.white_balance,
                                    self.config["color_white_balance"])
            print(f"  ✓ Manual white balance: {self.config['color_white_balance']} K")
        else:
            color_sensor.set_option(rs.option.enable_auto_white_balance, 1)
            print("  ✓ Auto white balance enabled")

        # Laser power for depth
        depth_sensor = profile.get_device().first_depth_sensor()
        depth_sensor.set_option(rs.option.laser_power, self.config["depth_laser_power"])
        print(f"  ✓ Laser power: {self.config['depth_laser_power']}")

    # ──────────────────────────── Recording Loop ───────────────────────────
    def start(self, duration: "float | None" = None) -> None:
        """Start recording. If duration is None, record until Ctrl+C."""
        self.pipeline = rs.pipeline()
        assert self.pipeline is not None
        rs_config = self._build_rs_config()

        print("\n🎥  D455 Exhibition Hall Recorder")
        print(f"    Output : {self.output_path}")
        print(f"    Color  : {self.config['color_width']}×{self.config['color_height']} "
              f"@ {self.config['color_fps']} fps")
        print(f"    Depth  : {self.config['depth_width']}×{self.config['depth_height']} "
              f"@ {self.config['depth_fps']} fps")
        print(f"    IMU    : {'on' if self.config['enable_imu'] else 'off'}")

        profile = self.pipeline.start(rs_config)
        self._apply_camera_settings(profile)

        self.running = True
        start_time = time.time()
        frame_count = 0

        align = rs.align(rs.stream.color)

        print("\n  Press Ctrl+C to stop recording\n")
        print("  TIP: Move slowly — aim for <5 cm/s translation")
        print("  TIP: Keep 70-80% frame overlap between positions\n")

        try:
            while self.running:
                frames = self.pipeline.wait_for_frames(timeout_ms=5000)
                aligned = align.process(frames)

                color_frame = aligned.get_color_frame()
                depth_frame = aligned.get_depth_frame()

                if not color_frame or not depth_frame:
                    continue

                frame_count += 1
                elapsed = time.time() - start_time

                # Live preview (press 'q' to stop)
                color_img = np.asanyarray(color_frame.get_data())
                cv2.putText(
                    color_img,
                    f"REC  t={elapsed:.1f}s  frames={frame_count}",
                    (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2,
                )
                cv2.imshow("D455 Preview (q to stop)", color_img)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

                if duration and elapsed >= duration:
                    print(f"\n  ⏱  Duration {duration}s reached — stopping.")
                    break

        except KeyboardInterrupt:
            print("\n  ⏹  Interrupted by user.")
        finally:
            self.stop()
            elapsed = time.time() - start_time
            print(f"\n✅  Recording complete")
            print(f"    Duration : {elapsed:.1f} s")
            print(f"    Frames   : {frame_count}")
            print(f"    Output   : {self.output_path}")
            print(f"    File size: {self.output_path.stat().st_size / 1e6:.1f} MB")

    def stop(self) -> None:
        self.running = False
        if self.pipeline is not None:
            try:
                self.pipeline.stop()
            except RuntimeError:
                # Pipeline may not have started properly
                pass
        cv2.destroyAllWindows()


# ───────────────────────────────── CLI ────────────────────────────────────────
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Record D455 RGB+Depth+IMU streams to a .bag file",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=Path("data/raw_bags/capture.bag"),
        help="Path to the output .bag file",
    )
    parser.add_argument(
        "--duration", "-d",
        type=float,
        default=None,
        help="Recording duration in seconds (default: record until Ctrl+C)",
    )
    parser.add_argument(
        "--color-fps", type=int, default=DEFAULT_CONFIG["color_fps"],
        help="Color stream frame rate (lower = sharper for slow walks)",
    )
    parser.add_argument(
        "--resolution",
        choices=["720p", "1080p"],
        default="720p",
        help="Color and depth resolution",
    )
    parser.add_argument(
        "--exposure",
        type=int,
        default=DEFAULT_CONFIG["color_exposure"],
        help="Manual color exposure in microseconds (0 = auto, NOT recommended)",
    )
    parser.add_argument(
        "--white-balance",
        type=int,
        default=DEFAULT_CONFIG["color_white_balance"],
        help="White balance in Kelvin (0 = auto)",
    )
    parser.add_argument(
        "--no-imu",
        action="store_true",
        help="Disable IMU recording",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    config = dict(DEFAULT_CONFIG)
    config["color_fps"] = args.color_fps
    config["depth_fps"] = args.color_fps
    config["color_exposure"] = args.exposure
    config["color_white_balance"] = args.white_balance
    config["enable_imu"] = not args.no_imu

    if args.resolution == "1080p":
        config["color_width"] = 1920
        config["color_height"] = 1080
        config["depth_width"] = 1280   # D455 depth max is 1280×720
        config["depth_height"] = 720

    recorder = D455Recorder(output_path=args.output, config=config)

    # Graceful Ctrl+C handling
    signal.signal(signal.SIGINT, lambda *_: recorder.stop())

    recorder.start(duration=args.duration)


if __name__ == "__main__":
    main()
