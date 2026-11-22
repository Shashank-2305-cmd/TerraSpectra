"""
TerraSpectra AI/ML - 3D Convolutional Neural Network (3D-CNN)
Member 2: AI/ML Engineer

A deep 3D-CNN tailored for hyperspectral image cubes:
Input shape: (Batch, 1, Spectral_Bands, Patch_Height, Patch_Width)
Extracts joint spatial-spectral features via 3D convolutions.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class Hyperspectral3DCNN(nn.Module):
    """
    3D Convolutional Neural Network for Hyperspectral Crop Classification.
    """

    def __init__(
        self,
        in_bands: int = 30,
        patch_size: int = 11,
        num_classes: int = 16,
        dropout: float = 0.3
    ):
        super().__init__()
        self.in_bands = in_bands
        self.patch_size = patch_size
        self.num_classes = num_classes

        # Block 1: Joint spectral-spatial feature extraction
        self.conv1 = nn.Conv3d(
            in_channels=1,
            out_channels=16,
            kernel_size=(5, 3, 3),
            padding=(2, 1, 1)
        )
        self.bn1 = nn.BatchNorm3d(16)

        # Block 2: Intermediate spectral-spatial abstraction
        self.conv2 = nn.Conv3d(
            in_channels=16,
            out_channels=32,
            kernel_size=(3, 3, 3),
            padding=(1, 1, 1)
        )
        self.bn2 = nn.BatchNorm3d(32)

        # Block 3: High-level spectral-spatial representation
        self.conv3 = nn.Conv3d(
            in_channels=32,
            out_channels=64,
            kernel_size=(3, 3, 3),
            padding=(1, 1, 1)
        )
        self.bn3 = nn.BatchNorm3d(64)

        # Pooling & Regularization
        self.pool = nn.MaxPool3d(kernel_size=(2, 1, 1), stride=(2, 1, 1))
        self.global_pool = nn.AdaptiveAvgPool3d((1, 2, 2))
        self.dropout = nn.Dropout(dropout)

        # Classifier Head
        self.fc1 = nn.Linear(64 * 1 * 2 * 2, 128)
        self.fc2 = nn.Linear(128, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        Args:
            x: Tensor of shape (Batch, 1, Spectral_Bands, Patch_H, Patch_W)
        Returns:
            logits: Tensor of shape (Batch, num_classes)
        """
        # If input is (Batch, Spectral_Bands, Patch_H, Patch_W), add channel dim
        if x.dim() == 4:
            x = x.unsqueeze(1)

        # Block 1
        x = F.leaky_relu(self.bn1(self.conv1(x)), negative_slope=0.1)

        # Block 2
        x = self.pool(x)
        x = F.leaky_relu(self.bn2(self.conv2(x)), negative_slope=0.1)

        # Block 3
        x = F.leaky_relu(self.bn3(self.conv3(x)), negative_slope=0.1)

        # Adaptive Global Pooling
        x = self.global_pool(x)
        x = torch.flatten(x, 1)

        # Classification Head
        x = self.dropout(F.relu(self.fc1(x)))
        logits = self.fc2(x)
        return logits
