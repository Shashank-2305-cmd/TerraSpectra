
import scipy.io as sio
import numpy as np
import matplotlib.pyplot as plt

cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

# Only labelled pixels
mask = gt > 0
pixels = cube[mask]

# Percentage of zeros per pixel
zero_per_pixel = np.mean(pixels == 0, axis=1) * 100

# Percentage of zeros per band
zero_per_band = np.mean(pixels == 0, axis=0) * 100

print("========== ZERO VALUE ANALYSIS ==========")

print("Pixels with at least one zero:",
      np.sum(np.any(pixels == 0, axis=1)))

print("Pixels with all bands zero:",
      np.sum(np.all(pixels == 0, axis=1)))

print("Average zero percentage per pixel:",
      np.mean(zero_per_pixel))

print("Pixels with more than 50% zero bands:",
      np.sum(zero_per_pixel > 50))

print("\n========== SPATIAL ZERO ANALYSIS ==========")

# Spatial zero map for Band 274
zero_map = (cube[:, :, 273] == 0) & mask

print("Band 274 zero pixels:", np.sum(zero_map))
print("Band 274 labelled zero percentage:",
      np.mean(cube[:, :, 273][mask] == 0) * 100)

# Visualize
fig, axes = plt.subplots(1, 2, figsize=(12, 6))

axes[0].imshow(zero_map, cmap="gray")
axes[0].set_title("Zero-Value Map: Band 274")
axes[0].axis("off")

axes[1].hist(zero_per_pixel, bins=50)
axes[1].set_title("Zero Percentage per Pixel")
axes[1].set_xlabel("Zero Percentage (%)")
axes[1].set_ylabel("Number of Pixels")

plt.tight_layout()
plt.show()

print("\nZero-value analysis completed!")
