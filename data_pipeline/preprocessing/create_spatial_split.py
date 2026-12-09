
import os
import numpy as np

from sklearn.model_selection import StratifiedGroupKFold
from scipy.ndimage import binary_erosion


# =========================================================
# 1. CONFIGURATION
# =========================================================

GT_PATH = "data/processed/ground_truth.npy"
OUTPUT_DIR = "data/processed/splits"

TILE_SIZE = 32
PATCH_SIZE = 11
BUFFER = PATCH_SIZE // 2

N_SPLITS = 7
N_TRIALS = 100

RATIOS = [0.70, 0.15, 0.15]

os.makedirs(OUTPUT_DIR, exist_ok=True)


# =========================================================
# 2. LOAD GROUND TRUTH
# =========================================================

gt = np.load(GT_PATH)

H, W = gt.shape

classes = np.unique(gt)
classes = classes[classes != 0]

print("Ground truth shape:", gt.shape)
print("Classes:", classes)


# =========================================================
# 3. CREATE SPATIAL TILES
# =========================================================

tile_map = np.full((H, W), -1, dtype=np.int32)

tile_id = 0

for r in range(0, H, TILE_SIZE):

    for c in range(0, W, TILE_SIZE):

        r_end = min(r + TILE_SIZE, H)
        c_end = min(c + TILE_SIZE, W)

        tile_map[r:r_end, c:c_end] = tile_id

        tile_id += 1

print("Number of spatial tiles:", tile_id)


# =========================================================
# 4. GET LABELLED PIXELS
# =========================================================

labelled_mask = gt > 0

y = gt[labelled_mask]
groups = tile_map[labelled_mask]

active_groups = np.unique(groups)

print("Total labelled pixels:", len(y))
print("Total spatial groups:", len(active_groups))
print("Empty tiles:", tile_id - len(active_groups))


# =========================================================
# 5. SEARCH FOR BEST SPATIAL SPLIT
# =========================================================

best_assignment = None
best_score = float("inf")
best_seed = None

class_totals = np.array([
    np.sum(y == cls) for cls in classes
])

for seed in range(N_TRIALS):

    splitter = StratifiedGroupKFold(
        n_splits=N_SPLITS,
        shuffle=True,
        random_state=seed
    )

    # Only active tiles need a fold assignment.
    fold_assignment = np.full(
        tile_id,
        -1,
        dtype=np.int32
    )

    try:

        for fold, (_, test_indices) in enumerate(
            splitter.split(
                np.zeros((len(y), 1)),
                y,
                groups
            )
        ):

            fold_groups = np.unique(groups[test_indices])

            fold_assignment[fold_groups] = fold

    except ValueError:
        continue

    # Check only tiles containing labelled pixels.
    if np.any(fold_assignment[active_groups] == -1):
        continue

    # Fold 0 = validation
    # Fold 1 = testing
    # Folds 2-6 = training

    train_tiles = np.isin(
        fold_assignment,
        [2, 3, 4, 5, 6]
    )

    val_tiles = fold_assignment == 0
    test_tiles = fold_assignment == 1

    split_tiles = [
        train_tiles,
        val_tiles,
        test_tiles
    ]

    score = 0.0

    for split_idx, selected_tiles in enumerate(split_tiles):

        pixel_mask = selected_tiles[groups]

        split_labels = y[pixel_mask]

        split_counts = np.array([
            np.sum(split_labels == cls)
            for cls in classes
        ])

        # Strongly penalize missing classes.
        missing_classes = np.sum(split_counts == 0)

        score += missing_classes * 10000

        # Compare class proportions with target.
        expected = class_totals * RATIOS[split_idx]

        class_error = np.sum(
            np.abs(split_counts - expected)
            / np.maximum(class_totals, 1)
        )

        score += class_error

        # Compare total pixel proportions.
        actual_ratio = len(split_labels) / len(y)

        score += abs(
            actual_ratio - RATIOS[split_idx]
        ) * 10

    if score < best_score:

        best_score = score
        best_assignment = fold_assignment.copy()
        best_seed = seed


