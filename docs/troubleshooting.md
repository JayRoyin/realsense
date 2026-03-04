# Troubleshooting

Solutions to common issues encountered when setting up and running the RealSense Exhibition Hall 3D Gaussian Splatting pipeline.

---

## Installation Issues

### CUDA Extension Build Failures

#### "ModuleNotFoundError: No module named 'torch'"

**Problem:** When building CUDA extensions, the build system cannot find PyTorch.

**Solution:**
```bash
# Use --no-build-isolation to use your installed PyTorch
cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization
pip install . --no-build-isolation
```

#### "libc10.so: cannot open shared object file"

**Problem:** Compiled CUDA extensions cannot find PyTorch's shared libraries.

**Solution:** Set the library path:
```bash
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
```

Add this to your `~/.bashrc` for persistence.

---

### PyTorch Installation Issues

#### Installation Timeout

**Problem:** PyTorch download is too slow or times out.

**Solution:** Use a faster mirror:
```bash
pip install torch torchvision --extra-index-url https://mirrors.aliyun.com/pytorch-wheels/cu121
```

#### "No matching distribution found for torch"

**Problem:** Cannot find a compatible PyTorch version for your Python version.

**Solution:** Use the extra-index-url option:
```bash
pip install torch torchvision --extra-index-url https://download.pytorch.org/whl/cu124
```

---

### COLMAP Issues

#### "colmap: command not found"

**Problem:** COLMAP is not installed or not in PATH.

**Solution:**
```bash
# Ubuntu/Debian
sudo apt install colmap

# Verify
colmap --version
```

#### COLMAP Reconstruction Fails

**Problem:** COLMAP fails to reconstruct the scene, especially in texture-poor environments (white walls, glass).

**Solutions:**
1. **Increase overlap** — Ensure 80%+ overlap between frames
2. **Use more features** — Increase SIFT extraction:
   ```bash
   colmap feature_extractor --SiftExtraction.max_num_features 16384
   ```
3. **Use exhaustive matching** instead of sequential:
   ```bash
   colmap exhaustive_matcher --database_path database.db
   ```
4. **Use SLAM fallback** — See [SLAM Fallback](slam_fallback.md) for texture-poor scenes

---

## Runtime Issues

### D455 Not Detected

#### "No device found"

**Problem:** D455 is connected but not detected by pyrealsense2.

**Solutions:**
1. Check USB connection:
   ```bash
   lsusb | grep -i realsense
   ```

2. Install udev rules:
   ```bash
   sudo cp /lib/udev/rules.d/99-realsense-libusb.rules /etc/udev/rules.d/
   sudo udevadm control --reload-rules
   sudo udevadm trigger
   ```

3. Reconnect the camera

#### "Permission denied" or "Access denied"

**Problem:** Non-root user cannot access the device.

**Solution:**
```bash
# Add user to the video group
sudo usermod -a -G video $USER

# Log out and log back in, or run:
newgrp video
```

---

### D455 IMU Permission Issues

#### "Failed to open scan_element ... Permission denied"

**Problem:** Insufficient permissions for D455 IMU (HID sensor), causing "Couldn't resolve requests" or IMU access denied errors.

**Error messages:**
```
RuntimeError: Failed to open scan_element ... Permission denied
RuntimeError: Couldn't resolve requests
```

**Cause:** D455's IMU requires access to `/sys/devices/.../iio:device*/` path, which needs special udev rules.

**Solutions:**

**Method 1: Conda Environment Auto-Fix (Recommended - One-time setup, permanent solution)**

Create a conda activation script that automatically fixes IMU permissions every time you activate the environment:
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

**Method 2: Run Permission Fix Script (Before Each Recording)**
```bash
# Run before each recording
bash tools/fix_realsense_imu.sh
```

**Method 3: Create udev rules**
```bash
# Create rules file
sudo tee /etc/udev/rules.d/99-realsense.rules << 'EOF'
# RealSense USB devices
SUBSYSTEM=="usb", ATTR{idVendor}=="8086", MODE="0666", GROUP="video"

# RealSense HID devices (IMU)
SUBSYSTEM=="hid", ATTR{idVendor}=="8086", MODE="0666", GROUP="video"

# IIO devices (IMU sensors)
KERNEL=="iio*", ATTRS{idVendor}=="8086", MODE="0666", GROUP="video"
EOF

# Reload rules
sudo udevadm control --reload-rules
sudo udevadm trigger

# Unplug and replug D455 USB cable
```

**Method 4: Quick Fix - Disable IMU**

