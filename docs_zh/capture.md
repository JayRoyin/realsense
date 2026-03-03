# 数据采集

使用 Intel RealSense D455 录制高质量数据的指南。

---

## 硬件准备

### 所需设备

- **Intel RealSense D455** 深度相机
- **USB-C 数据线**（推荐 USB 3.2）
- **笔记本**（需要 SSD 存储，写入速度快）
- **三脚架或手持稳定器**（可选但推荐）

### 相机设置

对于展厅采集，推荐以下设置：

| 参数 | 值 | 原因 |
|------|-----|------|
| 彩色分辨率 | 1280×720 | 质量好，大小可控 |
| 彩色帧率 | 15 | 越低运动模糊越少 |
| 深度分辨率 | 1280×720 | 与彩色匹配 |
| 深度帧率 | 15 | 与彩色同步 |
| 曝光 | 手动 (166 μs) | 避免闪烁 |
| 白平衡 | 手动 (4600K) | 颜色一致 |

---

## 录制

### 基本录制

```bash
# 激活环境
conda activate realsense-gs

# 录制 5 分钟
python src/capture/bag_recorder.py \
    --output data/raw_bags/exhibition_hall_001.bag \
    --duration 300

# 或录制直到按 Ctrl+C
python src/capture/bag_recorder.py \
    --output data/raw_bags/exhibition_hall_001.bag
```

### 高级选项

```bash
# 更高分辨率 (1080p)
python src/capture/bag_recorder.py \
    --output data/raw_bags/test.bag \
    --resolution 1080p

# 手动曝光（用于恒定照明）
python src/capture/bag_recorder.py \
    --output data/raw_bags/test.bag \
    --exposure 200 \
    --white-balance 4500
```

### 命令行选项

| 选项 | 默认值 | 描述 |
|------|--------|------|
| `--output`, `-o` | `data/raw_bags/capture.bag` | 输出 .bag 文件路径 |
| `--duration`, `-d` | 无 | 录制时长（秒） |
| `--color-fps` | 15 | 彩色流帧率 |
| `--resolution` | 720p | 分辨率（720p 或 1080p） |
| `--exposure` | 166 | 手动曝光（μs），0 = 自动 |
| `--white-balance` | 4600 | 白平衡（K），0 = 自动 |
| `--no-imu` | False | 禁用 IMU 录制 |

### 常见问题

#### IMU 权限问题

如果遇到权限错误：
```
RuntimeError: Failed to open scan_element ... Permission denied
```

**解决方案 1：使用 --no-imu（快速解决）**
```bash
python src/capture/bag_recorder.py --output data/raw_bags/test.bag --duration 60 --no-imu
```

**解决方案 2：配置 udev 规则（推荐）**
详见 [故障排除 - D455 IMU 权限问题](/docs_zh/troubleshooting.md#d455-imu-权限问题)

---

## 最佳实践

### 采集技巧

1. **缓慢移动**
   - 步行速度移动（< 5 cm/s）
   - 避免快速旋转
   - 保持相机稳定

2. **覆盖范围**
   - 沿中央通道行走
   - 从各个角度靠近展品
   - 靠近物体（30-50 cm）
   - 在可能时从上方/下方拍摄

3. **重叠率**
   - 保持 70-80% 帧间重叠
   - 重叠越多重建越好

4. **照明**
   - 锁定曝光和白平衡
   - 避免移动的阴影
   - 如可能关闭自动照明

### 覆盖路径

```
推荐矩形展厅路径：

    ┌─────────────────────────┐
    │   展品 1   展品 2       │
    │   ┌───────┐   ┌───────┐ │
    │   │       │   │       │ │
    │   └───────┘   └───────┘ │
 ←1→ │                    ←2→ │
    │   展品 3   展品 4       │
    │   ┌───────┐   ┌───────┐ │
    │   │       │   │       │ │
    │   └───────┘   └───────┘ │
    └─────────────────────────┘
    
    ←1→: 第一次 - 中央通道
    ←2→: 第二次 - 靠近展品
```

### 应避免的情况

- ❌ 快速移动（导致运动模糊）
- ❌ 自动曝光（导致闪烁）
- ❌ 反光地板（对 SfM 有挑战）
- ❌ 无纹理的暗区域
- ❌ 录制期间移动的人
- ❌ 相机直射阳光

---

## 录制时长

| 场景大小 | 推荐时长 |
|---------|---------|
| 单个房间 | 2-3 分钟 |
| 小型画廊 | 5-10 分钟 |
| 大型展厅 | 10-20 分钟 |

---

## 录制后

录制完成后：

1. **验证文件：**
   ```bash
   ls -lh data/raw_bags/*.bag
   ```
   
   5 分钟录制在 15fps 下约为 1-2 GB。

2. **继续预处理：**
   详见 [预处理](/docs_zh/preprocess.md)

---

## 故障排除

### 相机未检测到

详见 [故障排除](/docs_zh/troubleshooting.md) - D455 未检测到

### 存储警告

录制生成大文件：
- 1 分钟 ≈ 200-400 MB
- 10 分钟 ≈ 2-4 GB

录制前确保有足够的可用空间。

### 丢帧警告

如果看到"丢帧"警告：
- 使用更快的 SSD
- 关闭其他应用程序
- 降低 FPS（尝试 10 fps）
