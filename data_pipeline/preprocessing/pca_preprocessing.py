
import os
import numpy as np

from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import IncrementalPCA


# =====================================================
# 1. CONFIGURATION
# =====================================================

CUBE_PATH = "data/processed/cleaned_cube.npy"
GT_PATH = "data/processed/ground_truth.npy"

TRAIN_MASK_PATH = "data/processed/splits/train_mask.npy"
VAL_MASK_PATH = "data/processed/splits/val_mask.npy"
TEST_MASK_PATH = "data/processed/splits/test_mask.npy"

OUTPUT_DIR = "data/processed/pca"

N_COMPONENTS = 100
BATCH_SIZE = 4096
TRANSFORM_BATCH_SIZE = 10000

os.makedirs(OUTPUT_DIR, exist_ok=True)


# =====================================================
# 2. LOAD DATA
# =====================================================

print("\nLoading hyperspectral data...")

cube = np.load(CUBE_PATH, mmap_mode="r")
gt = np.load(GT_PATH)

train_mask = np.load(TRAIN_MASK_PATH)
val_mask = np.load(VAL_MASK_PATH)
test_mask = np.load(TEST_MASK_PATH)

H, W, B = cube.shape

print("Cube shape:", cube.shape)
print("Ground truth shape:", gt.shape)
print("Spectral bands:", B)

assert gt.shape == (H, W)
assert train_mask.shape == (H, W)
assert val_mask.shape == (H, W)
assert test_mask.shape == (H, W)

assert not np.any(train_mask & val_mask)
assert not np.any(train_mask & test_mask)
assert not np.any(val_mask & test_mask)

if B < N_COMPONENTS:
    raise ValueError("Not enough spectral bands for PCA.")

if not np.any(train_mask):
    raise ValueError("Training mask is empty.")


# =====================================================
# 3. PREPARE TRAINING PIXELS
# =====================================================

print("\nExtracting training pixels...")

# Flatten spatial dimensions.
flat_cube = cube.reshape(-1, B)

flat_train_mask = train_mask.ravel()

# Only training pixels are used to fit normalization.
train_pixels = np.asarray(
    flat_cube[flat_train_mask],
    dtype=np.float32
)

print("Training pixels shape:", train_pixels.shape)


# =====================================================
# 4. NORMALIZATION
# =====================================================

print("\nFitting StandardScaler on training pixels...")

scaler = StandardScaler()

scaler.fit(train_pixels)

print("Normalization fitted successfully.")

print("Mean shape:", scaler.mean_.shape)
print("Standard deviation shape:", scaler.scale_.shape)


# =====================================================
# 5. FIT PCA USING TRAINING DATA ONLY
# =====================================================

print("\nFitting Incremental PCA...")

pca = IncrementalPCA(
    n_components=N_COMPONENTS,
    batch_size=BATCH_SIZE
)

rng = np.random.default_rng(42)

# Shuffle training samples before PCA fitting.
# This reduces sensitivity to their spatial ordering.
indices = rng.permutation(len(train_pixels))

n_batches = int(np.ceil(len(indices) / BATCH_SIZE))

batches = np.array_split(indices, n_batches)

for i, batch_indices in enumerate(batches):

    batch = train_pixels[batch_indices]

    normalized_batch = scaler.transform(batch)

    pca.partial_fit(normalized_batch)

    print(
        f"PCA fitting batch {i + 1}/{len(batches)} completed"
    )

print("\nPCA fitting completed!")


# =====================================================
# 6. EXPLAINED VARIANCE
# =====================================================

explained = pca.explained_variance_ratio_

cumulative = np.cumsum(explained)

print("\n========== PCA EXPLAINED VARIANCE ==========")

for n in [30, 50, 100]:

    variance = cumulative[n - 1] * 100

    print(
        f"First {n} components explain "
        f"{variance:.2f}% variance"
    )


# =====================================================
# 7. CREATE OUTPUT ARRAYS
# =====================================================

print("\nCreating output files...")

normalized_path = os.path.join(
    OUTPUT_DIR,
    "normalized_cube.npy"
)

pca100_path = os.path.join(
    OUTPUT_DIR,
    "pca_100.npy"
)

pca50_path = os.path.join(
    OUTPUT_DIR,
    "pca_50.npy"
)

pca30_path = os.path.join(
    OUTPUT_DIR,
    "pca_30.npy"
)

normalized_output = np.lib.format.open_memmap(
    normalized_path,
    mode="w+",
    dtype=np.float32,
    shape=(H, W, B)
)

pca100_output = np.lib.format.open_memmap(
    pca100_path,
    mode="w+",
    dtype=np.float32,
    shape=(H, W, 100)
)

pca50_output = np.lib.format.open_memmap(
    pca50_path,
    mode="w+",
    dtype=np.float32,
    shape=(H, W, 50)
)

pca30_output = np.lib.format.open_memmap(
    pca30_path,
    mode="w+",
    dtype=np.float32,
    shape=(H, W, 30)
)


# =====================================================
# 8. TRANSFORM THE COMPLETE CUBE
# =====================================================

print("\nTransforming complete hyperspectral cube...")

total_pixels = H * W

for start in range(
    0,
    total_pixels,
    TRANSFORM_BATCH_SIZE
):

    end = min(
        start + TRANSFORM_BATCH_SIZE,
        total_pixels
    )

    batch = np.asarray(
        flat_cube[start:end],
        dtype=np.float32
    )

    # Apply training-fitted normalization.
    normalized_batch = scaler.transform(batch)

    # Apply training-fitted PCA.
    pca_batch = pca.transform(normalized_batch)

    # Save normalized original 274-band data.
    normalized_output.reshape(-1, B)[start:end] = (
        normalized_batch
    )

    # Save PCA versions.
    pca100_output.reshape(-1, 100)[start:end] = (
        pca_batch[:, :100]
    )

    pca50_output.reshape(-1, 50)[start:end] = (
        pca_batch[:, :50]
    )

    pca30_output.reshape(-1, 30)[start:end] = (
        pca_batch[:, :30]
    )

    print(
        f"Transformed pixels: {end}/{total_pixels}"
    )


# =====================================================
# 9. SAVE MODEL PARAMETERS
# =====================================================

metadata_path = os.path.join(
    OUTPUT_DIR,
    "pca_metadata.npz"
)

np.savez(
    metadata_path,
    scaler_mean=scaler.mean_,
    scaler_scale=scaler.scale_,
    pca_components=pca.components_,
    pca_mean=pca.mean_,
    explained_variance=pca.explained_variance_,
    explained_variance_ratio=pca.explained_variance_ratio_,
    cumulative_variance=cumulative
)


# =====================================================
# 10. FLUSH OUTPUT FILES
# =====================================================

normalized_output.flush()
pca100_output.flush()
pca50_output.flush()
pca30_output.flush()

print("\n========== FINAL VALIDATION ==========")

print(
    "Normalized cube:",
    normalized_output.shape
)

print(
    "PCA 100:",
    pca100_output.shape
)

print(
    "PCA 50:",
    pca50_output.shape
)

print(
    "PCA 30:",
    pca30_output.shape
)

print("\nPCA preprocessing completed successfully!")

print("\nSaved files inside:", OUTPUT_DIR)
