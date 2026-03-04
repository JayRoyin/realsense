# Blender 可视化集成指南

本文档介绍如何将训练好的 3D 高斯溅射模型导出并在 Blender 中可视化，使用 KIRI Engine 的 3DGS Render 插件。

---

## 前置要求

- 已安装 Blender 4.x
- 已训练好的 3DGS 模型（来自本流程）
- 3DGS Render 插件

---

## 安装 3DGS Render 插件

### 方法 1：从 GitHub Releases 下载

1. 访问 [3DGS Render GitHub Releases](https://github.com/Kiri-Innovation/3dgs-render-blender-addon/releases)
2. 下载最新版本（如 `3dgs-render-vX.X.X.zip`）
3. 打开 Blender
4. 进入 **编辑 > 偏好设置 > 插件**
5. 点击 **安装...** 并选择下载的 ZIP 文件
6. 勾选启用插件

### 方法 2：从 Blender Market 下载

1. 访问 [Blender Market](https://blendermarket.com/products/3dgs-render-by-kiri-engine)
2. 下载免费版本
3. 按上述步骤安装

---

## 导出模型为 PLY

训练完成后，将模型导出为 PLY 格式：

```bash
# 方法 1：使用导出脚本
cd /home/qstdc/Royin_Project/realsense
python src/export_ply.py --model_path output/models/your_model

# 或指定输出路径
python src/export_ply.py --model_path output/models/your_model --output scene.ply
```

### 导出选项

| 选项 | 说明 |
|------|------|
| `--model_path` | 训练模型目录路径（必填） |
| `--output` | 输出 PLY 文件路径（默认：`<model>/scene.ply`） |
| `--iteration` | 导出的特定迭代次数（默认：最新） |

---

## 导入 Blender

1. 打开 Blender
2. 进入 **文件 > 导入**
3. 选择 **3DGS (.ply)** 导入选项
4. 选择导出的 PLY 文件
5. 点击 **导入 3DGS**

高斯图将显示为点云，可以：
- 旋转、缩放和移动
- 使用 Eevee 实时渲染
- 编辑和优化
- 制作动画

---

## 3DGS Render 功能使用

### 编辑模式

在编辑模式下，3DGS 文件显示为网格对象，支持：
- 修改器
- 颜色绘制
- 裁剪工具
- 简化

### 渲染模式

在渲染模式下，您可以：
- 实时视口渲染
- 光照反应
- 阴影投射
- 景深效果

### 最佳效果技巧

1. **高质量模式**：启用 HQ 模式以获得更好的视觉效果（速度较慢）
2. **透明度**：使用 LQ 透明度模式加快渲染
3. **合成**：使用一键合成获得专业效果

---

## 故障排除

### PLY 导入失败

- 确保使用正确的 PLY 格式（由 `export_ply.py` 生成）
- 检查 PLY 是否包含高斯属性（scale、rotation、opacity）

### 渲染缓慢

- 使用简化工具减少高斯数量
- 使用 LQ 透明度模式
- 启用代理模式以加快视口交互

### 没有光照反应

- 确保在渲染模式（不是编辑模式）
- 在 Blender 中添加场景光源
- 检查 Eevee 渲染设置

---

## 相关文档

- [官方 3DGS Render 文档](https://www.kiriengine.app/blender-addon/3dgs-render)
- [视频教程](https://www.youtube.com/playlist?list=...)
- [KIRI Engine 网站](https://www.kiriengine.app/)

---

## 替代导出选项

### 使用 gaussian-splatting 内置导出

也可以直接从训练输出导出：

```bash
cd tools/gaussian-splatting
python -c "
import sys
sys.path.insert(0, '.')
from scene.gaussian_model import GaussianModel
import torch

# 加载检查点
checkpoint = torch.load('../output/models/your_model/chkpnt0.pth', map_location='cpu')
model = GaussianModel(0, 0)
model.load_state_dict(checkpoint['gaussians'])
model.save_ply('../output/models/your_model/point_cloud.ply')
"
```

---

## 相关文档

- [故障排除](troubleshooting.md)
- [环境验证](verification.md)
- [训练指南](docs_zh/training.md)
