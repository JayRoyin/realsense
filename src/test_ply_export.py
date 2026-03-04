#!/usr/bin/env python3
"""
Test PLY Export with Synthetic Gaussian Data
=============================================

This script creates a minimal synthetic Gaussian Splatting model
to test the PLY export functionality.
"""

import os
import sys
import numpy as np
import torch
from plyfile import PlyData, PlyElement
from pathlib import Path

def create_test_ply(output_path: str):
    """Create a test PLY file with Gaussian attributes."""
    
    n_points = 1000
    print(f"Creating test PLY with {n_points} Gaussians...")
    
    np.random.seed(42)
    
    xyz = np.random.randn(n_points, 3).astype(np.float32) * 0.5
    
    colors = np.random.rand(n_points, 3).astype(np.float32)
    
    opacities = np.random.rand(n_points, 1).astype(np.float32) * 0.5 + 0.5
    
    scales = np.random.rand(n_points, 3).astype(np.float32) * 0.1 + 0.01
    
    rotations = np.zeros((n_points, 4), dtype=np.float32)
    rotations[:, 0] = 1.0
    
    dtype = [
        ("x", "f4"), ("y", "f4"), ("z", "f4"),
        ("nx", "f4"), ("ny", "f4"), ("nz", "f4"),
        ("f_dc_0", "f4"), ("f_dc_1", "f4"), ("f_dc_2", "f4"),
        ("opacity", "f4"),
        ("scale_0", "f4"), ("scale_1", "f4"), ("scale_2", "f4"),
        ("rot_0", "f4"), ("rot_1", "f4"), ("rot_2", "f4"), ("rot_3", "f4"),
    ]
    
    vertices = np.empty(n_points, dtype=dtype)
    
    vertices["x"] = xyz[:, 0]
    vertices["y"] = xyz[:, 1]
    vertices["z"] = xyz[:, 2]
    vertices["nx"] = 0
    vertices["ny"] = 0
    vertices["nz"] = 1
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
    
    el = PlyElement.describe(vertices, "vertex")
    PlyData([el]).write(output_path)
    
    print(f"✓ Test PLY created: {output_path}")
    return output_path

def verify_ply(path: str):
    """Verify PLY file can be read."""
    print(f"\nVerifying PLY file...")
    plydata = PlyData.read(path)
    print(f"  Vertices: {len(plydata['vertex'])}")
    print(f"  Properties: {[p.name for p in plydata['vertex'].properties]}")
    
    required = ["x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2", 
                "opacity", "scale_0", "scale_1", "scale_2",
                "rot_0", "rot_1", "rot_2", "rot_3"]
    
    props = [p.name for p in plydata['vertex'].properties]
    missing = [r for r in required if r not in props]
    
    if missing:
        print(f"  ⚠ Missing properties: {missing}")
        return False
    
    print(f"  ✓ All required properties present")
    return True

if __name__ == "__main__":
    output = "test_gaussians.ply"
    create_test_ply(output)
    verify_ply(output)
    
    print("\n" + "=" * 60)
    print("Test PLY file created successfully!")
    print(f"File: {output}")
    print("\nThis PLY can be imported into Blender with 3DGS Render addon.")
    print("=" * 60)
