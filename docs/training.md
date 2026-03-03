# Training

Guide for running COLMAP and 3D Gaussian Splatting training.

---

## Overview

The training pipeline consists of two stages:

1. **COLMAP** — Structure from Motion to generate camera poses
2. **3DGS Training** — Train Gaussian primitives

---

## Step 1: COLMAP

### Running COLMAP

```bash
chmod +x scripts/run_colmap.sh
./scripts/run_colmap.sh --images data/images --output data/colmap_output
```

### What COLMAP Does

1. **Feature Extraction** — Detects SIFT keypoints
2. **Feature Matching** — Matches features between frames
3. **Sparse Reconstruction** — Creates 3D point cloud with camera poses

### Expected Output

```
data/colmap_output/
└── sparse/
    └── 0/
        ├── cameras.bin   # Camera intrinsics
        ├── images.bin    # Camera extrinsics
        └── points3D.bin  # 3D point cloud
```

### COLMAP Options

Edit `scripts/run_colmap.sh` to customize:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `max_image_size` | 3200 | Max image dimension |
| `max_num_features` | 8192 | Max SIFT features per image |
| `overlap` | 20 | Sequential match overlap |

### Verification

Check reconstruction quality:

```bash
colmap model_analyzer --path data/colmap_output/sparse/0
```

Expected output shows:
- Number of registered images
- Number of 3D points
- Average observations per point

---

## Step 2: 3DGS Training

### Basic Training

```bash
chmod +x scripts/train_gaussian.sh
./scripts/train_gaussian.sh --scene data
```

### Training Options

| Option | Default | Description |
|--------|---------|-------------|
| `--scene` | (required) | Data directory |
| `--output` | `output/models/...` | Output directory |
| `--iters` | 30000 | Training iterations |
| `--resolution` | -1 | Resolution scale |

### Example Commands

```bash
# Quick test (1000 iterations)
./scripts/train_gaussian.sh --scene data --iters 1000

# Full training with custom output
./scripts/train_gaussian.sh \
    --scene data \
    --output output/models/hall_v1 \
    --iters 30000
```

### Output

```
output/models/<timestamp>/
├── cameras.json
├── cfg_args
├── point_cloud/
│   └── iteration_30000/
│       └── point_cloud.ply
└── training/
    └── ...
```

---

## Training Parameters

### Recommended Settings

| Scene Size | Iterations | Resolution |
|------------|------------|------------|
| Small | 15000 | 1.0 |
| Medium | 30000 | 1.0 |
| Large | 45000 | 0.5 |

### Memory Optimization

If you run out of memory:

```bash
# Reduce resolution
./scripts/train_gaussian.sh --scene data --resolution 0.5

# Or reduce image count
# (re-extract with higher --every-n)
```

---

## Runtime Environment

### Library Path

The CUDA extensions require PyTorch libraries:

```bash
# Set before training
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH

# Or use the provided script handles this automatically
```

### GPU Memory

| GPU | Max Resolution | Recommended |
|-----|----------------|-------------|
| RTX 3060 12GB | 0.5-0.75 | 0.5 |
| RTX 3080 12GB | 0.75-1.0 | 0.75 |
| RTX 3090 24GB | 1.0 | 1.0 |
| RTX 4090 24GB | 1.0 | 1.0 |

---

## Training Process

### What Happens During Training

1. **Initialization** (iter 0-500)
   - Load COLMAP sparse points
   - Initialize Gaussian primitives

2. **Densification** (iter 500-15000)
   - Add new Gaussians
   - Split large Gaussians
   - Prune small Gaussians

3. **Optimization** (iter 15000-30000)
   - Fix number of Gaussians
   - Refine positions and colors
   - Optimize opacity

4. **Final** (iter 30000)
   - Export point cloud
   - Save final model

### Monitoring

Training outputs metrics every 100 iterations:
- Loss
- PSNR
- Number of Gaussians

---

## Troubleshooting

### COLMAP Fails

See [Troubleshooting](troubleshooting.md) - COLMAP Issues

### Training Crashes

- **OOM**: Reduce resolution or image count
- **CUDA error**: Check GPU, update drivers
- **Import error**: Verify CUDA extensions installed

### Poor Quality Results

- Add more training iterations
- Use more input frames
- Ensure good COLMAP registration

---

## Advanced Usage

### Custom Training Script

Edit `scripts/train_gaussian.sh` directly:

```bash
python train.py \
    --source_path $SCENE_DIR \
    --model_path $OUTPUT_DIR \
    --iterations 30000 \
    --densify_until_iter 15000 \
    --densification_interval 100 \
    --opacity_reset_interval 3000 \
    --lambda_dssim 0.2
```

### Resume Training

```bash
python train.py \
    --source_path $SCENE_DIR \
    --model_path $OUTPUT_DIR \
    --start_checkpoint output/models/.../point_cloud/iteration_15000/point_cloud.ply
```

---

## Next Steps

After training:

1. [Deployment](deployment.md) — View your model
2. [Troubleshooting](troubleshooting.md) — Common issues
