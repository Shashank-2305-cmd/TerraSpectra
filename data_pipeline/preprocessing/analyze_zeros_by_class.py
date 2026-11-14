
import scipy.io as sio
import numpy as np

cube_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan.mat\WHU_Hi_HanChuan.mat"
gt_path = r"C:\Users\rajub\Downloads\WHU_Hi_HanChuan_gt.mat"

cube = sio.loadmat(cube_path)["WHU_Hi_HanChuan"]
gt = sio.loadmat(gt_path)["WHU_Hi_HanChuan_gt"]

print("========== ZERO ANALYSIS BY CLASS ==========")

for class_id in np.unique(gt):

    # Ignore background
    if class_id == 0:
        continue

    class_pixels = cube[gt == class_id]

    # Zero percentage across all measurements
    overall_zero = np.mean(class_pixels == 0) * 100

    # Average zero percentage for each pixel
    pixel_zero = np.mean(class_pixels == 0, axis=1) * 100

    # Pixels with more than 20% zero bands
    high_zero_pixels = np.sum(pixel_zero > 20)

    print(f"\nClass {class_id}")
    print("Number of pixels:", len(class_pixels))
    print(f"Overall zero percentage: {overall_zero:.2f}%")
    print(f"Average zeros per pixel: {np.mean(pixel_zero):.2f}%")
    print(f"Pixels with >20% zeros: {high_zero_pixels}")

print("\nClass-wise analysis completed!")