# =========================================================
# 6. CHECK WHETHER A SPLIT WAS FOUND
# =========================================================

if best_assignment is None:

    raise RuntimeError(
        "No valid split found. "
        "Check tile/class distribution or adjust N_SPLITS."
    )

print("\nBest random seed:", best_seed)
print("Best split score:", best_score)


# =========================================================
# 7. CREATE SPATIAL REGIONS
# =========================================================

# Empty tiles stay unassigned.
# This does not matter because they contain no labelled pixels.

train_tile_mask = np.isin(
    best_assignment[tile_map],
    [2, 3, 4, 5, 6]
)

val_tile_mask = best_assignment[tile_map] == 0

test_tile_mask = best_assignment[tile_map] == 1


# Restrict masks to labelled pixels.
train_region = train_tile_mask & labelled_mask
val_region = val_tile_mask & labelled_mask
test_region = test_tile_mask & labelled_mask


# =========================================================
# 8. APPLY SPATIAL BUFFER
# =========================================================

# Erode the union of tiles belonging to each split.
# Same-split neighboring tiles do not create internal
# buffer boundaries.

structure = np.ones(
    (2 * BUFFER + 1, 2 * BUFFER + 1),
    dtype=bool
)

train_safe_region = binary_erosion(
    train_tile_mask,
    structure=structure,
    border_value=0
)

val_safe_region = binary_erosion(
    val_tile_mask,
    structure=structure,
    border_value=0
)

test_safe_region = binary_erosion(
    test_tile_mask,
    structure=structure,
    border_value=0
)

train_mask = train_safe_region & train_region
val_mask = val_safe_region & val_region
test_mask = test_safe_region & test_region


# =========================================================
# 9. CHECK OVERLAP
# =========================================================

assert not np.any(train_mask & val_mask)
assert not np.any(train_mask & test_mask)
assert not np.any(val_mask & test_mask)

print("\nNo overlap between split masks.")


# =========================================================
# 10. PRINT FINAL DISTRIBUTION
# =========================================================

total = (
    np.sum(train_mask)
    + np.sum(val_mask)
    + np.sum(test_mask)
)

if total == 0:
    raise RuntimeError(
        "All samples were removed. Check spatial buffer."
    )

print("\n========== FINAL SPLIT DISTRIBUTION ==========")

for name, mask in [
    ("TRAIN", train_mask),
    ("VALIDATION", val_mask),
    ("TEST", test_mask)
]:

    count = int(np.sum(mask))
    percentage = count / total * 100

    print(f"\n{name}")
    print("Pixels:", count)
    print("Percentage:", round(percentage, 2), "%")

    labels, counts = np.unique(
        gt[mask],
        return_counts=True
    )

    distribution = dict(zip(labels.tolist(), counts.tolist()))

    for cls in classes:

        print(
            f"Class {cls}: "
            f"{distribution.get(int(cls), 0)}"
        )


# =========================================================
# 11. CHECK MISSING CLASSES
# =========================================================

print("\n========== MISSING CLASS CHECK ==========")

for name, mask in [
    ("TRAIN", train_mask),
    ("VALIDATION", val_mask),
    ("TEST", test_mask)
]:

    present = np.unique(gt[mask])
    present = present[present != 0]

    missing = np.setdiff1d(classes, present)

    print(f"{name} missing classes:", missing.tolist())


# =========================================================
# 12. SAVE MASKS
# =========================================================

np.save(
    os.path.join(OUTPUT_DIR, "train_mask.npy"),
    train_mask
)

np.save(
    os.path.join(OUTPUT_DIR, "val_mask.npy"),
    val_mask
)

np.save(
    os.path.join(OUTPUT_DIR, "test_mask.npy"),
    test_mask
)

print("\n======================================")
print("SPATIAL SPLITTING COMPLETED SUCCESSFULLY")
print("======================================")

print("Saved:")
print("1. train_mask.npy")
print("2. val_mask.npy")
print("3. test_mask.npy")