If you don't want to deal with permissions, use `--no-imu` to skip IMU recording:
```bash
python src/capture/bag_recorder.py --output data/raw_bags/test.bag --duration 60 --no-imu
```

**Method 5: Manual Permission Setting**

```bash
# Find IIO device path
ls /sys/bus/iio/devices/

# Manually change permissions (requires sudo)
sudo chmod -R 666 /sys/bus/iio/devices/iio:device*
```

**Verify IMU is working:**
```bash
python -c "
import pyrealsense2 as rs
ctx = rs.context()
devices = ctx.query_devices()
for dev in devices:
    print(f'Device: {dev.get_info(rs.camera_info.name)}')
    sensors = dev.query_sensors()
    for s in sensors:
        print(f'  Sensor: {s.get_info(rs.camera_info.name)}')
"
```

---

### Training Issues

#### Out of Memory (OOM)

**Problem:** GPU runs out of memory during training.

**Solutions:**
1. **Reduce resolution:**
   ```bash
   ./scripts/train_gaussian.sh --scene data --resolution 0.5
   ```

2. **Use fewer frames:**
   Increase `--every-n` when extracting frames:
   ```bash
   python src/preprocess/extract_frames.py --bag data/raw_bags/test.bag --output data/images --every-n 3
   ```

3. **Reduce batch size** — Edit the training script

4. **Use gradient checkpointing** — Available in some 3DGS variants

#### Training is Extremely Slow

**Problem:** Training takes much longer than expected.

**Solutions:**
1. **Check GPU utilization:**
   ```bash
   nvidia-smi
   ```

2. **Ensure CUDA is available:**
   ```bash
   python -c "import torch; print(torch.cuda.is_available())"
   ```

3. **Use faster COLMAP** — Build COLMAP with CUDA support

4. **Reduce image resolution** — Use 720p instead of 1080p

#### "RuntimeError: CUDA out of memory"

**Problem:** Specific iteration runs out of memory during densification.

**Solution:**
- Reduce `--densify_until_iter` in training script
- Or reduce total iterations

---

### Import Errors

#### "ImportError: cannot import name 'GaussianRasterization'"

**Problem:** Using wrong import name.

**Solution:**
```python
# Correct import
from diff_gaussian_rasterization import GaussianRasterizer, GaussianRasterizationSettings

# Not
# from diff_gaussian_rasterization import GaussianRasterization
```

#### "ModuleNotFoundError: No module named 'diff_gaussian_rasterization'"

**Problem:** CUDA extension not installed.

**Solution:**
```bash
cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization
pip install . --no-build-isolation
```

---

## Data Issues

### Poor Reconstruction Quality

**Problem:** The final 3D model has artifacts or missing sections.

**Solutions:**
1. **Capture tips:**
   - Move slowly (< 5 cm/s)
   - Maintain 70-80% overlap
   - Cover each area from multiple angles
   - Lock exposure (don't use auto-exposure)

2. **More frames** — Extract every frame instead of skipping:
   ```bash
   python src/preprocess/extract_frames.py --bag data/raw_bags/test.bag --output data/images --every-n 1
   ```

3. **Clean data** — Remove blur frames:
   ```bash
   python src/preprocess/extract_frames.py --bag data/raw_bags/test.bag --output data/images --blur-threshold 80
   ```

### Frame Extraction Produces No Images

**Problem:** extract_frames.py runs but produces no images.

**Solutions:**
1. Check the .bag file is valid:
   ```bash
   python -c "import pyrealsense2 as rs; pipeline = rs.pipeline(); cfg = rs.config(); cfg.enable_device_from_file('data/raw_bags/test.bag'); profile = pipeline.start(cfg); print('Bag OK')"
   ```

2. Ensure .bag file path is correct and file exists

---

## Getting Help

If you encounter an issue not listed here:

1. Check the [GitHub Issues](https://github.com/graphdeco-inria/gaussian-splatting/issues) for 3DGS-specific problems
2. Check [Intel RealSense Support](https://www.intel.com/content/www/us/en/developer/articles/intel-realsense/d400-series-getting-started.html)
3. Check [COLMAP Documentation](https://colmap.github.io/)

---

## Debug Commands

Useful commands for debugging:

```bash
# Check GPU
nvidia-smi

# Check CUDA
python -c "import torch; print(torch.cuda.is_available(), torch.version.cuda)"

# Check device detection
python -c "import pyrealsense2 as rs; ctx = rs.context(); devices = ctx.query_devices(); print(f'Devices: {len(devices)}')"

# Check COLMAP
colmap --version

# Check library path
echo $LD_LIBRARY_PATH
```
