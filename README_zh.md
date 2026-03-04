# RealSense 展厅 3D 高斯溅射

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat&logo=python)](https://www.python.org/)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-22.04-orange?style=flat&logo=ubuntu)](https://ubuntu.com/)
[![License](https://img.shields.io/badge/License-Apache--2.0-green?style=flat)](LICENSE)
[![Hardware](https://img.shields.io/badge/Hardware-Intel%20D455-red?style=flat&logo=intel)](https://www.intel.com/content/www/us/en/developer/articles/intel-realsense/d400-series-getting-started.html)

使用 Intel RealSense D455 深度相机和 3D 高斯溅射技术重建展厅的完整端到端流程。

---

## 最新消息

- **【2026.03.03】** 项目初始化 — 完成从 D455 采集到 3DGS 训练的完整流程
- **【2026.03.03】** 支持 D455 .bag 录制、帧提取、COLMAP SfM 和高斯溅射训练

---

## 简介

本项目提供了一套完整的workflow，用于使用 Intel RealSense D455 深度相机和 3D 高斯溅射（3DGS）渲染技术创建展厅的高保真 3D 数字孪生。

**为什么展厅适合用高斯溅射？**

与传统网格重建（如 MeshRoom、Open3D）相比，3D 高斯溅射具有以下优势：
- **优秀处理反光表面** — 玻璃展柜、抛光展品
- **照片级真实感新视角合成** — 可在浏览器中漫游展厅
- **高效渲染** — 现代 GPU 实时渲染

**技术路线**

我们采用**纯高斯溅射路线**：
1. 手持 D455 走遍展厅采集
2. 提取 RGB 帧 + 可选深度图
3. COLMAP 计算相机位姿
4. 训练 3D 高斯模型
5. 部署到 Web / VR

---

## 流程概览

```mermaid
flowchart TD
    A["📸 1. 数据采集<br/>D455 .bag 录制"] --> B["🔧 2. 预处理<br/>提取 RGB + 深度"]
    B --> C["🗺️ 3. 运动恢复结构<br/>COLMAP 稀疏重建"]
    C --> D["🧠 4. 训练<br/>3D 高斯溅射"]
    D --> E["🖥️ 5. 部署<br/>Web / VR / 桌面端"]
    
    B -->|可选| B2["深度图<br/>用于深度先验 3DGS"]
    C -->|备选| C2["SLAM (ORB‑SLAM3)<br/>用于弱纹理场景"]
    D -->|输出| D2[".ply 高斯模型"]
    
    classDef subgraphStyle fill:#f9f9f9,stroke:#333,stroke-width:2px,stroke-dasharray:5 5,rx:10,ry:10,font-size:14px
    classDef nodeStyle fill:#e1f5fe,stroke:#0277bd,stroke-width:2px,rx:10,ry:10
    classDef outputStyle fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,rx:10,ry:10
    
    class A,B,C,D,E nodeStyle
    class D2 outputStyle
```

---

## 快速开始

> 🇺🇸 **English Version**: [English README](README.md) | [English Docs](docs/)

### 🔧 1. 环境配置

完整环境配置指南：[环境配置](docs_zh/environment_setup.md)

包含：Conda 环境、Python 依赖、Intel RealSense SDK、COLMAP 和 3D 高斯溅射 CUDA 扩展。

> **注意**：本项目使用了 Git 子模块。克隆仓库时请包含所有子模块：
> ```bash
> git clone --recursive https://github.com/<your-org>/realsense-exhibition-gs.git
> # 如果已经克隆：
> git submodule update --init --recursive
> ```

### 📸 2. 数据采集 [[DOC]](/docs_zh/capture.md)

连接 D455 到笔记本并录制 .bag 文件：

```bash
conda activate realsense-gs
python src/capture/bag_recorder.py --output data/raw_bags/exhibition_hall_001.bag --duration 300
```

最佳实践：
- 缓慢移动（< 5 cm/s）避免运动模糊
- 保持 70-80% 帧间重叠
- 锁定曝光避免闪烁
- 每个展品从 5-10 个不同角度拍摄

### 🔧 3. 预处理 [[DOC]](/docs_zh/preprocess.md)

从录制的 .bag 文件提取 RGB 帧：

```bash
python src/preprocess/extract_frames.py --bag data/raw_bags/exhibition_hall_001.bag --output data/images --every-n 2
```

### 🗺️ 4. 运行 COLMAP [[DOC]](/docs_zh/training.md)

使用运动恢复结构生成相机位姿：

```bash
chmod +x scripts/run_colmap.sh
./scripts/run_colmap.sh --images data/images --output data/colmap_output
```

### 🧠 5. 训练 3D 高斯溅射

```bash
chmod +x scripts/train_gaussian.sh
./scripts/train_gaussian.sh --scene data --iters 30000
```

### 🚀 6. 部署

查看训练好的模型：
- **桌面端**：使用 SIBR Viewer
- **网页端**：基于 Three.js 的查看器
- **VR**：Unity 集成

详见 [部署指南](docs_zh/deployment.md)。

---

## 项目结构

```
realsense/
├── src/
│   ├── capture/
│   │   └── bag_recorder.py           # D455 .bag 录制
│   └── preprocess/
│       ├── extract_frames.py          # RGB 帧提取
│       └── extract_depth.py          # 深度图提取
├── scripts/
│   ├── run_colmap.sh                 # COLMAP SfM 流程
│   └── train_gaussian.sh            # 3DGS 训练启动器
├── tools/
│   └── gaussian-splatting/          # 3DGS 仓库
├── data/
│   ├── raw_bags/                     # 录制的 .bag 文件
│   ├── images/                       # 提取的 RGB 帧
│   ├── depth/                        # 提取的深度图
│   └── colmap_output/                # COLMAP 稀疏模型
├── output/
│   ├── models/                       # 训练好的高斯模型
│   └── renders/                      # 渲染视频/图片
├── docs/                             # 英文文档
├── docs_zh/                          # 中文文档
├── configs/                          # 配置文件
├── assets/                           # 媒体和图表
├── requirements.txt                  # Python 依赖
├── README.md                         # 英文版说明
├── README_zh.md                      # 中文版说明
└── LICENSE                           # Apache 2.0
```

---

## 硬件推荐

| 组件 | 最低配置 | 推荐配置 |
|------|---------|---------|
| **GPU** | RTX 3060 12GB | RTX 3090/4090 24GB |
| **内存** | 16GB | 32GB+ |
| **存储** | 512GB SSD | 1TB+ NVMe SSD |
| **相机** | D455 | D455 |

---

## 常见问题

遇到问题？查看我们的 [故障排除指南](docs_zh/troubleshooting.md)，包括：

- CUDA 扩展构建失败
- COLMAP 重建失败
- 训练时内存不足
- D455 检测问题

> **数据管理**：大型数据文件（图像、COLMAP 数据库、训练模型）已通过 `.gitignore` 排除。
> - **图像**：请将提取的帧放入 `data/images/`
> - **COLMAP**：输出将生成在 `data/colmap_output/`
> - **模型**：训练好的模型将保存在 `output/models/`

---

## 引用

```bibtex
@software{realsense-gs,
  author = {RealSense Exhibition Hall Team},
  title = {RealSense Exhibition Hall 3D Gaussian Splatting},
  year = {2026},
  month = March,
  version = {1.0.0},
  url = {https://github.com/<your-org>/realsense-exhibition-gs},
  license = {Apache-2.0}
}
```

---

## 许可证

本项目基于 **Apache 2.0** 许可证发布。详见 [LICENSE](LICENSE) 文件。

---

## 致谢

本项目基于以下优秀的开源项目构建：

- [Intel RealSense SDK](https://github.com/IntelRealSense/librealsense) — D455 相机驱动
- [3D Gaussian Splatting (Inria)](https://github.com/graphdeco-inria/gaussian-splatting) — 核心训练框架
- [COLMAP](https://colmap.github.io/) — 运动恢复结构
- [OpenCV](https://opencv.org/) — 图像处理
- [DN-Splatter](https://github.com/facebookresearch/dn-splatter) — 深度先验高斯方法
