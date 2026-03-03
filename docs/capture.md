# Data Capture

Guide for recording high-quality data with Intel RealSense D455.

---

## Hardware Setup

### Required Equipment

- **Intel RealSense D455** depth camera
- **USB-C cable** (USB 3.2 recommended)
- **Laptop** with SSD storage (fast write speed required)
- **Tripod or handheld stabilizer** (optional but recommended)

### Camera Settings

For exhibition hall capture, we recommend these settings:

| Parameter | Value | Reason |
|-----------|-------|--------|
| Color Resolution | 1280×720 | Good quality, manageable size |
| Color FPS | 15 | Lower = less motion blur |
| Depth Resolution | 1280×720 | Matches color |
| Depth FPS | 15 | Sync with color |
| Exposure | Manual (166 μs) | Avoid flickering |
| White Balance | Manual (4600K) | Consistent color |

---

## Recording

### Basic Recording

```bash
# Activate environment
conda activate realsense-gs

# Record for 5 minutes
python src/capture/bag_recorder.py \
    --output data/raw_bags/exhibition_hall_001.bag \
    --duration 300

# Or record until Ctrl+C
python src/capture/bag_recorder.py \
    --output data/raw_bags/exhibition_hall_001.bag
```

### Advanced Options

```bash
# Higher resolution (1080p)
python src/capture/bag_recorder.py \
    --output data/raw_bags/test.bag \
    --resolution 1080p

# Manual exposure (for consistent lighting)
python src/capture/bag_recorder.py \
    --output data/raw_bags/test.bag \
    --exposure 200 \
    --white-balance 4500
```

### Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--output`, `-o` | `data/raw_bags/capture.bag` | Output .bag file path |
| `--duration`, `-d` | None | Recording duration in seconds |
| `--color-fps` | 15 | Color stream frame rate |
| `--resolution` | 720p | Resolution (720p or 1080p) |
| `--exposure` | 166 | Manual exposure (μs), 0 = auto |
| `--white-balance` | 4600 | White balance (K), 0 = auto |
| `--no-imu` | False | Disable IMU recording |

---

## Best Practices

### Capture Technique

1. **Slow Movement**
   - Move at walking pace (< 5 cm/s)
   - Avoid fast rotations
   - Hold camera steady

2. **Coverage**
   - Walk down center aisles
   - Approach exhibits at angles
   - Get close to objects (30-50 cm)
   - Capture under/exhibit from above when possible

3. **Overlap**
   - Maintain 70-80% overlap between frames
   - More overlap = better reconstruction

4. **Lighting**
   - Lock exposure and white balance
   - Avoid moving shadows
   - Turn off automatic lights if possible

### Coverage Pattern

```
Recommended path for a rectangular hall:

    ┌─────────────────────────┐
    │   Exhibit 1   Exhibit 2│
    │   ┌───────┐   ┌───────┐│
    │   │       │   │       ││
    │   └───────┘   └───────┘│
←1→ │                    ←2→ │
    │   Exhibit 3   Exhibit 4│
    │   ┌───────┐   ┌───────┐│
    │   │       │   │       ││
    │   └───────┘   └───────┘│
    └─────────────────────────┘
    
    ←1→: First pass - center aisle
    ←2→: Second pass - close to exhibits
```

### What to Avoid

- ❌ Fast movement (causes motion blur)
- ❌ Auto exposure (causes flickering)
- ❌ Reflective floors (challenging for SfM)
- ❌ Dark areas without texture
- ❌ Moving people during capture
- ❌ Direct sunlight on camera

---

## Recording Duration

| Scene Size | Recommended Duration |
|------------|---------------------|
| Single room | 2-3 minutes |
| Small gallery | 5-10 minutes |
| Large hall | 10-20 minutes |

---

## Post-Capture

After recording:

1. **Verify the file:**
   ```bash
   ls -lh data/raw_bags/*.bag
   ```
   
   A 5-minute recording at 15fps should be ~1-2 GB.

2. **Proceed to preprocessing:**
   See [Preprocessing](preprocess.md)

---

## Troubleshooting

### Camera Not Detected

See [Troubleshooting](troubleshooting.md) - D455 Not Detected

### Storage Warning

Recording generates large files:
- 1 minute ≈ 200-400 MB
- 10 minutes ≈ 2-4 GB

Ensure sufficient free space before recording.

### Frame Drop Warning

If you see "frame drop" warnings:
- Use a faster SSD
- Close other applications
- Reduce FPS (try 10 fps)
