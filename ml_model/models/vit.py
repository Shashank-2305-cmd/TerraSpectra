"""
TerraSpectra AI/ML - Vision Transformer (ViT)
Member 2: AI/ML Engineer

Vision Transformer for Hyperspectral Image Patches.
Processes spatial-spectral vectors through Multi-Head Self-Attention (MHSA)
to capture non-local spectral correlations and long-range spatial patterns.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class HyperspectralViT(nn.Module):
    """
    Vision Transformer (ViT) for Hyperspectral Classification.
    Treats each spatial coordinate (x, y) with its spectral signature as a token.
    """

    def __init__(
        self,
        in_bands: int = 30,
        patch_size: int = 11,
        num_classes: int = 16,
        embed_dim: int = 64,
        depth: int = 3,
        num_heads: int = 4,
        mlp_ratio: float = 2.0,
        dropout: float = 0.1
    ):
        super().__init__()
        self.in_bands = in_bands
        self.patch_size = patch_size
        self.num_classes = num_classes
        self.num_tokens = patch_size * patch_size  # e.g., 11 * 11 = 121

        # Spectral projection to embedding dimension
        self.input_projection = nn.Linear(in_bands, embed_dim)

        # Learnable [CLS] token
        self.cls_token = nn.Parameter(torch.zeros(1, 1, embed_dim))

        # Learnable 1D Position Embedding (tokens + 1 CLS token)
        self.pos_embed = nn.Parameter(torch.zeros(1, self.num_tokens + 1, embed_dim))
        self.pos_dropout = nn.Dropout(dropout)

        # Transformer Encoder
        mlp_dim = int(embed_dim * mlp_ratio)
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=num_heads,
            dim_feedforward=mlp_dim,
            dropout=dropout,
            activation="gelu",
            batch_first=True,
            norm_first=True
        )
        self.transformer = nn.TransformerEncoder(
            encoder_layer,
            num_layers=depth,
            enable_nested_tensor=False
        )

        # Classifier Head
        self.norm = nn.LayerNorm(embed_dim)
        self.head = nn.Sequential(
            nn.Linear(embed_dim, embed_dim // 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(embed_dim // 2, num_classes)
        )

        self._init_weights()

    def _init_weights(self):
        nn.init.trunc_normal_(self.pos_embed, std=0.02)
        nn.init.trunc_normal_(self.cls_token, std=0.02)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.trunc_normal_(m.weight, std=0.02)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.LayerNorm):
                nn.init.constant_(m.bias, 0)
                nn.init.constant_(m.weight, 1.0)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        Args:
            x: Tensor of shape (Batch, 1, Bands, H, W) or (Batch, Bands, H, W)
        Returns:
            logits: Tensor of shape (Batch, num_classes)
        """
        if x.dim() == 5:
            # Squeeze channel dim: (B, 1, Bands, H, W) -> (B, Bands, H, W)
            x = x.squeeze(1)

        b, bands, h, w = x.shape

        # Reshape to token sequence: (B, H*W, Bands)
        tokens = x.permute(0, 2, 3, 1).contiguous().view(b, h * w, bands)

        # Project spectral vector to embedding space: (B, num_tokens, embed_dim)
        tokens = self.input_projection(tokens)

        # Expand and prepend [CLS] token: (B, 1, embed_dim)
        cls_tokens = self.cls_token.expand(b, -1, -1)
        tokens = torch.cat((cls_tokens, tokens), dim=1)

        # Add positional embedding
        tokens = self.pos_dropout(tokens + self.pos_embed)

        # Pass through Transformer Encoder
        out = self.transformer(tokens)

        # Extract [CLS] token representation
        cls_rep = self.norm(out[:, 0])

        # Classification logits
        logits = self.head(cls_rep)
        return logits
