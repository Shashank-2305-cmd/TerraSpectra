import torch
import torch.nn as nn


class VisionTransformer(nn.Module):
    def __init__(self, embed_dim=64, num_heads=4, num_layers=2):
        super().__init__()

        self.patch_embedding = nn.Conv3d(
            1,
            embed_dim,
            kernel_size=(25, 32, 32),
            stride=(25, 32, 32)
        )

        self.position_embedding = nn.Parameter(
            torch.zeros(1, 80, embed_dim)
        )

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=num_heads,
            dim_feedforward=128,
            dropout=0.1,
            batch_first=True
        )

        self.transformer = nn.TransformerEncoder(
            encoder_layer,
            num_layers=num_layers
        )

        self.regressor = nn.Sequential(
            nn.LayerNorm(embed_dim),
            nn.Linear(embed_dim, 32),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )

    def forward_features(self, x):
        x = self.patch_embedding(x)
        x = x.flatten(2).transpose(1, 2)
        x = x + self.position_embedding
        x = self.transformer(x)
        return x.mean(dim=1)

    def forward(self, x):
        features = self.forward_features(x)
        return self.regressor(features).squeeze(-1) * 100
