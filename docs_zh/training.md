# 训练

运行 COLMAP 和 3D 高斯溅射训练的指南。

---

## 概述

训练流程包括两个阶段：

1. **COLMAP** — 运动恢复结构生成相机位姿
2. **3DGS 训练** — 训练高斯基元

---

## 步骤 1：COLMAP

### 运行 COLMAP

```bash
chmod +x scripts/run_colmap.sh
./scripts/run_colmap.sh --images data/images --output data/colmap_output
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

### COLMAP 选项

编辑 `scripts/run_colmap.sh` 自定义：

| 参数 | 默认值 | 描述 |
|------|--------|------|
| `max_image_size` | 3200 | 最大图像尺寸 |
| `max_num_features` | 8192 | 每图像最大 SIFT 特征数 |
| `overlap` | 20 | 顺序匹配重叠数 |

### 验证

检查重建质量：

```bash
colmap model_analyzer --path data/colmap_output/sparse/0
```

预期输出显示：
- 已注册图像数量
- 3D 点数量
- 每个点的平均观测数

---

## 步骤 2：3DGS 训练

### 基本训练

```bash
chmod +x scripts/train_gaussian.sh
./scripts/train_gaussian.sh --scene data
```

### 训练选项

| 选项 | 默认值 | 描述 |
|------|--------|------|
| `--scene` | （必填）| 数据目录 |
| `--output` | `output/models/...` | 输出目录 |
| `--iters` | 30000 | 训练迭代次数 |
| `--resolution` | -1 | 分辨率比例 |

### 示例命令

```bash
# 快速测试 (1000 次迭代)
./scripts/train_gaussian.sh --scene data --iters 1000

# 完整训练，自定义输出
./scripts/train_gaussian.sh \
    --scene data \
    --output output/models/hall_v1 \
    --iters 30000
```

### 输出

```
output/models/<时间戳>/
├── cameras.json
├── cfg_args
├── point_cloud/
│   └── iteration_30000/
│       └── point_cloud.ply
└── training/
    └── ...
```

---

## 训练参数

### 推荐设置

| 场景大小 | 迭代次数 | 分辨率 |
|---------|---------|--------|
| 小 | 15000 | 1.0 |
| 中 | 30000 | 1.0 |
| 大 | 45000 | 0.5 |

### 内存优化

如果内存不足：

```bash
# 降低分辨率
./scripts/train_gaussian.sh --scene data --resolution 0.5

# 或减少图像数量
# (使用更高的 --every-n 重新提取)
```

---

## 运行时环境

### 库路径

CUDA 扩展需要 PyTorch 库：

```bash
# 训练前设置
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH

# 或使用提供的脚本自动处理
```

### GPU 显存

| GPU | 最大分辨率 | 推荐 |
|-----|----------|------|
| RTX 3060 12GB | 0.5-0.75 | 0.5 |
| RTX 3080 12GB | 0.75-1.0 | 0.75 |
| RTX 3090 24GB | 1.0 | 1.0 |
| RTX 4090 24GB | 1.0 | 1.0 |

---

## 训练过程

### 训练期间发生什么

1. **初始化** (iter 0-500)
   - 加载 COLMAP 稀疏点
   - 初始化高斯基元

2. **密集化** (iter 500-15000)
   - 添加新高斯
   - 拆分大高斯
   - 剪除小高斯

3. **优化** (iter 15000-30000)
   - 固定高斯数量
   - 精炼位置和颜色
   - 优化不透明度

4. **最终** (iter 30000)
   - 导出点云
   - 保存最终模型

### 监控

训练每 100 次迭代输出指标：
- 损失值
- PSNR
- 高斯数量

---

## 故障排除

### COLMAP 失败

详见 [故障排除](/docs_zh/troubleshooting.md) - COLMAP 问题

### 训练崩溃

- **OOM**：降低分辨率或图像数量
- **CUDA 错误**：检查 GPU，更新驱动
- **导入错误**：验证 CUDA 扩展已安装

### 质量差

- 增加训练迭代次数
- 使用更多输入帧
- 确保 COLMAP 注册良好

---

## 进阶用法

### 自定义训练脚本

直接编辑 `scripts/train_gaussian.sh`：

```bash
python train.py \
    --source_path $SCENE_DIR \
    --model_path $OUTPUT_DIR \
    --iterations 30000 \
    --densify_until_iter 15000 \
    --densification_interval 100 \
    --opacity_reset_interval 3000 \
    --lambda_dssim 0.2
```

### 继续训练

```bash
python train.py \
    --source_path $SCENE_DIR \
    --model_path $OUTPUT_DIR \
    --start_checkpoint output/models/.../point_cloud/iteration_15000/point_cloud.ply
```

---

## 下一步

训练后：

1. [部署](/docs_zh/deployment.md) — 查看您的模型
2. [故障排除](/docs_zh/troubleshooting.md) — 常见问题
