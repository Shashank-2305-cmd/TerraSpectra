
import scipy.io as sio
import numpy as np

cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

# Consider labelled pixels only
pixels = cube[gt > 0]

print("========== BAND QUALITY REPORT ==========")

for i in range(pixels.shape[1]):

    band = pixels[:, i]

    zero_pct = np.mean(band == 0) * 100

    min_val = np.min(band)
    max_val = np.max(band)
    mean_val = np.mean(band)

    p1 = np.percentile(band, 1)
    p50 = np.percentile(band, 50)
    p99 = np.percentile(band, 99)

    # Report potentially suspicious bands
    if zero_pct > 20 or max_val > 10:

        print(f"\nBand: {i + 1}")
        print(f"Zero percentage: {zero_pct:.2f}%")
        print(f"Min: {min_val:.4f}")
        print(f"Max: {max_val:.4f}")
        print(f"Mean: {mean_val:.4f}")
        print(f"1st percentile: {p1:.4f}")
        print(f"Median: {p50:.4f}")
        print(f"99th percentile: {p99:.4f}")

print("\n========== EXTREME VALUE CHECK ==========")

last_band = pixels[:, -1]

print("Last band mean:", np.mean(last_band))
print("Last band median:", np.median(last_band))
print("Last band maximum:", np.max(last_band))
print("Last band 99th percentile:",
      np.percentile(last_band, 99))

print("\nQuality check completed!")
