
import scipy.io as sio
import numpy as np

# Dataset paths
cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"

gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

# Load both files
cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

print("========== SHAPE VALIDATION ==========")

print("Cube shape:", cube.shape)
print("Ground truth shape:", gt.shape)

assert cube.shape[:2] == gt.shape, "Spatial dimensions do not match!"

print("Spatial dimensions match!")

print("\n========== LABEL VALIDATION ==========")

labels, counts = np.unique(gt, return_counts=True)

print("Unique labels:", labels)

for label, count in zip(labels, counts):
    print(f"Label {label}: {count} pixels")

print("\nTotal labelled pixels:", np.count_nonzero(gt))
print("Background pixels (label 0):", np.count_nonzero(gt == 0))

print("\nValidation completed successfully!")
