# 环境配置

Intel RealSense D455 + 3D 高斯溅射项目的完整开发环境配置指南。

---

## 概述

本项目需要：
- **Python 3.10** + Conda
- **Intel RealSense SDK** (pyrealsense2)
- **COLMAP** 用于运动恢复结构
- **PyTorch + CUDA** 用于 3DGS 训练
- **3D 高斯溅射 CUDA 扩展**

---

## 步骤 1：创建 Conda 环境

```bash
# 创建 Python 3.10 的 Conda 环境
conda create -n realsense-gs python=3.10 -y
conda activate realsense-gs
```

---

## 步骤 2：安装 Python 依赖

```bash
# 核心依赖
pip install pyrealsense2 opencv-python numpy tqdm pillow scipy matplotlib

# 用于 3D 高斯溅射
pip install plyfile
```

**注意：** pyrealsense2 需要 Intel RealSense SDK 运行时。pip 包包含了大多数系统的预编译二进制文件。

---

## 步骤 3：安装 PyTorch + CUDA

本项目需要支持 CUDA 的 PyTorch 用于 3DGS 训练。

```bash
# 安装 PyTorch + CUDA 12.4+
pip install torch torchvision --extra-index-url https://download.pytorch.org/whl/cu124
```

**验证：**
```bash
python -c "import torch; print(f'PyTorch: {torch.__version__}, CUDA: {torch.cuda.is_available()}')"
```

预期输出：`PyTorch: 2.x.x, CUDA: True`

---

## 步骤 4：安装 COLMAP

COLMAP 是必需的，用于从图像序列计算相机位姿。

### 方法 1：Ubuntu/Debian（推荐）

```bash
sudo apt update
sudo apt install colmap
```

### 方法 2：下载预编译二进制文件

如果 apt 版本过旧或没有权限，可以下载预编译版本：

```bash
# 下载 COLMAP 3.12（需要 sudo 权限放置到系统路径）
# 或下载后放到本地目录

# 例如：下载并解压
wget https://sourceforge.net/projects/colmap.mirror/files/3.12.5/colmap-3.12.5-linux-x86_64.tar.gz/download -O colmap.tar.gz
tar -xzf colmap.tar.gz
export PATH=$PWD/colmap/bin:$PATH  # 添加到 PATH

# 验证
./colmap/bin/colmap --version
```

### 方法 3：从源码编译（带 CUDA 支持）

为了更快处理，可以编译带 CUDA 的 COLMAP：

```bash
# 安装依赖
sudo apt install cmake cmake-qt-gui git \
    libeigen3-dev libsuitesparse-dev libcuda1-11-8

# 克隆并编译
git clone https://github.com/colmap/colmap.git
cd colmap
mkdir build && cd build
cmake ..
make -j$(nproc)
sudo make install
```

### 验证 COLMAP

```bash
colmap --version
```

**注意：** 如果使用 `--no-imu` 模式录制，可以跳过 COLMAP 使用 [SMALR](https://github.com/jytime/SMAR) 等替代方案，或使用演示数据进行测试。

---

## 步骤 5：克隆 3D 高斯溅射

```bash
# 克隆带子模块
git clone https://github.com/graphdeco-inria/gaussian-splatting \
    --recursive tools/gaussian-splatting
```

---

## 步骤 6：编译 CUDA 扩展

这是最关键也最容易出问题的步骤。3DGS 训练需要两个 CUDA 扩展：
- **diff-gaussian-rasterization**：核心高斯光栅化器
- **simple-knn**：高斯基元的 K 近邻

### 编译 diff-gaussian-rasterization

```bash
cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization

# 不使用隔离构建，使用已安装的 PyTorch
pip install . --no-build-isolation
```

### 编译 simple-knn

```bash
cd ../simple-knn
pip install . --no-build-isolation
```

### 验证

```bash
python -c "
import torch
from diff_gaussian_rasterization import GaussianRasterizer
from simple_knn import _C as knn
print('CUDA 扩展 OK!')
"
```

---

## 运行时库路径

CUDA 扩展需要访问 PyTorch 的共享库。运行训练前设置环境变量：

### 选项 1：在 Shell 中导出

```bash
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
```

### 选项 2：添加到 ~/.bashrc

```bash
echo 'export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

---

## 安装问题与解决方案

### 问题 1：PyTorch 安装超时

**问题：** PyTorch 下载超时或非常慢。

**解决方案：** 使用镜像源：
```bash
pip install torch torchvision --extra-index-url https://mirrors.aliyun.com/pytorch-wheels/cu121
```

### 问题 2：CUDA 扩展构建失败 - "No module named 'torch'"

**问题：** 使用 `pip install .` 时，构建环境找不到 PyTorch。

**解决方案：** 使用 `--no-build-isolation` 参数：
```bash
pip install . --no-build-isolation
```

这会使用当前环境中已安装的 PyTorch，而不是创建隔离的构建环境。

### 问题 3：simple-knn 导入错误 - "libc10.so: cannot open shared object file"

**问题：** 编译的扩展找不到 PyTorch 的共享库。

**解决方案：** 确保 `LD_LIBRARY_PATH` 包含 PyTorch 的 lib 目录：
```bash
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
```

### 问题 4：导入错误 - "diff_gaussian_rasterization not found"

**问题：** 扩展模块未正确安装。

**解决方案：** 重新编译：
```bash
pip uninstall diff-gaussian-rasterization -y
cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization
pip install . --no-build-isolation
```

### 问题 5：CUDA 版本不匹配

**问题：** 找不到 `nvcc` 或 CUDA 版本不匹配。

**解决方案：** 安装与 PyTorch CUDA 版本匹配的 CUDA 工具包：
```bash
# 检查 PyTorch CUDA 版本
python -c "import torch; print(torch.version.cuda)"

# 安装匹配的 CUDA 工具包
sudo apt install cuda-toolkit-12-4
```

---

## 验证清单

安装后验证：

- [ ] `conda activate realsense-gs` 正常
- [ ] `python -c "import pyrealsense2; print('pyrealsense2 OK')"`
- [ ] `python -c "import cv2; print('OpenCV OK')"`
- [ ] `python -c "import torch; print(torch.__version__, torch.cuda.is_available())"`
- [ ] `colmap --version`
- [ ] `export LD_LIBRARY_PATH=... && python -c "from diff_gaussian_rasterization import GaussianRasterizer; print('3DGS OK')"`

---

## 下一步

环境配置完成后：

1. [数据采集](/docs_zh/capture.md) — 使用 D455 录制
2. [预处理](/docs_zh/preprocess.md) — 提取帧
3. [训练](/docs_zh/training.md) — 运行 COLMAP 和 3DGS

查看 [故障排除](/docs_zh/troubleshooting.md) 解决问题。
