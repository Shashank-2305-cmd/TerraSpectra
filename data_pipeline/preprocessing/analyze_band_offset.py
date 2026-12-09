
import scipy.io as sio
import numpy as np
import matplotlib.pyplot as plt

cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

# Select labelled pixels
pixels = cube[gt > 0]

# Extract neighboring bands
band_272 = pixels[:, 271]
band_273 = pixels[:, 272]
band_274 = pixels[:, 273]

print("========== BAND 273 OFFSET ANALYSIS ==========")

# Difference between bands
diff_left = band_273 - band_272
diff_right = band_273 - band_274

for name, diff in [
    ("Band 273 - Band 272", diff_left),
    ("Band 273 - Band 274", diff_right)
]:
    print(f"\n{name}")
    print("Mean difference:", np.mean(diff))
    print("Median difference:", np.median(diff))
    print("Minimum difference:", np.min(diff))
    print("Maximum difference:", np.max(diff))

# Fit a linear relationship with neighboring bands
slope, intercept = np.polyfit(band_272, band_273, 1)

print("\nLinear relationship:")
print("Slope:", slope)
print("Intercept:", intercept)

# Scatter plot
plt.figure(figsize=(8, 6))
plt.scatter(band_272, band_273, s=2, alpha=0.2)
plt.xlabel("Band 272 values")
plt.ylabel("Band 273 values")
plt.title("Band 272 vs Band 273")
plt.grid(True)
plt.tight_layout()
plt.show()

# Difference distribution
plt.figure(figsize=(8, 5))
plt.hist(diff_left, bins=60)
plt.xlabel("Band 273 - Band 272")
plt.ylabel("Pixel count")
plt.title("Distribution of Band 273 Offset")
plt.tight_layout()
plt.show()

print("\nOffset analysis completed!")
