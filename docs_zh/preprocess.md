# 预处理

将录制的 .bag 文件转换为适合 COLMAP 和 3D 高斯溅射的格式。

---

## 概述

采集数据后，您需要：

1. **提取 RGB 帧** — 将 .bag 转换为图像序列
2. **（可选）提取深度图** — 用于深度先验 3DGS
3. **运行 COLMAP** — 生成相机位姿
4. **训练 3DGS** — 生成高斯模型

---

## 步骤 1：提取 RGB 帧

### 基本用法

```bash
python src/preprocess/extract_frames.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/images
```

### 选项

| 选项 | 默认值 | 描述 |
|------|--------|------|
| `--bag`, `-b` | （必填）| 输入 .bag 文件 |
| `--output`, `-o` | `data/images` | 输出目录 |
| `--every-n` | 1 | 每 N 帧保存一帧 |
| `--blur-threshold` | 60.0 | 丢弃模糊帧的阈值 |
| `--format` | jpg | 输出格式 (jpg/png) |
| `--quality` | 95 | JPEG 质量 (0-100) |

### 示例：加快处理

为减少处理时间，每隔一帧保存一次：

```bash
python src/preprocess/extract_frames.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/images \
    --every-n 2
```

### 示例：严格质量控制

丢弃运动模糊的帧：

```bash
python src/preprocess/extract_frames.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/images \
    --blur-threshold 80
```

### 输出

提取后：
```
data/images/
├── frame_00001.jpg
├── frame_00002.jpg
├── ...
└── cameras.json  # 相机内参
```

---

## 步骤 2：提取深度图（可选）

用于深度先验高斯溅射方法（如 DN-Splatter）：

```bash
python src/preprocess/extract_depth.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/depth \
    --every-n 2
```

### 选项

| 选项 | 默认值 | 描述 |
|------|--------|------|
| `--bag`, `-b` | （必填）| 输入 .bag 文件 |
| `--output`, `-o` | `data/depth` | 输出目录 |
| `--every-n` | 1 | 每 N 帧保存一帧 |
| `--preview` | False | 保存伪彩色预览 |

### 输出

```
data/depth/
├── depth_00000.png
├── depth_00001.png
└── preview/
    ├── preview_00000.jpg
    └── preview_00001.jpg
```

**注意：** 深度图是 16 位 PNG（单位为毫米）。

---

## 步骤 3：运行 COLMAP

使用运动恢复结构生成相机位姿：

```bash
chmod +x scripts/run_colmap.sh
./scripts/run_colmap.sh \
    --images data/images \
    --output data/colmap_output
```

### COLMAP 做什么

1. **特征提取** — 检测 SIFT 关键点
2. **特征匹配** — 匹配帧间特征
3. **稀疏重建** — 创建 3D 点云和相机位姿

### 预期输出

```
data/colmap_output/
└── sparse/
    └── 0/
        ├── cameras.bin   # 相机内参
        ├── images.bin    # 相机外参
        └── points3D.bin  # 3D 点云
```

### 故障排除

如果 COLMAP 失败，详见 [故障排除](/docs_zh/troubleshooting.md) - COLMAP 问题

---

## 步骤 4：训练 3D 高斯溅射

现在可以训练高斯模型：

```bash
chmod +x scripts/train_gaussian.sh
./scripts/train_gaussian.sh --scene data
```

详见 [环境配置](//docs_zh/environment_setup.md) 了解所需的 CUDA 扩展。

---

## 流程命令汇总

完整流程：

```bash
# 1. 提取帧
python src/preprocess/extract_frames.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/images

# 2. 提取深度（可选）
python src/preprocess/extract_depth.py \
    --bag data/raw_bags/exhibition_hall_001.bag \
    --output data/depth

# 3. 运行 COLMAP
./scripts/run_colmap.sh --images data/images --output data/colmap_output

# 4. 训练 3DGS
./scripts/train_gaussian.sh --scene data
```

---

## 帧选择技巧

### 需要多少帧？

| 场景大小 | 推荐帧数 |
|---------|---------|
| 小房间 | 50-100 帧 |
| 画廊 | 100-300 帧 |
| 大展厅 | 300-500 帧 |

### 确定 `--every-n`

```python
# 示例：5 分钟录制，15fps
总帧数 = 5 * 60 * 15 = 4500 帧
目标帧数 = 150

every_n = 总帧数 / 目标帧数 = 30
```

使用：`--every-n 30`

### 模糊阈值指南

| 阈值 | 效果 |
|------|------|
| < 30 | 非常严格（丢弃大多数帧） |
| 30-60 | 中等（推荐默认值） |
| 60-100 | 宽松（保留更多帧） |
| > 100 | 不过滤 |

---

## 数据质量检查清单

在继续 COLMAP 之前验证：

- [ ] 图像对焦清晰
- [ ] 无严重运动模糊
- [ ] 曝光一致（无闪烁）
- [ ] 帧间重叠足够
- [ ] 场景所有区域都被覆盖

---

## 下一步

- [训练](/docs_zh/training.md) — 运行 COLMAP 和 3DGS
- [部署](/docs_zh/deployment.md) — 查看您的模型
- [故障排除](/docs_zh/troubleshooting.md) — 常见问题
