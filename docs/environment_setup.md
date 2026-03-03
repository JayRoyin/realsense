# Environment Setup

Complete guide for setting up the development and runtime environment for RealSense Exhibition Hall 3D Gaussian Splatting.

---

## Overview

This project requires:
- **Python 3.10** with Conda
- **Intel RealSense SDK** (pyrealsense2)
- **COLMAP** for Structure-from-Motion
- **PyTorch with CUDA** for 3DGS training
- **3D Gaussian Splatting CUDA extensions**

---

## Step 1: Create Conda Environment

```bash
# Create new conda environment with Python 3.10
conda create -n realsense-gs python=3.10 -y
conda activate realsense-gs
```

---

## Step 2: Install Python Dependencies

```bash
# Core dependencies
pip install pyrealsense2 opencv-python numpy tqdm pillow scipy matplotlib

# For 3D Gaussian Splatting
pip install plyfile
```

**Note:** pyrealsense2 requires the Intel RealSense SDK runtime. The pip package includes pre-built binaries for most systems.

---

## Step 3: Install PyTorch with CUDA

This project requires PyTorch with CUDA support for 3DGS training.

```bash
# Install PyTorch with CUDA 12.4+
pip install torch torchvision --extra-index-url https://download.pytorch.org/whl/cu124
```

**Verification:**
```bash
python -c "import torch; print(f'PyTorch: {torch.__version__}, CUDA: {torch.cuda.is_available()}')"
```

Expected output: `PyTorch: 2.x.x, CUDA: True`

---

## Step 4: Install COLMAP

COLMAP is required for computing camera poses from image sequences.

### Method 1: Ubuntu/Debian (Recommended)

```bash
sudo apt update
sudo apt install colmap
```

### Method 2: Download Prebuilt Binary

If apt version is outdated or you lack permissions:

```bash
# Download and extract COLMAP
wget https://sourceforge.net/projects/colmap.mirror/files/3.12.5/colmap-3.12.5-linux-x86_64.tar.gz/download -O colmap.tar.gz
tar -xzf colmap.tar.gz
export PATH=$PWD/colmap/bin:$PATH  # Add to PATH

# Verify
./colmap/bin/colmap --version
```

### Method 3: Build from Source (with CUDA Support)

For faster processing, build COLMAP with CUDA:

```bash
# Install dependencies
sudo apt install cmake cmake-qt-gui git \
    libeigen3-dev libsuitesparse-dev libcuda1-11-8

# Clone and build
git clone https://github.com/colmap/colmap.git
cd colmap
mkdir build && cd build
cmake ..
make -j$(nproc)
sudo make install
```

### Verify COLMAP

```bash
colmap --version
```

**Note:** If you record with `--no-imu` mode, you can skip COLMAP and use alternatives like [SMALR](https://github.com/jytime/SMAR) or test with demo data.

### From Source (with CUDA support)

For faster processing, build COLMAP with CUDA:

```bash
# Install dependencies
sudo apt install cmake cmake-qt-gui git \
    libeigen3-dev libsuitesparse-dev libcuda1-11-8

# Clone and build
git.com/colmap/col clone https://githubmap.git
cd colmap
mkdir build && cd build
cmake ..
make -j$(nproc)
sudo make install
```

**Verification:**
```bash
colmap --version
```

---

## Step 5: Clone 3D Gaussian Splatting

```bash
# Clone with submodules
git clone https://github.com/graphdeco-inria/gaussian-splatting \
    --recursive tools/gaussian-splatting
```

---

## Step 6: Build CUDA Extensions

This is the most critical and often problematic step. The 3DGS training requires two CUDA extensions:
- **diff-gaussian-rasterization**: Core Gaussian rasterizer
- **simple-knn**: K-Nearest Neighbors for Gaussian primitives

### Build diff-gaussian-rasterization

```bash
cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization

# Build without isolation to use installed PyTorch
pip install . --no-build-isolation
```

### Build simple-knn

```bash
cd ../simple-knn
pip install . --no-build-isolation
```

### Verification

```bash
python -c "
import torch
from diff_gaussian_rasterization import GaussianRasterizer
from simple_knn import _C as knn
print('CUDA extensions OK!')
"
```

---

## Runtime Library Path

The CUDA extensions require access to PyTorch's shared libraries. Set the environment variable before running training:

### Option 1: Export in Shell

```bash
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
```

### Option 2: Add to ~/.bashrc

```bash
echo 'export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

### Option 3: Python Wrapper Script

Create a wrapper script:

```python
#!/usr/bin/env python
import os
import sys

# Add PyTorch lib path
torch_lib = '/home/qstdc/anaconda3/envs/realsense-gs/lib/python3.10/site-packages/torch/lib'
os.environ['LD_LIBRARY_PATH'] = torch_lib + ':' + os.environ.get('LD_LIBRARY_PATH', '')

# Run the original script
exec(open(sys.argv[1]).read())
```

---

## Installation Issues & Solutions

### Issue 1: PyTorch Installation Timeout

**Problem:** PyTorch download times out or is very slow.

**Solution:** Use mirror:
```bash
pip install torch torchvision --extra-index-url https://mirrors.aliyun.com/pytorch-wheels/cu121
```

### Issue 2: CUDA Extension Build Fails - "No module named 'torch'"

**Problem:** During `pip install .`, the build environment cannot find PyTorch.

**Solution:** Use `--no-build-isolation` flag:
```bash
pip install . --no-build-isolation
```

This uses the already-installed PyTorch in the current environment instead of creating an isolated build environment.

### Issue 3: simple-knn Import Error - "libc10.so: cannot open shared object file"

**Problem:** The compiled extension cannot find PyTorch's shared libraries.

**Solution:** Ensure `LD_LIBRARY_PATH` includes PyTorch's lib directory:
```bash
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
```

### Issue 4: Import Error - "diff_gaussian_rasterization not found"

**Problem:** The extension module is not properly installed.

**Solution:** Rebuild with:
```bash
pip uninstall diff-gaussian-rasterization -y
cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization
pip install . --no-build-isolation
```

### Issue 5: CUDA Version Mismatch

**Problem:** `nvcc` not found or CUDA version mismatch.

**Solution:** Install CUDA toolkit matching your PyTorch CUDA version:
```bash
# Check PyTorch CUDA version
python -c "import torch; print(torch.version.cuda)"

# Install matching CUDA toolkit
sudo apt install cuda-toolkit-12-4  # or your version
```

---

## Verification Checklist

After installation, verify everything works:

- [ ] `conda activate realsense-gs` works
- [ ] `python -c "import pyrealsense2; print('pyrealsense2 OK')"`
- [ ] `python -c "import cv2; print('OpenCV OK')"`
- [ ] `python -c "import torch; print(torch.__version__, torch.cuda.is_available())"`
- [ ] `colmap --version`
- [ ] `export LD_LIBRARY_PATH=... && python -c "from diff_gaussian_rasterization import GaussianRasterizer; print('3DGS OK')"`

---

## Next Steps

Once environment is set up:

1. [Data Capture](capture.md) — Record with D455
2. [Preprocessing](preprocess.md) — Extract frames
3. [Training](training.md) — Run COLMAP and 3DGS

See [Troubleshooting](troubleshooting.md) if you encounter issues.
