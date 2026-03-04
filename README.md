# RealSense Exhibition Hall 3D Gaussian Splatting

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat&logo=python)](https://www.python.org/)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-22.04-orange?style=flat&logo=ubuntu)](https://ubuntu.com/)
[![License](https://img.shields.io/badge/License-Apache--2.0-green?style=flat)](LICENSE)
[![Hardware](https://img.shields.io/badge/Hardware-Intel%20D455-red?style=flat&logo=intel)](https://www.intel.com/content/www/us/en/developer/articles/intel-realsense/d400-series-getting-started.html)

A complete end-to-end pipeline for reconstructing exhibition halls using Intel RealSense D455 depth camera and 3D Gaussian Splatting.

---

## NEWS

- **[2026.03.03]** Project initialized — full pipeline from D455 capture to 3DGS training
- **[2026.03.03]** Supports D455 .bag recording, frame extraction, COLMAP SfM, and Gaussian Splatting training

---

## Introduction

This project provides a complete workflow for creating high-fidelity 3D digital twins of exhibition halls using the Intel RealSense D455 depth camera and 3D Gaussian Splatting (3DGS) rendering.

**Why Gaussian Splatting for Exhibition Halls?**

Compared to traditional mesh-based reconstruction (e.g., MeshRoom, Open3D), 3D Gaussian Splatting offers:
- **Superior handling of reflective surfaces** — glass cabinets, polished exhibits
- **Photorealistic novel-view synthesis** — walk through the hall in a browser
- **Efficient rendering** — real-time on modern GPUs

**Technical Approach**

We use the **pure Gaussian Splatting route**:
1. Handheld D455 walkthrough capture
2. Extract RGB frames + optional depth maps
3. COLMAP for camera pose estimation
4. Train 3D Gaussian model
5. Deploy to web / VR

---

## Pipeline Overview

```mermaid
flowchart TD
    A["📸 1. Data Capture<br/>D455 .bag recorder"] --> B["🔧 2. Preprocess<br/>Extract RGB + Depth"]
    B --> C["🗺️ 3. Structure-from-Motion<br/>COLMAP sparse reconstruction"]
    C --> D["🧠 4. Training<br/>3D Gaussian Splatting"]
    D --> E["🖥️ 5. Deployment<br/>Web / VR / Desktop"]
    
    B -->|optional| B2["Depth maps<br/>for depth-prior 3DGS"]
    C -->|fallback| C2["SLAM (ORB‑SLAM3)<br/>for texture‑poor scenes"]
    D -->|output| D2[".ply Gaussian model"]
    
    classDef subgraphStyle fill:#f9f9f9,stroke:#333,stroke-width:2px,stroke-dasharray:5 5,rx:10,ry:10,font-size:14px
    classDef nodeStyle fill:#e1f5fe,stroke:#0277bd,stroke-width:2px,rx:10,ry:10
    classDef outputStyle fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,rx:10,ry:10
    
    class A,B,C,D,E nodeStyle
    class D2 outputStyle
```

---

## Quick Start

> 🇨🇳 **中文版本**: [中文版 README](README_zh.md) | [中文文档](docs_zh/)

### 🔧 1. Environment Setup

Full environment setup guide: [Environment Setup](docs/environment_setup.md)

Includes: Conda environment, Python dependencies, Intel RealSense SDK, COLMAP, and 3D Gaussian Splatting CUDA extensions.

> **Note**: This project uses Git submodules. To clone the repository with all submodules:
> ```bash
> git clone --recursive https://github.com/<your-org>/realsense-exhibition-gs.git
> # Or if already cloned:
> git submodule update --init --recursive
> ```

### 📸 2. Data Capture

Connect D455 to your laptop and record a .bag file:

```bash
conda activate realsense-gs
python src/capture/bag_recorder.py --output data/raw_bags/exhibition_hall_001.bag --duration 300
```

For best results:
- Move slowly (< 5 cm/s) to avoid motion blur
- Maintain 70-80% overlap between frames
- Lock exposure to avoid flickering
- Cover each exhibit from 5-10 different angles

### 🔧 3. Preprocess

Extract RGB frames from the recorded .bag file:

```bash
python src/preprocess/extract_frames.py --bag data/raw_bags/exhibition_hall_001.bag --output data/images --every-n 2
```

### 🗺️ 4. Run COLMAP

Generate camera poses using Structure-from-Motion:

```bash
chmod +x scripts/run_colmap.sh
./scripts/run_colmap.sh --images data/images --output data/colmap_output
```

### 🧠 5. Train 3D Gaussian Splatting

```bash
chmod +x scripts/train_gaussian.sh
./scripts/train_gaussian.sh --scene data --iters 30000
```

### 🚀 6. Deployment

View the trained model:
- **Desktop**: Use SIBR Viewer
- **Web**: Three.js based viewer
- **VR**: Unity integration

See [Deployment](docs/deployment.md) for detailed instructions.

---

## Project Structure

```
realsense/
├── src/
│   ├── capture/
│   │   └── bag_recorder.py           # D455 .bag recording
│   └── preprocess/
│       ├── extract_frames.py          # RGB frame extraction
│       └── extract_depth.py          # Depth map extraction
├── scripts/
│   ├── run_colmap.sh                  # COLMAP SfM pipeline
│   └── train_gaussian.sh              # 3DGS training launcher
├── tools/
│   └── gaussian-splatting/            # 3DGS repository
├── data/
│   ├── raw_bags/                      # Recorded .bag files
│   ├── images/                        # Extracted RGB frames
│   ├── depth/                         # Extracted depth maps
│   └── colmap_output/                 # COLMAP sparse models
├── output/
│   ├── models/                        # Trained Gaussian models
│   └── renders/                       # Rendered videos/images
├── docs/
│   ├── environment_setup.md           # Detailed setup guide
│   ├── deployment.md                  # Web/VR deployment
│   ├── troubleshooting.md            # Common issues & solutions
│   └── slam_fallback.md               # SLAM for texture-poor scenes
├── configs/                           # Configuration files
├── assets/                            # Media and diagrams
├── requirements.txt                   # Python dependencies
├── README.md                          # This file
└── LICENSE                            # Apache 2.0
```

---

## Hardware Recommendations

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **GPU** | RTX 3060 12GB | RTX 3090/4090 24GB |
| **RAM** | 16GB | 32GB+ |
| **Storage** | 512GB SSD | 1TB+ NVMe SSD |
| **Camera** | D455 | D455 |

---

## Common Issues

Having trouble? Check our [Troubleshooting Guide](docs/troubleshooting.md) for solutions to common problems including:

- CUDA extension build failures
- COLMAP reconstruction failures
- Memory issues during training
- D455 detection problems

> **Data Management**: Large data files (images, COLMAP databases, trained models) are excluded from Git via `.gitignore`.
> - **Images**: Place your extracted frames in `data/images/`
> - **COLMAP**: Output will be generated in `data/colmap_output/`
> - **Models**: Trained models will be saved to `output/models/`

---

## Citation

```bibtex
@software{realsense-gs,
  author = {RealSense Exhibition Hall Team},
  title = {RealSense Exhibition Hall 3D Gaussian Splatting},
  year = {2026},
  month = March,
  version = {1.0.0},
  url = {https://github.com/<your-org>/realsense-exhibition-gs},
  license = {Apache-2.0}
}
```

---

## License

This project is released under the **Apache 2.0** license. See the [LICENSE](LICENSE) file for details.

---

## Acknowledgements

This project is built upon and inspired by several outstanding open-source projects:

- [Intel RealSense SDK](https://github.com/IntelRealSense/librealsense) — D455 camera drivers
- [3D Gaussian Splatting (Inria)](https://github.com/graphdeco-inria/gaussian-splatting) — Core training framework
- [COLMAP](https://colmap.github.io/) — Structure-from-Motion
- [OpenCV](https://opencv.org/) — Image processing
- [DN-Splatter](https://github.com/facebookresearch/dn-splatter) — Depth-prior Gaussian methods
