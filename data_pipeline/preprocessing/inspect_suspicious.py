
import scipy.io as sio
import numpy as np
import matplotlib.pyplot as plt

cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

# Select labelled pixels
mask = gt > 0

# Python uses zero-based indexing:
# Band 270 = index 269
# Band 271 = index 270
# Band 272 = index 271
# Band 273 = index 272
# Band 274 = index 273

selected_bands = [269, 270, 271, 272, 273]

print("========== NEIGHBOURING BAND COMPARISON ==========")

for idx in selected_bands:

    values = cube[:, :, idx][mask]

    print(f"\nBand {idx + 1}")
    print("Mean:", np.mean(values))
    print("Median:", np.median(values))
    print("Std:", np.std(values))
    print("Min:", np.min(values))
    print("Max:", np.max(values))
    print("Zero percentage:", np.mean(values == 0) * 100)

# Display spatial band images
fig, axes = plt.subplots(1, 5, figsize=(18, 5))

for ax, idx in zip(axes, selected_bands):

    image = cube[:, :, idx].copy()

    # Display values using percentile limits
    vmin, vmax = np.percentile(image, [2, 98])

    ax.imshow(image, cmap="gray", vmin=vmin, vmax=vmax)
    ax.set_title(f"Band {idx + 1}")
    ax.axis("off")

plt.suptitle("Spatial Comparison of Final Five Spectral Bands")
plt.tight_layout()
plt.show()

# Compare spectral values of one labelled pixel
locations = np.argwhere(mask)
row, col = locations[len(locations) // 2]

spectrum = cube[row, col, :]

plt.figure(figsize=(12, 5))
plt.plot(np.arange(1, 275), spectrum)
plt.axvline(273, color="red", linestyle="--", label="Band 273")
plt.xlabel("Spectral Band")
plt.ylabel("Recorded Value")
plt.title(f"Pixel Spectral Signature at ({row}, {col})")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()

print("\nSuspicious-band inspection completed!")
