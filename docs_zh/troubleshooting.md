# 故障排除

在设置和运行 Intel RealSense D455 + 3D 高斯溅射流程时遇到的常见问题解决方案。

---

## 安装问题

### CUDA 扩展构建失败

#### "ModuleNotFoundError: No module named 'torch'"

**问题：** 构建 CUDA 扩展时，构建系统找不到 PyTorch。

**解决方案：**
```bash
# 使用 --no-build-isolation 使用已安装的 PyTorch
cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization
pip install . --no-build-isolation
```

#### "libc10.so: cannot open shared object file"

**问题：** 编译的 CUDA 扩展找不到 PyTorch 的共享库。

**解决方案：** 设置库路径：
```bash
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH
```

持久化添加到 `~/.bashrc`。

---

### PyTorch 安装问题

#### 安装超时

**问题：** PyTorch 下载太慢或超时。

**解决方案：** 使用更快的镜像：
```bash
pip install torch torchvision --extra-index-url https://mirrors.aliyun.com/pytorch-wheels/cu121
```

#### "No matching distribution found for torch"

**问题：** 找不到与 Python 版本兼容的 PyTorch 版本。

**解决方案：** 使用 extra-index-url 选项：
```bash
pip install torch torchvision --extra-index-url https://download.pytorch.org/whl/cu124
```

---

### COLMAP 问题

#### "colmap: command not found"

**问题：** COLMAP 未安装或不在 PATH 中。

**解决方案：**
```bash
# Ubuntu/Debian
sudo apt install colmap

# 验证
colmap --version
```

#### COLMAP 重建失败

**问题：** COLMAP 无法重建场景，特别是在弱纹理环境（白墙、玻璃）。

**解决方案：**
1. **增加重叠** — 确保帧间重叠 80%+
2. **使用更多特征** — 增加 SIFT 提取：
   ```bash
   colmap feature_extractor --SiftExtraction.max_num_features 16384
   ```
3. **使用穷举匹配** 而非顺序匹配：
   ```bash
   colmap exhaustive_matcher --database_path database.db
   ```
4. **使用 SLAM 备选方案** — 详见 [SLAM 备选方案](/docs_zh/slam_fallback.md)

---

## 运行时问题

### D455 未检测到

#### "No device found"

**问题：** D455 已连接但 pyrealsense2 检测不到。

**解决方案：**
1. 检查 USB 连接：
   ```bash
   lsusb | grep -i realsense
   ```

2. 安装 udev 规则：
   ```bash
   sudo cp /lib/udev/rules.d/99-realsense-libusb.rules /etc/udev/rules.d/
   sudo udevadm control --reload-rules
   sudo udevadm trigger
   ```

3. 重新连接相机

#### "Permission denied" 或 "Access denied"

**问题：** 非 root 用户无法访问设备。

**解决方案：**
```bash
# 将用户添加到 video 组
sudo usermod -a -G video $USER

# 注销后重新登录，或运行：
newgrp video
```

---

### D455 IMU 权限问题

#### "Failed to open scan_element ... Permission denied"

**问题：** D455 的 IMU（HID 传感器）权限不足，导致 "Couldn't resolve requests" 或 IMU 访问被拒绝。

**错误信息：**
```
RuntimeError: Failed to open scan_element ... Permission denied
RuntimeError: Couldn't resolve requests
```

**原因：** D455 的 IMU 需要访问 `/sys/devices/.../iio:device*/` 路径，这需要特殊的 udev 规则。

**解决方案：**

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

# 或添加到 ~/.bashrc 自动运行
echo 'bash /home/qstdc/Royin_Project/realsense/tools/fix_realsense_imu.sh' >> ~/.bashrc
source ~/.bashrc
```

**方法 3：创建 udev 规则**
```bash
sudo cp tools/99-realsense.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger
```

**方法 4：快速解决 — 禁用 IMU**
```bash
python src/capture/bag_recorder.py --output data/raw/test.bag --duration 60 --no-imu
```

# 手动修改权限（需要 sudo）
sudo chmod -R 666 /sys/bus/iio/devices/iio:device*
```

