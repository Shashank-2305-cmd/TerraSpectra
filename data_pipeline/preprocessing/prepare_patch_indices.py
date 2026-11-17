
import os
import json
import numpy as np


# =====================================================
# 1. CONFIGURATION
# =====================================================

GT_PATH = "data/processed/ground_truth.npy"

TRAIN_MASK_PATH = "data/processed/splits/train_mask.npy"
VAL_MASK_PATH = "data/processed/splits/val_mask.npy"
TEST_MASK_PATH = "data/processed/splits/test_mask.npy"

NORMALIZED_PATH = "data/processed/pca/normalized_cube.npy"
PCA100_PATH = "data/processed/pca/pca_100.npy"
PCA50_PATH = "data/processed/pca/pca_50.npy"
PCA30_PATH = "data/processed/pca/pca_30.npy"

OUTPUT_DIR = "data/processed/patches"

PATCH_SIZE = 11
HALF_PATCH = PATCH_SIZE // 2

os.makedirs(OUTPUT_DIR, exist_ok=True)


# =====================================================
# 2. LOAD LABELS AND MASKS
# =====================================================

print("\nLoading ground truth and split masks...")

gt = np.load(GT_PATH)

train_mask = np.load(TRAIN_MASK_PATH)
val_mask = np.load(VAL_MASK_PATH)
test_mask = np.load(TEST_MASK_PATH)

H, W = gt.shape

print("Ground truth shape:", gt.shape)


# =====================================================
# 3. VALIDATE MASKS
# =====================================================

assert train_mask.shape == gt.shape
assert val_mask.shape == gt.shape
assert test_mask.shape == gt.shape

assert not np.any(train_mask & val_mask)
assert not np.any(train_mask & test_mask)
assert not np.any(val_mask & test_mask)

assert np.all(gt[train_mask] > 0)
assert np.all(gt[val_mask] > 0)
assert np.all(gt[test_mask] > 0)

print("Split masks validated successfully!")


# =====================================================
# 4. EXTRACT PIXEL COORDINATES
# =====================================================

print("\nExtracting pixel coordinates...")

train_coords = np.argwhere(train_mask)
val_coords = np.argwhere(val_mask)
test_coords = np.argwhere(test_mask)

print("Training coordinates:", train_coords.shape)
print("Validation coordinates:", val_coords.shape)
print("Testing coordinates:", test_coords.shape)


# =====================================================
# 5. EXTRACT CENTER PIXEL LABELS
# =====================================================

train_labels_original = gt[train_mask]
val_labels_original = gt[val_mask]
test_labels_original = gt[test_mask]

# Original classes are 1 to 16.
# PyTorch CrossEntropyLoss expects 0 to 15.

train_labels = train_labels_original.astype(np.int64) - 1
val_labels = val_labels_original.astype(np.int64) - 1
test_labels = test_labels_original.astype(np.int64) - 1

assert len(train_coords) == len(train_labels)
assert len(val_coords) == len(val_labels)
assert len(test_coords) == len(test_labels)

print("Labels extracted successfully!")


# =====================================================
# 6. CHECK PATCH BOUNDARIES
# =====================================================

def check_coordinates(coords, name):

    if len(coords) == 0:
        raise ValueError(f"{name} is empty!")

    rows = coords[:, 0]
    cols = coords[:, 1]

    valid = (
        (rows >= HALF_PATCH)
        & (rows < H - HALF_PATCH)
        & (cols >= HALF_PATCH)
        & (cols < W - HALF_PATCH)
    )

    if not np.all(valid):
        raise ValueError(
            f"{name} contains coordinates too close to image edges."
        )

    print(f"{name}: all patch coordinates are within image bounds.")


check_coordinates(train_coords, "Training")
check_coordinates(val_coords, "Validation")
check_coordinates(test_coords, "Testing")


# =====================================================
# 7. LOAD CUBES USING MEMORY MAPPING
# =====================================================

print("\nChecking available data cubes...")

cube_paths = {
    "normalized_274": NORMALIZED_PATH,
    "pca_100": PCA100_PATH,
    "pca_50": PCA50_PATH,
    "pca_30": PCA30_PATH
}

