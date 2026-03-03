# Deployment

This guide covers how to view and share your trained 3D Gaussian Splatting models.

---

## Overview

After training, you'll have a `.ply` file containing the Gaussian primitives. There are several ways to view and share the results:

| Method | Platform | Quality | Ease |
|--------|----------|---------|------|
| SIBR Viewer | Desktop (Linux/Windows) | Highest | Easy |
| Web Viewer | Browser (All platforms) | High | Medium |
| Unity VR | VR Headset | High | Advanced |

---

## 1. SIBR Desktop Viewer

The Inria 3DGS repository includes a pre-built SIBR (Simple Image-Based Renderer) viewer.

### Quick Start

```bash
# Run the viewer
./tools/gaussian-splatting/SIBR_viewers/bin/SIBR_gaussianViewer_app \
    -m output/models/<timestamp>
```

### Controls

| Key | Action |
|-----|--------|
| W/A/S/D | Move camera |
| Mouse drag | Look around |
| Scroll | Zoom |
| Shift | Move faster |
| Space | Toggle fly mode |

### Troubleshooting

#### "SIBR_viewer: command not found"

The viewer binary may not be executable:
```bash
chmod +x tools/gaussian-splatting/SIBR_viewers/bin/SIBR_gaussianViewer_app
```

#### Missing Libraries

If you get library errors:
```bash
ldd tools/gaussian-splatting/SIBR_viewers/bin/SIBR_gaussianViewer_app
```

Install missing libraries (usually `libgl1`, `libxcb-icccm`, etc.).

---

## 2. Web Viewer

Deploy your model to the web for easy sharing.

### Option A: SuperSplat

1. Open [supers.gplattri.cloud](https://supersplat.gtri.cloud/) in your browser
2. Drag and drop your `.ply` file
3. Save the HTML file
4. Host anywhere (GitHub Pages, Netlify, etc.)

### Option B: Three.js Integration

For custom web integration, use the Gaussian Splatting Three.js loader:

```javascript
import * as THREE from 'three';
import { GaussianSplattingLoader } from 'three/addons/loaders/GaussianSplattingLoader.js';

const loader = new GaussianSplattingLoader();
loader.load('model.ply', (gltf) => {
    scene.add(gltf.scene);
});
```

See [mkkellogg/gaussian-splats-3d](https://github.com/mkkellogg/gaussian-splats-3d) for more details.

### Option C: Export to Video

If you just need a video:

```bash
# Run the training with video output
# Or use SIBR with screen recording
```

---

## 3. VR Deployment

For immersive viewing in VR headsets.

### Unity Integration

1. **Download Unity Package:**
   Get the Gaussian Splatting Unity package from [GaussianSplatingUnity](https://github.com/ashawkey/gaussian-splatting-unity)

2. **Import to Unity:**
   - Open Unity (2021.3+)
   - Package Manager → Add package from tarball
   - Import the downloaded package

3. **Load Model:**
   - Place your `.ply` file in `Assets/`
   - Use the Gaussian Splatting prefab
   - Assign the model file

4. **Build for VR:**
   - Install Oculus Integration or SteamVR
   - Build for your target platform

### Quest Browser

For Meta Quest:
1. Convert to Quest-compatible format using specialized tools
2. Host on a web server
3. Access via Quest Browser

---

## 4. Export to Other Formats

### Export to Mesh

If you need a traditional 3D mesh:

```bash
# Use the Gaussian Splatting MeshLab export
# Or use the included tools
python -c "
import torch
from plyfile import PlyData

# Load point cloud
plydata = PlyData.read('point_cloud.ply')

# Extract vertices, colors, etc.
# Convert to mesh using marching cubes or other methods
"
```

### Export to Image Sequence

For video production:

```bash
# Use SIBR with camera path
./tools/gaussian-splatting/SIBR_viewers/bin/SIBR_gaussianViewer_app \
    -m output/models/<timestamp> \
    --exportVideos path/to/output
```

---

## Hosting Recommendations

| Platform | Best For | Limitations |
|----------|----------|-------------|
| GitHub Pages | Open source demos | No streaming support |
| Netlify/Vercel | Quick demos | Bandwidth limits |
| Self-hosted VPS | Production | Requires setup |
| S3 + CloudFront | High traffic | Cost |

---

## Performance Tips

### Reduce Model Size

Before deployment, simplify the model:

```bash
# Reduce number of Gaussians
python -c "
import torch
from plyfile import PlyData
import numpy as np

# Load and subsample
ply = PlyData.read('input.ply')
# ... subsample logic ...
ply.write('output.ply')
"
```

### Web Optimization

For web deployment:
- Use compressed models
- Enable progressive loading
- Set appropriate camera bounds

---

## Next Steps

- [Troubleshooting](troubleshooting.md) — Common issues
- [Environment Setup](environment_setup.md) — Original setup guide