**验证 IMU 是否正常工作：**
```bash
python -c "
import pyrealsense2 as rs
ctx = rs.context()
devices = ctx.query_devices()
for dev in devices:
    print(f'Device: {dev.get_info(rs.camera_info.name)}')
    # 检查 IMU 是否可用
    sensors = dev.query_sensors()
    for s in sensors:
        print(f'  Sensor: {s.get_info(rs.camera_info.name)}')
"
```

---

### 训练问题

#### 内存不足 (OOM)

**问题：** GPU 在训练期间耗尽内存。

**解决方案：**
1. **降低分辨率：**
   ```bash
   ./scripts/train_gaussian.sh --scene data --resolution 0.5
   ```

2. **使用更少的帧：**
   增加提取帧时的 `--every-n`：
   ```bash
   python src/preprocess/extract_frames.py --bag data/raw_bags/test.bag --output data/images --every-n 3
   ```

3. **减少批量大小** — 编辑训练脚本

4. **使用梯度检查点** — 某些 3DGS 变体支持

#### 训练极慢

**问题：** 训练时间比预期长得多。

**解决方案：**
1. **检查 GPU 利用率：**
   ```bash
   nvidia-smi
   ```

2. **确保 CUDA 可用：**
   ```bash
   python -c "import torch; print(torch.cuda.is_available())"
   ```

3. **使用更快的 COLMAP** — 编译带 CUDA 支持的 COLMAP

4. **降低图像分辨率** — 使用 720p 而非 1080p

#### "RuntimeError: CUDA out of memory"

**问题：** 特定迭代在密集化期间耗尽内存。

**解决方案：**
- 减少训练脚本中的 `--densify_until_iter`
- 或减少总迭代次数

---

### 导入错误

#### "ImportError: cannot import name 'GaussianRasterization'"

**问题：** 使用了错误的导入名称。

**解决方案：**
```python
# 正确的导入
from diff_gaussian_rasterization import GaussianRasterizer, GaussianRasterizationSettings

# 不是
# from diff_gaussian_rasterization import GaussianRasterization
```

#### "ModuleNotFoundError: No module named 'diff_gaussian_rasterization'"

**问题：** CUDA 扩展未安装。

**解决方案：**
```bash
cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization
pip install . --no-build-isolation
```

---

## 数据问题

### 重建质量差

**问题：** 最终 3D 模型有伪影或缺失部分。

**解决方案：**
1. **采集技巧：**
   - 缓慢移动（< 5 cm/s）
   - 保持 70-80% 重叠
   - 从多个角度覆盖每个区域
   - 锁定曝光（不使用自动曝光）

2. **更多帧** — 提取每一帧而不是跳过：
   ```bash
   python src/preprocess/extract_frames.py --bag data/raw_bags/test.bag --output data/images --every-n 1
   ```

3. **清理数据** — 移除模糊帧：
   ```bash
   python src/preprocess/extract_frames.py --bag data/raw_bags/test.bag --output data/images --blur-threshold 80
   ```

### 帧提取不生成图像

**问题：** extract_frames.py 运行但不生成图像。

**解决方案：**
1. 检查 .bag 文件是否有效：
   ```bash
   python -c "import pyrealsense2 as rs; pipeline = rs.pipeline(); cfg = rs.config(); cfg.enable_device_from_file('data/raw_bags/test.bag'); profile = pipeline.start(cfg); print('Bag OK')"
   ```

2. 确保 .bag 文件路径正确且文件存在

---

## 获取帮助

如果遇到未列出的问题：

1. 查看 [GitHub Issues](https://github.com/graphdeco-inria/gaussian-splatting/issues) 了解 3DGS 特定问题
2. 查看 [Intel RealSense 支持](https://www.intel.com/content/www/us/en/developer/articles/intel-realsense/d400-series-getting-started.html)
3. 查看 [COLMAP 文档](https://colmap.github.io/)

---

## 调试命令

用于调试的有用命令：

```bash
# 检查 GPU
nvidia-smi

# 检查 CUDA
python -c "import torch; print(torch.cuda.is_available(), torch.version.cuda)"

# 检查设备检测
python -c "import pyrealsense2 as rs; ctx = rs.context(); devices = ctx.query_devices(); print(f'Devices: {len(devices)}')"

# 检查 COLMAP
colmap --version

# 检查库路径
echo $LD_LIBRARY_PATH
```
