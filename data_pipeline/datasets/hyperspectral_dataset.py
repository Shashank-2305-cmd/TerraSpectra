
import os
import numpy as np
import torch

from torch.utils.data import Dataset, DataLoader


class HyperspectralDataset(Dataset):

    def __init__(
        self,
        cube_path,
        indices_path,
        split="train"
    ):

        # Load hyperspectral cube without loading
        # the complete file into RAM.
        self.cube = np.load(
            cube_path,
            mmap_mode="r"
        )

        # Load coordinates and labels.
        data = np.load(indices_path)

        self.coords = data[f"{split}_coords"]
        self.labels = data[f"{split}_labels"]

        self.patch_size = 11
        self.half_patch = self.patch_size // 2

        print(f"{split} dataset loaded")
        print("Samples:", len(self.coords))
        print("Cube shape:", self.cube.shape)

    def __len__(self):

        return len(self.coords)

    def __getitem__(self, index):

        # Get sample coordinates.
        row, col = self.coords[index]

        # Extract 11x11 spatial patch.
        patch = self.cube[
            row - self.half_patch : row + self.half_patch + 1,
            col - self.half_patch : col + self.half_patch + 1,
            :
        ]

        # Convert from:
        # (11, 11, spectral_bands)
        #
        # To:
        # (spectral_bands, 11, 11)

        patch = np.transpose(
            patch,
            (2, 0, 1)
        )

        # Make a writable, contiguous float32 array.
        patch = np.array(
            patch,
            dtype=np.float32,
            copy=True
        )

        # Add channel dimension:
        # (bands, 11, 11)
        # becomes (1, bands, 11, 11)

        patch = np.expand_dims(
            patch,
            axis=0
        )

        # Convert NumPy to PyTorch tensor.
        patch = torch.from_numpy(patch)

        # Get corresponding class label.
        label = torch.tensor(
            self.labels[index],
            dtype=torch.long
        )

        return patch, label


# =====================================================
# DATASET FACTORY
# =====================================================

def create_dataloaders(
    cube_path,
    indices_path,
    batch_size=32,
    num_workers=0
):

    train_dataset = HyperspectralDataset(
        cube_path,
        indices_path,
        split="train"
    )

    val_dataset = HyperspectralDataset(
        cube_path,
        indices_path,
        split="val"
    )

    test_dataset = HyperspectralDataset(
        cube_path,
        indices_path,
        split="test"
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=torch.cuda.is_available()
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=torch.cuda.is_available()
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=torch.cuda.is_available()
    )

    return train_loader, val_loader, test_loader


# =====================================================
# TEST THE DATASET
# =====================================================

if __name__ == "__main__":

    cube_path = (
        "data/processed/pca/normalized_cube.npy"
    )

    indices_path = (
        "data/processed/patches/patch_indices.npz"
    )

    train_loader, val_loader, test_loader = (
        create_dataloaders(
            cube_path=cube_path,
            indices_path=indices_path,
            batch_size=32,
            num_workers=0
        )
    )

    print("\n========== DATALOADER TEST ==========")

    for patches, labels in train_loader:

        print("Training batch shape:", patches.shape)
        print("Training labels shape:", labels.shape)

        print("First patch shape:", patches[0].shape)
        print("First label:", labels[0].item())

        break

    for patches, labels in val_loader:

        print("Validation batch shape:", patches.shape)
        print("Validation labels shape:", labels.shape)

        break

    for patches, labels in test_loader:

        print("Testing batch shape:", patches.shape)
        print("Testing labels shape:", labels.shape)

        break

    print("\nDataLoader working successfully!")
