#!/usr/bin/env bash
# =============================================================================
#  run_colmap.sh — COLMAP Sparse Reconstruction for 3D Gaussian Splatting
# =============================================================================
#
#  Runs the full COLMAP feature extraction → matching → sparse reconstruction
#  pipeline on a directory of images extracted from D455 footage.
#
#  Usage:
#    chmod +x scripts/run_colmap.sh
#    ./scripts/run_colmap.sh                         # uses defaults
#    ./scripts/run_colmap.sh --images data/images --output data/colmap_output
#
#  Requirements:
#    - COLMAP installed (https://colmap.github.io/install.html)
#      Ubuntu: sudo apt install colmap
#      Or build from source for GPU support (strongly recommended)
#
#  Output structure expected by 3D Gaussian Splatting:
#    data/colmap_output/
#      ├── sparse/
#      │   └── 0/
#      │       ├── cameras.bin
#      │       ├── images.bin
#      │       └── points3D.bin
#      └── images/              ← symlink or copy of your frames
#
# =============================================================================
set -euo pipefail

# ─────────────────────────── Default Paths ────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

IMAGES_DIR="${PROJECT_ROOT}/data/images"
COLMAP_DB="${PROJECT_ROOT}/data/colmap/database.db"
SPARSE_DIR="${PROJECT_ROOT}/data/colmap_output/sparse"
DENSE_DIR="${PROJECT_ROOT}/data/colmap_output/dense"
COLMAP_LOG="${PROJECT_ROOT}/data/colmap/colmap.log"

# ──────────────────────────── Parse Arguments ─────────────────────────────────
while [[ $# -gt 0 ]]; do
  case "$1" in
    --images)   IMAGES_DIR="$2";  shift 2 ;;
    --output)
      SPARSE_DIR="$2/sparse"
      DENSE_DIR="$2/dense"
      COLMAP_DB="$(dirname "$2")/colmap/database.db"
      shift 2 ;;
    --help|-h)
      grep '^#' "$0" | sed 's/^# \?//'
      exit 0 ;;
    *)
      echo "Unknown argument: $1"
      exit 1 ;;
  esac
done

# ─────────────────────────── Sanity Checks ────────────────────────────────────
if ! command -v colmap &>/dev/null; then
  echo "❌  COLMAP not found in PATH."
  echo "    Ubuntu:  sudo apt install colmap"
  echo "    macOS:   brew install colmap"
  echo "    Build:   https://colmap.github.io/install.html"
  exit 1
fi

if [[ ! -d "$IMAGES_DIR" ]] || [[ -z "$(ls -A "$IMAGES_DIR" 2>/dev/null)" ]]; then
  echo "❌  Images directory is empty or doesn't exist: $IMAGES_DIR"
  echo "    Run:  python src/preprocess/extract_frames.py --bag <file> --output $IMAGES_DIR"
  exit 1
fi

IMG_COUNT=$(ls "$IMAGES_DIR"/*.{jpg,jpeg,png} 2>/dev/null | wc -l)
echo "🔍  Found $IMG_COUNT images in $IMAGES_DIR"

if (( IMG_COUNT < 30 )); then
  echo "⚠️   WARNING: Only $IMG_COUNT images found. COLMAP needs ≥ 30 overlapping"
  echo "    images for reliable reconstruction. Consider re-extracting with --every-n 1"
fi

# ──────────────────────────── Setup Directories ───────────────────────────────
mkdir -p "$(dirname "$COLMAP_DB")" "$SPARSE_DIR" "$DENSE_DIR"
COLMAP_LOG_DIR="$(dirname "$COLMAP_LOG")"
mkdir -p "$COLMAP_LOG_DIR"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  COLMAP Reconstruction Pipeline"
echo "  Images  : $IMAGES_DIR  ($IMG_COUNT frames)"
echo "  Database: $COLMAP_DB"
echo "  Sparse  : $SPARSE_DIR"
echo "  Log     : $COLMAP_LOG"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ─────────────────────── Step 1: Feature Extraction ───────────────────────────
echo "▶  [1/3] Feature extraction (SIFT) ..."

# NOTE: Must use PINHOLE camera model for 3D Gaussian Splatting compatibility
# 3DGS only supports PINHOLE or SIMPLE_PINHOLE (undistorted cameras)
colmap feature_extractor \
  --database_path "$COLMAP_DB" \
  --image_path    "$IMAGES_DIR" \
  --ImageReader.single_camera 1 \
  --ImageReader.camera_model PINHOLE \
  --SiftExtraction.use_gpu 1 \
  --SiftExtraction.max_image_size 3200 \
  --SiftExtraction.max_num_features 8192 \
  2>&1 | tee -a "$COLMAP_LOG"

echo "  ✓ Feature extraction done"
echo ""

# ─────────────────────── Step 2: Feature Matching ─────────────────────────────
# Sequential matcher is optimal for video sequences (D455 footage)
echo "▶  [2/3] Sequential feature matching ..."
colmap sequential_matcher \
  --database_path "$COLMAP_DB" \
  --SequentialMatching.overlap 20 \
  --SequentialMatching.quadratic_overlap 1 \
  --SiftMatching.use_gpu 1 \
  2>&1 | tee -a "$COLMAP_LOG"

echo "  ✓ Feature matching done"
echo ""

# ─────────────────────── Step 3: Sparse Reconstruction ────────────────────────
echo "▶  [3/3] Sparse reconstruction (bundle adjustment) ..."
colmap mapper \
  --database_path   "$COLMAP_DB" \
  --image_path      "$IMAGES_DIR" \
  --output_path     "$SPARSE_DIR" \
  --Mapper.num_threads -1 \
  --Mapper.init_min_tri_angle 4 \
  --Mapper.multiple_models 0 \
  2>&1 | tee -a "$COLMAP_LOG"

echo "  ✓ Sparse reconstruction done"
echo ""

# ─────────────────────── Verify Output ───────────────────────────────────────
SPARSE_0="$SPARSE_DIR/0"
if [[ ! -d "$SPARSE_0" ]]; then
  echo "❌  Reconstruction failed — no sparse/0 directory found."
  echo "    Check the log: $COLMAP_LOG"
  echo ""
  echo "  Troubleshooting tips:"
  echo "  1. If COLMAP fails with 'not enough inliers', try exhaustive_matcher instead:"
  echo "       colmap exhaustive_matcher --database_path $COLMAP_DB"
  echo "  2. If the scene has featureless walls, consider using depth-aided SLAM first:"
  echo "       See docs/slam_fallback.md"
  echo "  3. Increase --SiftExtraction.max_num_features to 16384"
  exit 1
fi

# Count registered cameras
N_CAMERAS=$(colmap model_analyzer --path "$SPARSE_0" 2>/dev/null | grep "Cameras:" | awk '{print $2}' || echo "?")
N_POINTS=$(colmap model_analyzer --path "$SPARSE_0" 2>/dev/null | grep "Points:" | awk '{print $2}' || echo "?")

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅  COLMAP reconstruction complete"
echo "    Registered cameras : $N_CAMERAS"
echo "    3D points          : $N_POINTS"
echo "    Output             : $SPARSE_0"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Next step: Run 3D Gaussian Splatting training"
echo "  ./scripts/train_gaussian.sh --scene $PROJECT_ROOT/data"
