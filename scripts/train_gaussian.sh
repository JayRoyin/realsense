#!/usr/bin/env bash
# =============================================================================
#  train_gaussian.sh — 3D Gaussian Splatting Training Launcher
# =============================================================================
#
#  Launches the Inria 3D Gaussian Splatting trainer on a COLMAP-processed scene.
#  Assumes you have already:
#    1. Extracted frames:    python src/preprocess/extract_frames.py
#    2. Run COLMAP:          ./scripts/run_colmap.sh
#
#  Usage:
#    ./scripts/train_gaussian.sh                           # use defaults
#    ./scripts/train_gaussian.sh --scene data             # custom scene root
#    ./scripts/train_gaussian.sh --scene data --iters 30000 --output output/models/hall_v1
#
#  Scene root structure expected:
#    <scene>/
#      images/           ← color frames (from extract_frames.py)
#      sparse/0/         ← COLMAP output (cameras.bin, images.bin, points3D.bin)
#
#  Requirements:
#    git clone https://github.com/graphdeco-inria/gaussian-splatting tools/gaussian-splatting
#    cd tools/gaussian-splatting && pip install -r requirements.txt
#    pip install submodules/diff-gaussian-rasterization submodules/simple-knn
#
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# ─────────────────── Defaults ─────────────────────────────────────────────────
SCENE_DIR="${PROJECT_ROOT}/data"
OUTPUT_DIR="${PROJECT_ROOT}/output/models/$(date +%Y%m%d_%H%M%S)"
GS_REPO="${PROJECT_ROOT}/tools/gaussian-splatting"
ITERATIONS=30000
RESOLUTION=-1       # -1 = auto (use native resolution)
TEST_ITERATIONS="7000 15000 30000"
SAVE_ITERATIONS="7000 15000 30000"
IMAGES_SUBDIR="images"
EXPORT_PLY=true      # Export to PLY for Blender visualization
EXTRA_ARGS=""

# ─────────────────── Parse Arguments ──────────────────────────────────────────
while [[ $# -gt 0 ]]; do
  case "$1" in
    --scene)     SCENE_DIR="$2";    shift 2 ;;
    --output)    OUTPUT_DIR="$2";   shift 2 ;;
    --iters)     ITERATIONS="$2";   shift 2 ;;
    --gs-repo)   GS_REPO="$2";      shift 2 ;;
    --resolution) RESOLUTION="$2"; shift 2 ;;
    --no-export)  EXPORT_PLY=false;  shift ;;
    --help|-h)
      grep '^#' "$0" | sed 's/^# \?//'
      exit 0 ;;
    *)
      EXTRA_ARGS="$EXTRA_ARGS $1"
      shift ;;
  esac
done

# ─────────────────── Validation ───────────────────────────────────────────────
if [[ ! -d "$GS_REPO" ]]; then
  echo "❌  Gaussian Splatting repo not found at: $GS_REPO"
  echo ""
  echo "    Clone it with:"
  echo "      git clone https://github.com/graphdeco-inria/gaussian-splatting \\"
  echo "          --recursive $GS_REPO"
  echo ""
  echo "    Then install Python deps:"
  echo "      cd $GS_REPO"
  echo "      pip install -r requirements.txt"
  echo "      pip install submodules/diff-gaussian-rasterization"
  echo "      pip install submodules/simple-knn"
  exit 1
fi

if [[ ! -d "$SCENE_DIR/sparse/0" ]]; then
  echo "❌  COLMAP sparse output not found: $SCENE_DIR/sparse/0"
  echo "    Run:  ./scripts/run_colmap.sh --images $SCENE_DIR/images --output $SCENE_DIR"
  exit 1
fi

if [[ ! -d "$SCENE_DIR/$IMAGES_SUBDIR" ]]; then
  echo "❌  Images directory not found: $SCENE_DIR/$IMAGES_SUBDIR"
  exit 1
fi

# Check NVIDIA GPU
if ! command -v nvidia-smi &>/dev/null; then
  echo "⚠️   WARNING: nvidia-smi not found — CUDA may be unavailable."
  echo "    3DGS training requires an NVIDIA GPU with CUDA 11.8+."
fi

mkdir -p "$OUTPUT_DIR"

# ─────────────────── Display Configuration ────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  3D Gaussian Splatting — Training"
echo "  Scene     : $SCENE_DIR"
echo "  Output    : $OUTPUT_DIR"
echo "  Iterations: $ITERATIONS"
if [[ "$RESOLUTION" != "-1" ]]; then
  echo "  Resolution: ${RESOLUTION}px (downscale)"
fi
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "  ⏱  Estimated time (RTX 3090 / 30k iters):"
echo "     • Small scene (~100 frames):  ~20 min"
echo "     • Medium scene (~500 frames): ~45 min"
echo "     • Large hall (~1000 frames):  ~90 min"
echo ""

read -r -p "  Press Enter to start training, or Ctrl+C to cancel..."
echo ""

# ─────────────────── Run Training ─────────────────────────────────────────────
START_TIME=$(date +%s)

python "$GS_REPO/train.py" \
  --source_path    "$SCENE_DIR" \
  --model_path     "$OUTPUT_DIR" \
  --images         "$IMAGES_SUBDIR" \
  --iterations     "$ITERATIONS" \
  --resolution     "$RESOLUTION" \
  --test_iterations $TEST_ITERATIONS \
  --save_iterations $SAVE_ITERATIONS \
  --densify_until_iter 15000 \
  --densification_interval 100 \
  --opacity_reset_interval 3000 \
  --lambda_dssim 0.2 \
  $EXTRA_ARGS

END_TIME=$(date +%s)
ELAPSED=$(( END_TIME - START_TIME ))
MINUTES=$(( ELAPSED / 60 ))
SECONDS=$(( ELAPSED % 60 ))

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅  Training complete"
echo "    Duration : ${MINUTES}m ${SECONDS}s"
echo "    Model    : $OUTPUT_DIR/point_cloud/iteration_${ITERATIONS}/point_cloud.ply"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [[ "$EXPORT_PLY" == "true" ]]; then
  echo ""
  echo "▶  Exporting PLY for Blender..."
  PLY_OUTPUT="$OUTPUT_DIR/scene.ply"
  python "${PROJECT_ROOT}/src/export_ply.py" \
    --model_path "$OUTPUT_DIR" \
    --output "$PLY_OUTPUT" \
    --iteration "$ITERATIONS" 2>/dev/null || true
  
  if [[ -f "$PLY_OUTPUT" ]]; then
    echo "    ✓ PLY exported: $PLY_OUTPUT"
    echo ""
    echo "  To view in Blender:"
    echo "    1. Install 3DGS Render addon:"
    echo "       https://github.com/Kiri-Innovation/3dgs-render-blender-addon"
    echo "    2. Blender: File > Import > 3DGS (.ply)"
  else
    echo "    ⚠ PLY export skipped (may need --iteration parameter)"
  fi
fi

echo ""
echo "Viewing options:"
echo "  1. SIBR Viewer (desktop):"
echo "       $GS_REPO/SIBR_viewers/bin/SIBR_gaussianViewer_app \\"
echo "           -m $OUTPUT_DIR"
echo ""
echo "  2. Web viewer (browser-based):"
echo "       See docs/web_deployment.md for Three.js / SuperSplat instructions"
echo ""
echo "  3. Blender (3DGS Render addon):"
echo "       Use the exported PLY file (see docs/blender_integration.md)"
