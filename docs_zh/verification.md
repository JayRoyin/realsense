# 环境验证清单

本项目已完成以下验证：

## ✅ 已验证通过

| 步骤 | 状态 | 说明 |
|------|------|------|
| 1. Conda 环境创建 | ✅ 通过 | realsense-gs (Python 3.10) |
| 2. Python 依赖安装 | ✅ 通过 | pyrealsense2, opencv-python, numpy, etc. |
| 3. PyTorch + CUDA | ✅ 通过 | torch 2.10.0 + CUDA 12.8 |
| 4. CUDA 扩展编译 | ✅ 通过 | diff-gaussian-rasterization, simple-knn |
| 5. D455 录制（带 IMU） | ✅ 通过 | conda 环境激活时自动修复权限 |
| 6. 帧提取 | ✅ 通过 | 54 帧提取成功 |
| 7. COLMAP 特征提取 | ✅ 通过 | CPU 模式，54 帧 ~1500 特征/帧 |
| 8. COLMAP 特征匹配 | ✅ 通过 | Sequential matching |
| 9. COLMAP 稀疏重建 | ✅ 通过 | 生成 sparse/0 模型 |
| 10. 环境验证脚本 | ✅ 通过 | 8/8 检查通过 |

## ⚠️ 需要注意的问题

### IMU 权限问题

D455 的 IMU 需要特殊权限。解决方案：

**方法 1：conda 环境自动修复（推荐 - 一次性设置，永久生效）**

创建 conda 激活脚本，每次激活环境时自动修复 IMU 权限：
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

现在只要激活 conda 环境，IMU 权限就会自动修复：
```bash
conda activate realsense-gs
# IMU 权限已自动修复
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 60
```

**方法 2：运行权限修复脚本（每次录制前）**
```bash
# 每次录制前运行
bash tools/fix_realsense_imu.sh
```

### 环境验证脚本

运行以下命令验证环境是否完整配置：
```bash
# 方法 1：使用 conda run
conda run -n realsense-gs python tools/verify_environment.py

# 方法 2：直接使用环境 Python
/home/qstdc/anaconda3/envs/realsense-gs/bin/python tools/verify_environment.py
```

预期输出：
```
Result: 8/8 checks passed

✓ Environment is ready! You can now:
    1. python src/capture/bag_recorder.py --output data/raw/test.bag --duration 120
    2. python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images
    3. ./scripts/run_colmap.sh
    4. ./scripts/train_gaussian.sh --scene data
```

### COLMAP 相机模型

COLMAP 默认使用 SIMPLE_RADIAL 相机模型，但 3DGS 只支持 PINHOLE/SIMPLE_PINHOLE。

**解决方案：在 COLMAP 特征提取时指定相机模型**
```bash
colmap feature_extractor \
    --database_path=data/colmap/database.db \
    --image_path=data/images \
    --ImageReader.single_camera=1 \
    --ImageReader.camera_model=PINHOLE \
    --SiftExtraction.use_gpu=0
```

---

## 快速验证命令

```bash
# 1. 激活环境
conda activate realsense-gs

# 2. 修复 IMU 权限（每次录制前）
bash tools/fix_realsense_imu.sh

# 3. 验证 Python 包
python -c "import pyrealsense2, cv2, torch; print('Packages OK')"

# 4. 验证 CUDA
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"

# 5. 验证 CUDA 扩展
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
python -c "from diff_gaussian_rasterization import GaussianRasterizer; print('3DGS OK')"

# 6. D455 录制
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 120

# 7. 提取帧
python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images --every-n 3
```

---

## 完整流程（已验证）

### 步骤 1：录制
```bash
# 修复 IMU 权限
bash tools/fix_realsense_imu.sh

# 录制 2-3 分钟
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 180
```

### 步骤 2：提取帧
```bash
python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images --every-n 3
```

### 步骤 3：COLMAP
```bash
# 创建正确的目录结构
mkdir -p data/sparse
ln -sf data/colmap_output/sparse/0 data/sparse/0

# 特征提取（使用 PINHOLE 相机模型）
colmap feature_extractor \
    --database_path=data/colmap/database.db \
    --image_path=data/images \
    --ImageReader.single_camera=1 \
    --ImageReader.camera_model=PINHOLE \
    --SiftExtraction.use_gpu=0

# 特征匹配
colmap sequential_matcher \
    --database_path=data/colmap/database.db \
    --SiftMatching.use_gpu=0

# 稀疏重建
colmap mapper \
    --database_path=data/colmap/database.db \
    --image_path=data/images \
    --output_path=data/sparse \
    --Mapper.num_threads=-1
```

### 步骤 4：3DGS 训练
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

## 文档位置

- **英文文档**: `docs/`
- **中文文档**: `docs_zh/`
- **IMU 权限修复脚本**: `tools/fix_realsense_imu.sh`
- **udev 规则**: `tools/99-realsense.rules`
