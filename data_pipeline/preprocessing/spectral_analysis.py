
import scipy.io as sio
import numpy as np
import matplotlib.pyplot as plt

# File paths
cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

print("Loading hyperspectral dataset...")

# Load cube and ground truth
cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

# Select labelled pixels only
mask = gt > 0

# Shape: (number of labelled pixels, 274 bands)
pixels = cube[mask]

print("\n========== SPECTRAL INFORMATION ==========")
print("Selected pixels:", pixels.shape[0])
print("Number of bands:", pixels.shape[1])

# Calculate statistics for every spectral band
band_mean = np.mean(pixels, axis=0)
band_std = np.std(pixels, axis=0)
band_min = np.min(pixels, axis=0)
band_max = np.max(pixels, axis=0)

# Percentage of exact zero values in labelled pixels
zero_percentage = np.mean(pixels == 0, axis=0) * 100

print("\n========== FIRST 10 BANDS ==========")

for i in range(10):
    print(
        f"Band {i + 1}: "
        f"Mean={band_mean[i]:.4f}, "
        f"Std={band_std[i]:.4f}, "
        f"Min={band_min[i]:.4f}, "
        f"Max={band_max[i]:.4f}, "
        f"Zero%={zero_percentage[i]:.2f}"
    )

# Check invalid values
print("\n========== DATA QUALITY ==========")
print("NaN values:", np.isnan(pixels).sum())
print("Infinite values:", np.isinf(pixels).sum())

# Plot band statistics
fig, axes = plt.subplots(3, 1, figsize=(12, 12))

axes[0].plot(band_mean)
axes[0].set_title("Mean Value per Spectral Band")
axes[0].set_xlabel("Band Index")
axes[0].set_ylabel("Mean")

axes[1].plot(band_std)
axes[1].set_title("Standard Deviation per Spectral Band")
axes[1].set_xlabel("Band Index")
axes[1].set_ylabel("Standard Deviation")

axes[2].plot(zero_percentage)
axes[2].set_title("Zero Value Percentage per Spectral Band")
axes[2].set_xlabel("Band Index")
axes[2].set_ylabel("Zero Percentage (%)")

plt.tight_layout()
plt.show()

# Plot a sample pixel's spectral signature
sample_pixel = pixels[len(pixels) // 2]

plt.figure(figsize=(12, 5))
plt.plot(range(1, 275), sample_pixel)
plt.title("Spectral Signature of a Sample Labelled Pixel")
plt.xlabel("Spectral Band")
plt.ylabel("Recorded Value")
plt.grid(True)
plt.tight_layout()
plt.show()

print("\nSpectral analysis completed!")
