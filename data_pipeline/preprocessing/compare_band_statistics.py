
import scipy.io as sio
import numpy as np

cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

# Select labelled pixels
pixels = cube[gt > 0]

# Band 273: Python index 272
target = pixels[:, 272]

print("========== BAND 273 CORRELATION ==========")

for band_number in [269, 270, 271, 274]:

    neighbor = pixels[:, band_number - 1]

    correlation = np.corrcoef(target, neighbor)[0, 1]

    print(
        f"Band 273 vs Band {band_number}: "
        f"Correlation = {correlation:.4f}"
    )

print("\n========== BAND 273 DISTRIBUTION ==========")

for band_number in [272, 273, 274]:

    values = pixels[:, band_number - 1]

    print(f"\nBand {band_number}")
    print("25th percentile:", np.percentile(values, 25))
    print("50th percentile:", np.percentile(values, 50))
    print("75th percentile:", np.percentile(values, 75))

print("\nAnalysis completed!")
