# 部署指南

如何查看和分享训练好的 3D 高斯溅射模型。

---

## 概述

训练后，您将获得一个包含高斯基元的 `.ply` 文件。有几种方式查看和分享结果：

| 方法 | 平台 | 质量 | 难度 |
|------|------|------|------|
| SIBR Viewer | 桌面端 (Linux/Windows) | 最高 | 简单 |
| 网页查看器 | 浏览器（所有平台） | 高 | 中等 |
| Unity VR | VR 头显 | 高 | 进阶 |

---

## 1. SIBR 桌面查看器

Inria 3DGS 仓库包含预编译的 SIBR（简单基于图像的渲染器）查看器。

### 快速开始

```bash
# 运行查看器
./tools/gaussian-splatting/SIBR_viewers/bin/SIBR_gaussianViewer_app \
    -m output/models/<时间戳>
```

### 操作控制

| 按键 | 动作 |
|------|------|
| W/A/S/D | 移动相机 |
| 鼠标拖动 | 环顾四周 |
| 滚轮 | 缩放 |
| Shift | 更快移动 |
| Space | 切换飞行模式 |

### 故障排除

#### "SIBR_viewer: command not found"

查看器二进制文件可能没有执行权限：
```bash
chmod +x toolsting/SIBR_viewers/bin/SIBR_gaussianViewer_app/gaussian-splat
```

#### 缺少库

如果有库错误：
```bash
ldd tools/gaussian-splatting/SIBR_viewers/bin/SIBR_gaussianViewer_app
```

安装缺失的库（通常是 `libgl1`、`libxcb-icccm` 等）。

---

## 2. 网页部署

轻松分享到网页。

### 选项 A：SuperSplat

1. 在浏览器中打开 [supers.gplattri.cloud](https://supersplat.gtri.cloud/)
2. 拖放您的 `.ply` 文件
3. 保存 HTML 文件
4. 托管在任何地方（GitHub Pages、Netlify 等）

### 选项 B：Three.js 集成

用于自定义网页集成，使用高斯溅射 Three.js 加载器：

```javascript
import * as THREE from 'three';
import { GaussianSplattingLoader } from 'three/addons/loaders/GaussianSplattingLoader.js';

const loader = new GaussianSplattingLoader();
loader.load('model.ply', (gltf) => {
    scene.add(gltf.scene);
});
```

详见 [mkkellogg/gaussian-splats-3d](https://github.com/mKKellogg/gaussian-splats-3d)。

### 选项 C：导出为视频

如果只需要视频：

```bash
# 使用带相机路径的 SIBR
./tools/gaussian-splatting/SIBR_viewers/bin/SIBR_gaussianViewer_app \
    -m output/models/<时间戳> \
    --exportVideos 输出路径
```

---

## 3. VR 部署

用于 VR 头显的沉浸式查看。

### Unity 集成

1. **下载 Unity 包：**
   从 [GaussianSplatingUnity](https://github.com/ashawkey/gaussian-splatting-unity) 获取高斯溅射 Unity 包

2. **导入 Unity：**
   - 打开 Unity (2021.3+)
   - 包管理器 → 从 tarball 添加包
   - 导入下载的包

3. **加载模型：**
   - 将 `.ply` 文件放入 `Assets/`
   - 使用高斯溅射预制体
   - 分配模型文件

4. **构建 VR：**
   - 安装 Oculus Integration 或 SteamVR
   - 为目标平台构建

### Quest 浏览器

对于 Meta Quest：
1. 使用专用工具转换为 Quest 兼容格式
2. 托管在网页服务器上
3. 通过 Quest 浏览器访问

---

## 4. 导出为其他格式

### 导出为网格

如果需要传统 3D 网格：

```bash
# 使用高斯溅射 MeshLab 导出
# 或使用附带的工具
python -c "
import torch
from plyfile import PlyData

# 加载点云
plydata = PlyData.read('point_cloud.ply')

# 提取顶点、颜色等
# 使用移动立方体或其他方法转换为网格
"
```

### 导出为图像序列

用于视频制作：

```bash
# 使用带相机路径的 SIBR
./tools/gaussian-splatting/SIBR_viewers/bin/SIBR_gaussianViewer_app \
    -m output/models/<时间戳> \
    --exportVideos path/to/output
```

---

## 托管建议

| 平台 | 适合场景 | 限制 |
|------|---------|------|
| GitHub Pages | 开源演示 | 不支持流式传输 |
| Netlify/Vercel | 快速演示 | 带宽限制 |
| 自托管 VPS | 生产环境 | 需要设置 |
| S3 + CloudFront | 高流量 | 成本 |

---

## 性能优化

### 减小模型大小

部署前简化模型：

```bash
# 减少高斯数量
python -c "
import torch
from plyfile import PlyData
import numpy as np

# 加载并下采样
ply = PlyData.read('input.ply')
# ... 下采样逻辑 ...
ply.write('output.ply')
"
```

### 网页优化

网页部署：
- 使用压缩模型
- 启用渐进式加载
- 设置适当的相机边界

---

## 下一步

- [故障排除](docs_zh/troubleshooting.md) — 常见问题
- [环境配置](docs_zh/environment_setup.md) — 原始配置指南
