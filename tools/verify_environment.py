#!/usr/bin/env python3
"""
RealSense + 3DGS Environment Verification Script
==============================================

This script verifies that the development environment is properly configured
for the RealSense D455 + 3D Gaussian Splatting pipeline.

Usage:
    python tools/verify_environment.py

The script will check:
1. Conda environment
2. Python packages
3. CUDA and PyTorch
4. CUDA extensions (diff-gaussian-rasterization, simple-knn)
5. D455 camera detection
6. COLMAP installation
7. Project structure
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

# Set LD_LIBRARY_PATH FIRST before any imports
conda_prefix = os.environ.get("CONDA_PREFIX", "")
if conda_prefix:
    torch_lib = f"{conda_prefix}/lib/python3.10/site-packages/torch/lib"
    os.environ["LD_LIBRARY_PATH"] = torch_lib + ":" + os.environ.get("LD_LIBRARY_PATH", "")

# Now import torch (after LD_LIBRARY_PATH is set)
try:
    import torch
except ImportError:
    pass  # Will be handled by checks

# Colors for output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"
BOLD = "\033[1m"


def print_header(text):
    print(f"\n{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}{text}{RESET}")
    print(f"{BOLD}{'='*60}{RESET}\n")


def print_check(name, status, details=""):
    icon = f"{GREEN}✓{RESET}" if status else f"{RED}✗{RESET}"
    print(f"  {icon} {name}")
    if details:
        print(f"      {details}")


def run_command(cmd, capture=True):
    """Run a shell command and return output."""
    try:
        if capture:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=30
            )
            return result.returncode, result.stdout.strip(), result.stderr.strip()
        else:
            result = subprocess.run(cmd, shell=True, timeout=30)
            return result.returncode, "", ""
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)


def check_conda_env():
    """Check if conda environment exists and is activated."""
    print_header("1. Conda Environment")
    
    # Check if realsense-gs environment exists
    code, out, _ = run_command("conda env list")
    env_exists = "realsense-gs" in out
    
    # Check if currently in the environment (multiple ways to detect)
    current_env = os.environ.get("CONDA_DEFAULT_ENV", "")
    conda_prefix = os.environ.get("CONDA_PREFIX", "")
    
    # Check by CONDA_PREFIX path
    in_correct_env = "realsense-gs" in conda_prefix if conda_prefix else False
    
    # Also check if the Python being used is in the environment
    # (this works when running with full path like /home/qstdc/anaconda3/envs/realsense-gs/bin/python)
    python_path = os.environ.get("PATH", "")
    in_correct_env = in_correct_env or ("realsense-gs" in python_path)
    
    # Check sys.executable to see if we're using the env's Python
    import sys
    in_correct_env = in_correct_env or ("realsense-gs" in sys.executable)
    
    print_check(
        "Environment 'realsense-gs' exists",
        env_exists,
        "Run: conda create -n realsense-gs python=3.10 -y" if not env_exists else ""
    )
    print_check(
        "Currently using realsense-gs Python",
        in_correct_env,
        "Run: conda activate realsense-gs" if not in_correct_env else ""
    )
    
    return env_exists and in_correct_env


def check_python_packages():
    """Check required Python packages."""
    print_header("2. Python Packages")
    
    packages = [
        ("pyrealsense2", "RealSense SDK"),
        ("cv2", "OpenCV"),
        ("numpy", "NumPy"),
        ("torch", "PyTorch"),
        ("tqdm", "tqdm"),
        ("PIL", "Pillow"),
    ]
    
    all_ok = True
    for pkg, name in packages:
        try:
            __import__(pkg)
            print_check(f"{name} ({pkg})", True)
        except ImportError:
            print_check(f"{name} ({pkg})", False, f"Run: pip install {pkg}")
            all_ok = False
    
    return all_ok


def check_cuda():
    """Check CUDA and PyTorch CUDA availability."""
    print_header("3. CUDA & PyTorch")
    
    try:
        import torch
        cuda_ok = torch.cuda.is_available()
        print_check(
            "PyTorch with CUDA",
            cuda_ok,
            f"PyTorch: {torch.__version__}, CUDA: {torch.version.cuda}" if cuda_ok else "Run: pip install torch torchvision --extra-index-url https://download.pytorch.org/whl/cu124"
        )
        
        # Check GPU
        if cuda_ok:
            gpu_count = torch.cuda.device_count()
            print_check(
                f"GPU detected ({gpu_count})",
                gpu_count > 0,
                f"GPU: {torch.cuda.get_device_name(0)}" if gpu_count > 0 else "No GPU found"
            )
        
        return cuda_ok
    except ImportError:
        print_check("PyTorch", False, "Run: pip install torch torchvision --extra-index-url https://download.pytorch.org/whl/cu124")
        return False


def check_cuda_extensions():
    """Check CUDA extensions for 3DGS."""
    print_header("4. CUDA Extensions (3DGS)")
    
    # Hardcode the known conda environment path
    env_path = "/home/qstdc/anaconda3/envs/realsense-gs"
    torch_lib = f"{env_path}/lib/python3.10/site-packages/torch/lib"
    python_path = f"{env_path}/bin/python"
    
    print(f"  {YELLOW}Using torch lib:{RESET} {torch_lib}")
    
    # Create environment with LD_LIBRARY_PATH
    test_env = os.environ.copy()
    test_env["LD_LIBRARY_PATH"] = torch_lib + ":" + test_env.get("LD_LIBRARY_PATH", "")
    
    # Test script that sets LD_LIBRARY_PATH before importing
    test_script = f'''
import os
torch_lib = "{torch_lib}"
os.environ["LD_LIBRARY_PATH"] = torch_lib + ":" + os.environ.get("LD_LIBRARY_PATH", "")
try:
    from diff_gaussian_rasterization import GaussianRasterizer
    from simple_knn import _C
    print("OK")
except Exception as e:
    print(f"FAIL: {{e}}")
'''
    
    extensions = [
        ("diff_gaussian_rasterization", "GaussianRasterizer"),
        ("simple_knn", "_C"),
    ]
    
    all_ok = True
    for module_name, class_name in extensions:
        try:
            # Use explicit environment in subprocess
            result = subprocess.run(
                [python_path, "-c", test_script],
                capture_output=True,
                text=True,
                timeout=30,
                env=test_env
            )
            output = result.stdout.strip()
            
            if output == "OK" or "GaussianRasterizer" in output:
                print_check(f"{module_name}", True)
            else:
                print_check(
                    f"{module_name}",
                    False,
                    f"Run: cd tools/gaussian-splatting/submodules/{module_name} && pip install . --no-build-isolation"
                )
                all_ok = False
        except Exception as e:
            print_check(
                f"{module_name}",
                False,
                f"Error: {str(e)[:50]}"
            )
            all_ok = False
    
    print(f"\n  {YELLOW}Note:{RESET} If extensions fail, ensure LD_LIBRARY_PATH is set:")
    print(f"      export LD_LIBRARY_PATH={torch_lib}:$LD_LIBRARY_PATH")
    
    return all_ok


def check_d455():
    """Check D455 camera detection."""
    print_header("5. RealSense D455")
    
    try:
        import pyrealsense2 as rs
        ctx = rs.context()
        devices = ctx.query_devices()
        
        if len(devices) == 0:
            print_check("D455 camera detected", False, "Connect D455 camera via USB")
            return False
        
        for dev in devices:
            name = dev.get_info(rs.camera_info.name)
            print_check(f"Camera: {name}", True)
            
            # Try to get sensors
            try:
                sensors = dev.query_sensors()
                print(f"      {len(sensors)} sensor(s) found")
            except:
                pass
        
        return True
    except ImportError:
        print_check("pyrealsense2", False, "Run: pip install pyrealsense2")
        return False
    except Exception as e:
        print_check("D455 detection", False, f"Error: {str(e)[:60]}")
        return False


def check_colmap():
    """Check COLMAP installation."""
    print_header("6. COLMAP")
    
    colmap_path = shutil.which("colmap")
    if colmap_path:
        code, out, _ = run_command("colmap help 2>&1 | head -1")
        version = "COLMAP"
        if "COLMAP" in out:
            version = out.split("COLMAP")[1].split(",")[0].strip()
        print_check(f"COLMAP installed", True, f"Version: {version}")
        return True
    else:
        print_check(
            "COLMAP installed",
            False,
            "Run: sudo apt install colmap"
        )
        return False


def check_project_structure():
    """Check project directory structure."""
    print_header("7. Project Structure")
    
    project_root = Path("/home/qstdc/Royin_Project/realsense")
    
    required_dirs = [
        ("src/capture", "Capture scripts"),
        ("src/preprocess", "Preprocessing scripts"),
        ("scripts", "Shell scripts"),
        ("tools/gaussian-splatting", "3DGS repository"),
        ("data/images", "Image directory"),
        ("data/raw_bags", "Bag files directory"),
    ]
    
    all_ok = True
    for dir_path, name in required_dirs:
        full_path = project_root / dir_path
        exists = full_path.exists()
        print_check(f"{name} ({dir_path})", exists)
        if not exists:
            all_ok = False
    
    return all_ok


def check_data_ready():
    """Check if data is ready for training."""
    print_header("8. Data Readiness")
    
    project_root = Path("/home/qstdc/Royin_Project/realsense")
    data_dir = project_root / "data"
    
    # Check images
    images_dir = data_dir / "images"
    if images_dir.exists():
        image_count = len(list(images_dir.glob("*.jpg"))) + len(list(images_dir.glob("*.png")))
        images_ok = image_count >= 10
        print_check(
            f"Images extracted ({image_count})",
            images_ok,
            "Run: python src/preprocess/extract_frames.py --bag data/raw_bags/xxx.bag --output data/images" if not images_ok else ""
        )
    else:
        print_check("Images extracted", False, "No images directory found")
        images_ok = False
    
    # Check COLMAP output
    sparse_dir = data_dir / "sparse" / "0"
    if sparse_dir.exists():
        files = list(sparse_dir.glob("*.bin"))
        colmap_ok = len(files) >= 3
        print_check(
            "COLMAP sparse reconstruction",
            colmap_ok,
            "Run: colmap feature_extractor && colmap mapper" if not colmap_ok else ""
        )
    else:
        print_check(
            "COLMAP sparse reconstruction",
            False,
            "Run: ./scripts/run_colmap.sh"
        )
        colmap_ok = False
    
    return images_ok and colmap_ok


def fix_imu_permissions():
    """Try to fix IMU permissions."""
    print_header("Fixing IMU Permissions")
    
    script_path = Path("/home/qstdc/anaconda3/envs/realsense-gs/etc/conda/activate.d/fix_realsense_imu.sh")
    if script_path.exists():
        print_check(
            "IMU fix script in conda activate.d",
            True,
            "Script will run automatically on conda activate"
        )
        
        # Try to run it now
        print("\n  Attempting to fix IMU permissions now...")
        code, out, err = run_command(f"bash {script_path}")
        if code == 0:
            print_check("IMU permissions fixed", True)
            return True
        else:
            print_check("IMU permissions fix attempted", False, "May need sudo: chmod -R 777 /sys/bus/iio/devices/")
            return False
    else:
        print_check(
            "IMU fix script in conda activate.d",
            False,
            "Reinstall: Create the script in conda env"
        )
        return False


def main():
    print(f"\n{BOLD}{BLUE}RealSense + 3DGS Environment Verification{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")
    
    results = []
    
    # Run all checks
    results.append(("Conda Environment", check_conda_env()))
    results.append(("Python Packages", check_python_packages()))
    results.append(("CUDA & PyTorch", check_cuda()))
    results.append(("CUDA Extensions", check_cuda_extensions()))
    results.append(("RealSense D455", check_d455()))
    results.append(("COLMAP", check_colmap()))
    results.append(("Project Structure", check_project_structure()))
    results.append(("Data Ready", check_data_ready()))
    
    # Try to fix IMU if D455 check failed
    if not results[4][1]:  # D455 check failed
        fix_imu_permissions()
    
    # Summary
    print_header("Summary")
    
    passed = sum(1 for _, status in results if status)
    total = len(results)
    
    for name, status in results:
        icon = f"{GREEN}✓{RESET}" if status else f"{RED}✗{RESET}"
        print(f"  {icon} {name}")
    
    print(f"\n{BOLD}Result: {passed}/{total} checks passed{RESET}\n")
    
    if passed == total:
        print(f"{GREEN}{BOLD}✓ Environment is ready! You can now:{RESET}")
        print(f"    1. python src/capture/bag_recorder.py --output data/raw/test.bag --duration 120")
        print(f"    2. python src/preprocess/extract_frames.py --bag data/raw/test.bag --output data/images")
        print(f"    3. ./scripts/run_colmap.sh")
        print(f"    4. ./scripts/train_gaussian.sh --scene data")
    else:
        print(f"{YELLOW}{BOLD}⚠ Some checks failed. Please fix the issues above.{RESET}")
        
        # Specific guidance
        if not results[4][1]:  # D455 failed
            print(f"\n{YELLOW}For D455 issues:{RESET}")
            print(f"    1. Connect D455 via USB")
            print(f"    2. Reconnect D455 (unplug and plug)")
            print(f"    3. Run: bash {os.environ.get('CONDA_PREFIX', '')}/etc/conda/activate.d/fix_realsense_imu.sh")
        
        if not results[3][1]:  # CUDA extensions failed
            print(f"\n{YELLOW}For CUDA extension issues:{RESET}")
            print(f"    1. export LD_LIBRARY_PATH=$CONDA_PREFIX/lib/python3.10/site-packages/torch/lib:$LD_LIBRARY_PATH")
            print(f"    2. Rebuild: cd tools/gaussian-splatting/submodules/diff-gaussian-rasterization && pip install . --no-build-isolation")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
