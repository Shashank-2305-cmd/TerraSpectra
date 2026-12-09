
import scipy.io as sio
import numpy as np
import matplotlib.pyplot as plt

cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

# Load both datasets
cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

# Create a false-color composite using three spectral bands
# These are illustrative band selections, not calibrated RGB wavelengths.
rgb = cube[:, :, [200, 120, 40]].copy()

# Normalize each selected band for display only
for i in range(3):
    band = rgb[:, :, i]
    low, high = np.percentile(band, [2, 98])
    rgb[:, :, i] = np.clip((band - low) / (high - low + 1e-8), 0, 1)

# Plot image and labels
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

axes[0].imshow(rgb)
axes[0].set_title("WHU-Hi-HanChuan False-Color Composite")
axes[0].axis("off")

label_image = axes[1].imshow(gt, cmap="nipy_spectral", interpolation="nearest")
axes[1].set_title("Ground-Truth Class Map")
axes[1].axis("off")

plt.colorbar(label_image, ax=axes[1], label="Class Label")
plt.tight_layout()
plt.show()
