# Environment Verification Checklist

This document tracks the verification status of the project setup.

## ✅ Verified Working

| Step | Status | Notes |
|------|--------|-------|
| 1. Conda environment | ✅ OK | realsense-gs (Python 3.10) |
| 2. Python dependencies | ✅ OK | pyrealsense2, opencv-python, numpy, etc. |
| 3. PyTorch + CUDA | ✅ OK | torch 2.10.0 + CUDA 12.8 |
| 4. CUDA extensions | ✅ OK | diff-gaussian-rasterization, simple-knn |
| 5. D455 recording (with IMU) | ✅ OK | IMU permissions auto-fixed on conda activate |
| 6. Frame extraction | ✅ OK | 54 frames extracted |
| 7. COLMAP feature extraction | ✅ OK | CPU mode, ~1500 features/frame |
| 8. COLMAP feature matching | ✅ OK | Sequential matching |
| 9. COLMAP sparse reconstruction | ✅ OK | Generates sparse/0 model |
| 10. Environment verification script | ✅ OK | 8/8 checks pass |

## ⚠️ Known Issues & Solutions

### IMU Permission Fix (Recommended - One-time setup)

D455 IMU requires special permissions. Create a conda activation script that automatically fixes IMU permissions every time you activate the environment:

```bash
mkdir -p /home/qstdc/anaconda3/envs/realsense-gs/etc/conda/activate.d/

cat > /home/qstdc/anaconda3/envs/realsense-gs/etc/conda/activate.d/fix_realsense_imu.sh << 'EOF'
#!/bin/bash
# Auto-fix RealSense IMU permissions on conda env activation

for dev in /sys/bus/iio/devices/iio:device*; do
    if [ -f "$dev/name" ]; then
        name=$(cat "$dev/name" 2>/dev/null)
        if [[ "$name" == *"accelerometer"* ]] || [[ "$name" == *"gyro"* ]]; then
            chmod -R 777 "$dev" 2>/dev/null
        fi
    fi
done
EOF

chmod +x /home/qstdc/anaconda3/envs/realsense-gs/etc/conda/activate.d/fix_realsense_imu.sh
```

Now whenever you activate the conda environment, IMU permissions are automatically fixed:
```bash
conda activate realsense-gs
# IMU permissions auto-fixed!
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 60
```

### Environment Verification Script

Run the verification script to check if everything is properly configured:

```bash
# Method 1: Using conda run
conda run -n realsense-gs python tools/verify_environment.py

# Method 2: Using environment Python directly
/home/qstdc/anaconda3/envs/realsense-gs/bin/python tools/verify_environment.py
```

Expected output:
```
Result: 8/8 checks passed

✓ Environment is ready! You can now:
    1. python src/capture/bag_recorder.py --output data/raw/test.bag --duration 120
    2. python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images
    3. ./scripts/run_colmap.sh
    4. ./scripts/train_gaussian.sh --scene data
```

---

## Quick Verification Commands

```bash
# 1. Activate environment (IMU permissions auto-fixed!)
conda activate realsense-gs

# 2. Verify Python packages
python -c "import pyrealsense2, cv2, torch; print('Packages OK')"

# 3. Verify CUDA
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"

# 4. Verify CUDA extensions
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
python -c "from diff_gaussian_rasterization import GaussianRasterizer; print('3DGS OK')"

# 5. Test D455 recording (with IMU now works!)
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 60

# 6. Extract frames
python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images --every-n 3
```

---

## Complete Pipeline (Verified)

### Step 1: Record
```bash
# Activate environment (IMU permissions auto-fixed)
conda activate realsense-gs

# Record 2-3 minutes
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 180
```

### Step 2: Extract Frames
```bash
python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images --every-n 3
```

### Step 3: COLMAP
```bash
# Create proper directory structure
mkdir -p data/sparse
ln -sf data/colmap_output/sparse/0 data/sparse/0

# Feature extraction (use PINHOLE camera model)
colmap feature_extractor \
    --database_path=data/colmap/database.db \
    --image_path=data/images \
    --ImageReader.single_camera=1 \
    --ImageReader.camera_model=PINHOLE \
    --SiftExtraction.use_gpu=0

# Feature matching
colmap sequential_matcher \
    --database_path=data/colmap/database.db \
    --SiftMatching.use_gpu=0

# Sparse reconstruction
colmap mapper \
    --database_path=data/colmap/database.db \
    --image_path=data/images \
    --output_path=data/sparse \
    --Mapper.num_threads=-1
```

### Step 4: 3DGS Training
```bash
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH

cd tools/gaussian-splatting
python train.py \
    --source_path ../../data \
    --model_path ../../output/models/test \
    --images images \
    --iterations 30000
```

---

## Documentation

- **English docs**: `docs/`
- **Chinese docs**: `docs_zh/`
- **IMU permission fix script**: `tools/fix_realsense_imu.sh`
- **udev rules**: `tools/99-realsense.rules`
- **Environment verification**: `tools/verify_environment.py`
