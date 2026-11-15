
import numpy as np

# Load cleaned ground truth
gt = np.load("data/processed/ground_truth.npy")

H, W = gt.shape

# Divide image into 8 rows and 4 columns of spatial blocks
grid_rows = 8
grid_cols = 4

row_edges = np.linspace(0, H, grid_rows + 1, dtype=int)
col_edges = np.linspace(0, W, grid_cols + 1, dtype=int)

print("Image shape:", gt.shape)
print("\nSpatial block class distribution:\n")

for r in range(grid_rows):
    for c in range(grid_cols):

        r1, r2 = row_edges[r], row_edges[r + 1]
        c1, c2 = col_edges[c], col_edges[c + 1]

        block = gt[r1:r2, c1:c2]

        labels, counts = np.unique(
            block[block > 0],
            return_counts=True
        )

        print(f"\nBlock ({r}, {c})")
        print("Region:", (r1, r2, c1, c2))
        print("Labelled pixels:", np.sum(block > 0))

        for label, count in zip(labels, counts):
            print(f"  Class {label}: {count}")