expected_bands = {
    "normalized_274": 274,
    "pca_100": 100,
    "pca_50": 50,
    "pca_30": 30
}

for name, path in cube_paths.items():

    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Missing cube: {path}"
        )

    cube = np.load(path, mmap_mode="r")

    assert cube.shape[:2] == (H, W)
    assert cube.shape[2] == expected_bands[name]

    print(name, "shape:", cube.shape)

    del cube


# =====================================================
# 8. VERIFY PATCH EXTRACTION
# =====================================================

print("\nTesting sample patch extraction...")

cube = np.load(NORMALIZED_PATH, mmap_mode="r")

for name, coords in [
    ("TRAIN", train_coords),
    ("VALIDATION", val_coords),
    ("TEST", test_coords)
]:

    row, col = coords[0]

    patch = cube[
        row - HALF_PATCH : row + HALF_PATCH + 1,
        col - HALF_PATCH : col + HALF_PATCH + 1,
        :
    ]

    # Convert (11, 11, 274) to (1, 274, 11, 11)
    patch = np.transpose(patch, (2, 0, 1))
    patch = np.expand_dims(patch, axis=0)

    assert patch.shape == (1, 274, 11, 11)

    print(
        name,
        "sample patch shape:",
        patch.shape
    )

    print("Center pixel label:", int(gt[row, col]))


del cube


# =====================================================
# 9. SAVE COORDINATES AND LABELS
# =====================================================

print("\nSaving patch indices and labels...")

np.savez_compressed(
    os.path.join(OUTPUT_DIR, "patch_indices.npz"),

    train_coords=train_coords.astype(np.int16),
    val_coords=val_coords.astype(np.int16),
    test_coords=test_coords.astype(np.int16),

    train_labels=train_labels,
    val_labels=val_labels,
    test_labels=test_labels,

    train_labels_original=train_labels_original,
    val_labels_original=val_labels_original,
    test_labels_original=test_labels_original
)


# =====================================================
# 10. SAVE LABEL MAPPING
# =====================================================

label_mapping = {
    str(int(cls)): int(cls - 1)
    for cls in np.unique(gt)
    if cls != 0
}

with open(
    os.path.join(OUTPUT_DIR, "label_mapping.json"),
    "w"
) as f:

    json.dump(label_mapping, f, indent=4)


# =====================================================
# 11. SAVE DATASET METADATA
# =====================================================

metadata = {
    "dataset": "WHU-Hi-HanChuan",
    "image_height": H,
    "image_width": W,
    "original_bands": 274,
    "patch_size": PATCH_SIZE,
    "number_of_classes": len(label_mapping),

    "class_mapping": label_mapping,

    "input_shapes": {
        "original": [1, 274, 11, 11],
        "pca_100": [1, 100, 11, 11],
        "pca_50": [1, 50, 11, 11],
        "pca_30": [1, 30, 11, 11]
    },

    "samples": {
        "train": len(train_coords),
        "validation": len(val_coords),
        "test": len(test_coords)
    },

    "label_encoding": "Original labels 1-16 mapped to 0-15"
}

with open(
    os.path.join(OUTPUT_DIR, "dataset_metadata.json"),
    "w"
) as f:

    json.dump(metadata, f, indent=4)


# =====================================================
# 12. FINAL SUMMARY
# =====================================================

print("\n======================================")
print("PATCH DATASET PREPARATION COMPLETED")
print("======================================")

print("Training samples:", len(train_coords))
print("Validation samples:", len(val_coords))
print("Testing samples:", len(test_coords))

print("\nPatch size:", PATCH_SIZE, "x", PATCH_SIZE)

print("\nModel input shapes:")

print("Original: (N, 1, 274, 11, 11)")
print("PCA 100:  (N, 1, 100, 11, 11)")
print("PCA 50:   (N, 1, 50, 11, 11)")
print("PCA 30:   (N, 1, 30, 11, 11)")

print("\nSaved files inside:", OUTPUT_DIR)
