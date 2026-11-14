
import scipy.io as sio
import numpy as np
from pathlib import Path

# Dataset paths
cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

# Load original dataset
print("Loading hyperspectral dataset...")

cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

# Keep original data unchanged
cleaned_cube = cube.astype(np.float32, copy=True)
cleaned_gt = gt.copy()

print("\n========== BEFORE CLEANING ==========")
print("Cube shape:", cleaned_cube.shape)
print("Ground truth shape:", cleaned_gt.shape)
print("Data type:", cleaned_cube.dtype)

# Validate dimensions
assert cleaned_cube.shape[:2] == cleaned_gt.shape, \
    "Cube and ground-truth dimensions do not match!"

# Check invalid values
nan_count = np.isnan(cleaned_cube).sum()
inf_count = np.isinf(cleaned_cube).sum()

print("\n========== DATA QUALITY ==========")
print("NaN values:", nan_count)
print("Infinite values:", inf_count)
print("Zero values:", np.sum(cleaned_cube == 0))

# Do not silently replace missing or invalid measurements
if nan_count > 0 or inf_count > 0:
    raise ValueError(
        "Invalid values detected. Investigate before continuing."
    )

# Preserve all spectral bands and zero measurements
print("\n========== CLEANING DECISION ==========")
print("No NaN or infinite values found.")
print("Zero measurements preserved.")
print("All 274 spectral bands retained.")
print("Ground-truth labels preserved.")

# Save processed data
project_root = Path(__file__).resolve().parents[2]
output_dir = project_root / "data" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)

np.save(output_dir / "cleaned_cube.npy", cleaned_cube)
np.save(output_dir / "ground_truth.npy", cleaned_gt)

print("\nSaved files:")
print(output_dir / "cleaned_cube.npy")
print(output_dir / "ground_truth.npy")

print("\nCleaning completed successfully!")
