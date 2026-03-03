# Environment Verification Checklist

This document tracks the verification status of the project setup.

## ✅ Verified Working

| Step | Status | Notes |
|------|--------|-------|
| 1. Conda environment | ✅ OK | realsense-gs (Python 3.10) |
| 2. Python dependencies | ✅ OK | pyrealsense2, opencv-python, numpy, etc. |
| 3. PyTorch + CUDA | ✅ OK | torch 2.10.0 + CUDA 12.8 |
| 4. CUDA extensions | ✅ OK | diff-gaussian-rasterization, simple-knn |
| 5. D455 recording (no IMU) | ✅ OK | Using --no-imu flag |
| 6. Frame extraction | ✅ OK | 32 frames extracted |

## ⚠️ Requires sudo

| Step | Status | Notes |
|------|--------|-------|
| 7. Install COLMAP | ⚠️ Needs sudo | Run `sudo apt install colmap` |
| 8. Configure udev rules | ⚠️ Needs sudo | Run `sudo cp tools/99-realsense.rules /etc/udev/rules.d/` |
| 9. 3DGS training | ⚠️ Needs COLMAP | Must complete COLMAP install first |

---

## Quick Verification Commands

```bash
# 1. Activate environment
conda activate realsense-gs

# 2. Verify Python packages
python -c "import pyrealsense2, cv2, torch; print('Packages OK')"

# 3. Verify CUDA
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"

# 4. Verify CUDA extensions
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
python -c "from diff_gaussian_rasterization import GaussianRasterizer; print('3DGS OK')"

# 5. Test D455 recording (without IMU)
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 10 --no-imu

# 6. Extract frames
python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images
```

---

## Remaining Steps (requires sudo)

### Install COLMAP

```bash
sudo apt update
sudo apt install colmap
colmap --version
```

### Configure D455 udev rules (fix IMU permission)

```bash
sudo cp tools/99-realsense.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger

# Replug D455
```

### Run Full Pipeline

```bash
# 1. Record
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 120

# 2. Extract frames
python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images --every-n 3

# 3. COLMAP
chmod +x scripts/run_colmap.sh
./scripts/run_colmap.sh --images data/images --output data/colmap_output

# 4. Train
chmod +x scripts/train_gaussian.sh
./scripts/train_gaussian.sh --scene data --iters 30000
```

---

## Documentation

- **English docs**: `docs/`
- **Chinese docs**: `docs_zh/`
- **udev rules**: `tools/99-realsense.rules`
