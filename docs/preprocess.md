# Preprocessing

Guide for converting recorded .bag files into formats suitable for COLMAP and 3D Gaussian Splatting.

---

## Overview

After capturing data, you need to:

1. **Extract RGB frames** — Convert .bag to image sequence
2. **(Optional) Extract depth maps** — For depth-prior 3DGS
3. **Run COLMAP** — Generate camera poses
4. **Train 3DGS** — Generate Gaussian model

---

## Step 1: Extract RGB Frames

### Basic Usage

```bash
python src/preprocess/extract_frames.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/images
```

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `--bag`, `-b` | (required) | Input .bag file |
| `--output`, `-o` | `data/images` | Output directory |
| `--every-n` | 1 | Save every Nth frame |
| `--blur-threshold` | 60.0 | Discard blurry frames |
| `--format` | jpg | Output format (jpg/png) |
| `--quality` | 95 | JPEG quality (0-100) |

### Example: Faster Processing

To reduce processing time, skip every other frame:

```bash
python src/preprocess/extract_frames.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/images \
    --every-n 2
```

### Example: Strict Quality Control

To discard motion-blurred frames:

```bash
python src/preprocess/extract_frames.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/images \
    --blur-threshold 80
```

### Output

After extraction:
```
data/images/
├── frame_00001.jpg
├── frame_00002.jpg
├── ...
└── cameras.json  # Camera intrinsics
```

---

## Step 2: Extract Depth Maps (Optional)

For depth-prior Gaussian Splatting methods (e.g., DN-Splatter):

```bash
python src/preprocess/extract_depth.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/depth \
    --every-n 2
```

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `--bag`, `-b` | (required) | Input .bag file |
| `--output`, `-o` | `data/depth` | Output directory |
| `--every-n` | 1 | Save every Nth frame |
| `--preview` | False | Save colorized previews |

### Output

```
data/depth/
├── depth_00000.png
├── depth_00001.png
└── preview/
    ├── preview_00000.jpg
    └── preview_00001.jpg
```

**Note:** Depth maps are 16-bit PNG (values in millimeters).

---

## Step 3: Run COLMAP

Generate camera poses using Structure-from-Motion:

```bash
chmod +x scripts/run_colmap.sh
./scripts/run_colmap.sh \
    --images data/images \
    --output data/colmap_output
```

### COLMAP Options

The script automatically:
1. Extracts SIFT features
2. Matches sequential frames
3. Runs sparse reconstruction

### Expected Output

```
data/colmap_output/
└── sparse/
    └── 0/
        ├── cameras.bin
        ├── images.bin
        └── points3D.bin
```

### Troubleshooting

If COLMAP fails, see [Troubleshooting](troubleshooting.md) - COLMAP Issues

---

## Step 4: Train 3D Gaussian Splatting

Now you can train the Gaussian model:

```bash
chmod +x scripts/train_gaussian.sh
./scripts/train_gaussian.sh --scene data
```

See [Environment Setup](environment_setup.md) for required CUDA extensions.

---

## Pipeline Commands Summary

Complete pipeline:

```bash
# 1. Extract frames
python src/preprocess/extract_frames.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/images

# 2. Extract depth (optional)
python src/preprocess/extract_depth.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/depth

# 3. Run COLMAP
./scripts/run_colmap.sh --images data/images --output data/colmap_output

# 4. Train 3DGS
./scripts/train_gaussian.sh --scene data
```

---

## Frame Selection Tips

### How Many Frames?

| Scene Size | Recommended Frames |
|------------|-------------------|
| Small room | 50-100 frames |
| Gallery | 100-300 frames |
| Large hall | 300-500 frames |

### Determining `--every-n`

```python
# Example: 5-minute recording at 15fps
total_frames = 5 * 60 * 15 = 4500 frames
desired_frames = 150

every_n = total_frames / desired_frames = 30
```

Use: `--every-n 30`

### Blur Threshold Guide

| Threshold | Effect |
|-----------|--------|
| < 30 | Very strict (most frames discarded) |
| 30-60 | Moderate (recommended default) |
| 60-100 | Lenient (keep more frames) |
| > 100 | No filtering |

---

## Data Quality Checklist

Before proceeding to COLMAP, verify:

- [ ] Images are in focus
- [ ] No severe motion blur
- [ ] Consistent exposure (no flickering)
- [ ] Sufficient overlap between frames
- [ ] All areas of scene covered

---

## Next Steps

- [Training](training.md) — Run COLMAP and 3DGS
- [Deployment](deployment.md) — View your model
- [Troubleshooting](troubleshooting.md) — Common issues
