
import scipy.io as sio
import numpy as np

file_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"

print("Loading hyperspectral cube...")

# Load MAT file
mat_data = sio.loadmat(file_path)

# Extract hyperspectral cube
cube = mat_data["WHU_Hi_HanChuan"]

print("\n========== DATASET INFORMATION ==========")

print("Shape:", cube.shape)
print("Data type:", cube.dtype)
print("Total pixels:", cube.shape[0] * cube.shape[1])
print("Spectral bands:", cube.shape[2])

print("\n========== DATA VALIDATION ==========")

print("Minimum value:", np.min(cube))
print("Maximum value:", np.max(cube))
print("Mean value:", np.mean(cube))

print("NaN values:", np.isnan(cube).sum())
print("Infinite values:", np.isinf(cube).sum())

print("\nValidation completed.")
