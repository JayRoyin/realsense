#!/usr/bin/env python3
"""
3DGS to PLY Exporter for Blender Visualization
==============================================

This script exports a trained 3D Gaussian Splatting model to a PLY file
compatible with the 3DGS Render Blender addon by KIRI Engine.

Usage:
    python src/export_ply.py --model_path output/models/your_model
    python src/export_ply.py --model_path output/models/your_model --output scene.ply

The exported PLY can be imported directly into Blender using the
3DGS Render addon: https://github.com/Kiri-Innovation/3dgs-render-blender-addon
"""

import os
import sys
import argparse
from pathlib import Path

import torch
import numpy as np
from plyfile import PlyData, PlyElement

def parse_args():
    parser = argparse.ArgumentParser(
        description="Export trained 3DGS model to PLY for Blender visualization"
    )
    parser.add_argument(
        "--model_path",
        type=str,
        required=True,
        help="Path to the trained 3DGS model directory"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output PLY file path (default: <model_path>/scene.ply)"
    )
    parser.add_argument(
        "--iteration",
        type=int,
        default=None,
        help="Specific iteration to load (default: latest)"
    )
    return parser.parse_args()


def load_gaussian_model(model_path, iteration=None):
    """Load a trained Gaussian model from checkpoint."""
    sys.path.insert(0, str(Path(__file__).parent.parent / "tools" / "gaussian-splatting"))
    
    from scene.gaussian_model import GaussianModel
    from arguments import ModelParams
    
    model_path = Path(model_path)
    
    # Find checkpoint
    if iteration is None:
        # Find latest iteration
        checkpoints = list(model_path.glob("chkpnt*.pth"))
        if not checkpoints:
            raise FileNotFoundError(f"No checkpoints found in {model_path}")
        latest = max(checkpoints, key=lambda p: int(p.stem.replace("chkpnt", "")))
        checkpoint_path = latest
    else:
        checkpoint_path = model_path / f"chkpnt{iteration}.pth"
    
    if not checkpoint_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: {checkpoint_path}")
    
    print(f"Loading checkpoint: {checkpoint_path}")
    
    # Load checkpoint
    checkpoint = torch.load(checkpoint_path, map_location="cpu")
    
    # Get gaussian model arguments from checkpoint
    gauss_args = checkpoint["gs_args"]
    
    # Create Gaussian model
    gaussian_model = GaussianModel(
        gauss_args.sh_degree,
        gauss_args.sh_degree_interval
    )
    
    # Load state
    gaussian_model.load_state_dict(checkpoint["gaussians"], strict=False)
    gaussian_model.eval()
    
    return gaussian_model


def export_to_ply(gaussian_model, output_path):
    """Export Gaussian model to PLY format."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Extract data
    xyz = gaussian_model._xyz.detach().cpu().numpy()
    normals = np.zeros_like(xyz)
    
    # Colors (DC component)
    f_dc = gaussian_model._features_dc.detach().cpu().numpy()
    # f_dc shape: (N, 3, 1) -> transpose to (N, 1, 3) then flatten
    colors = f_dc.transpose(1, 2).reshape(-1, 3)
    
    # Opacity
    opacities = gaussian_model._opacity.detach().cpu().numpy()
    
    # Scale
    scales = gaussian_model._scaling.detach().cpu().numpy()
    
    # Rotation (quaternion)
    rotations = gaussian_model._rotation.detach().cpu().numpy()
    
    # Build PLY attributes
    n_points = xyz.shape[0]
    print(f"Exporting {n_points} Gaussians to {output_path}")
    
    # Prepare structured array
    dtype = [
        ("x", "f4"), ("y", "f4"), ("z", "f4"),
        ("nx", "f4"), ("ny", "f4"), ("nz", "f4"),
        ("f_dc_0", "f4"), ("f_dc_1", "f4"), ("f_dc_2", "f4"),
        ("opacity", "f4"),
        ("scale_0", "f4"), ("scale_1", "f4"), ("scale_2", "f4"),
        ("rot_0", "f4"), ("rot_1", "f4"), ("rot_2", "f4"), ("rot_3", "f4"),
    ]
    
    vertices = np.empty(n_points, dtype=dtype)
    
    # Fill attributes
    vertices["x"] = xyz[:, 0]
    vertices["y"] = xyz[:, 1]
    vertices["z"] = xyz[:, 2]
    vertices["nx"] = normals[:, 0]
    vertices["ny"] = normals[:, 1]
    vertices["nz"] = normals[:, 2]
    vertices["f_dc_0"] = colors[:, 0]
    vertices["f_dc_1"] = colors[:, 1]
    vertices["f_dc_2"] = colors[:, 2]
    vertices["opacity"] = opacities[:, 0]
    vertices["scale_0"] = scales[:, 0]
    vertices["scale_1"] = scales[:, 1]
    vertices["scale_2"] = scales[:, 2]
    vertices["rot_0"] = rotations[:, 0]
    vertices["rot_1"] = rotations[:, 1]
    vertices["rot_2"] = rotations[:, 2]
    vertices["rot_3"] = rotations[:, 3]
    
    # Write PLY
    el = PlyElement.describe(vertices, "vertex")
    PlyData([el]).write(str(output_path))
    
    print(f"✓ Exported to {output_path}")
    return output_path


def main():
    args = parse_args()
    
    # Determine output path
    if args.output:
        output_path = args.output
    else:
        output_path = Path(args.model_path) / "scene.ply"
    
    # Load and export
    model = load_gaussian_model(args.model_path, args.iteration)
    export_to_ply(model, output_path)
    
    print("\n" + "=" * 60)
    print("Export complete!")
    print(f"PLY file: {output_path}")
    print("\nTo view in Blender:")
    print(f"1. Install 3DGS Render addon from:")
    print(f"   https://github.com/Kiri-Innovation/3dgs-render-blender-addon")
    print(f"2. Open Blender, go to Edit > Preferences > Add-ons")
    print(f"3. Install the addon (ZIP file from releases)")
    print(f"4. Import: File > Import > 3DGS (.ply)")
    print("=" * 60)


if __name__ == "__main__":
    main()
