import torch
import torch.nn as nn


class CNN3D(nn.Module):
    def __init__(self):
        super().__init__()

        self.features = nn.Sequential(
            nn.Conv3d(1, 8, kernel_size=3, stride=(2, 4, 4), padding=1),
            nn.GroupNorm(4, 8),
            nn.GELU(),
            nn.Conv3d(8, 16, kernel_size=3, stride=2, padding=1),
            nn.GroupNorm(4, 16),
            nn.GELU(),
            nn.Conv3d(16, 32, kernel_size=3, stride=2, padding=1),
            nn.GroupNorm(8, 32),
            nn.GELU(),
            nn.AdaptiveAvgPool3d((1, 1, 1))
        )

        self.regressor = nn.Sequential(
            nn.Linear(32, 32),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )

    def forward_features(self, x):
        x = self.features(x)
        return x.flatten(1)

    def forward(self, x):
        features = self.forward_features(x)
        return self.regressor(features).squeeze(-1) * 100
