"""
TerraSpectra AI/ML - Hybrid 3D-CNN + Vision Transformer Architecture
Member 2: AI/ML Engineer

A unified Hybrid Architecture combining:
1. 3D-CNN: Extracts fine-grained, localized spectral-spatial patterns across neighboring bands and spatial pixels.
2. Vision Transformer: Takes the high-level 3D-CNN feature representations, models global context and long-range spectral dependencies.
3. Multi-Head Self-Attention: Learns complex non-linear crop disease signatures.
4. Classification Head: Generates robust class probabilities for disease forecasting.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class Hybrid3DCNNViT(nn.Module):
    """
    State-of-the-art Hybrid 3D-CNN + Vision Transformer for Hyperspectral Imaging.
    """

    def __init__(
        self,
        in_bands: int = 30,
        patch_size: int = 11,
        num_classes: int = 16,
        cnn_channels: int = 16,
        embed_dim: int = 64,
        transformer_depth: int = 3,
        num_heads: int = 4,
        mlp_ratio: float = 2.0,
        dropout: float = 0.2
    ):
        super().__init__()
        self.in_bands = in_bands
        self.patch_size = patch_size
        self.num_classes = num_classes

        # =========================================================
        # 1. 3D-CNN SPATIAL-SPECTRAL FEATURE EXTRACTOR
        # =========================================================
        self.conv3d_1 = nn.Conv3d(
            in_channels=1,
            out_channels=cnn_channels,
            kernel_size=(5, 3, 3),
            padding=(2, 1, 1)
        )
        self.bn3d_1 = nn.BatchNorm3d(cnn_channels)

        self.conv3d_2 = nn.Conv3d(
            in_channels=cnn_channels,
            out_channels=cnn_channels * 2,
            kernel_size=(3, 3, 3),
            padding=(1, 1, 1)
        )
        self.bn3d_2 = nn.BatchNorm3d(cnn_channels * 2)

        # Spectral dimension reduction convolution
        # Reduces spectral depth while preserving spatial dimensions
        self.spectral_compress = nn.Conv3d(
            in_channels=cnn_channels * 2,
            out_channels=32,
            kernel_size=(3, 1, 1),
            stride=(2, 1, 1),
            padding=(1, 0, 0)
        )
        self.bn3d_compress = nn.BatchNorm3d(32)

        # Calculate compressed spectral dimension
        compressed_spectral = (in_bands + 1) // 2
        feature_per_spatial = 32 * compressed_spectral

        # =========================================================
        # 2. TOKEN PROJECTION & TRANSFORMER ENCODER
        # =========================================================
        self.num_tokens = patch_size * patch_size  # e.g. 11 * 11 = 121
        self.token_proj = nn.Linear(feature_per_spatial, embed_dim)

        # Learnable [CLS] token and positional embeddings
        self.cls_token = nn.Parameter(torch.zeros(1, 1, embed_dim))
        self.pos_embed = nn.Parameter(torch.zeros(1, self.num_tokens + 1, embed_dim))
        self.pos_dropout = nn.Dropout(dropout)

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
            num_layers=transformer_depth,
            enable_nested_tensor=False
        )

        # =========================================================
        # 3. CLASSIFICATION HEAD
        # =========================================================
        self.norm = nn.LayerNorm(embed_dim)
        self.classifier = nn.Sequential(
            nn.Linear(embed_dim, embed_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(embed_dim, num_classes)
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
            elif isinstance(m, (nn.BatchNorm3d, nn.LayerNorm)):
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
        if x.dim() == 4:
            x = x.unsqueeze(1)

        b, _, bands, h, w = x.shape

        # Step 1: 3D-CNN local feature extraction
        out = F.gelu(self.bn3d_1(self.conv3d_1(x)))
        out = F.gelu(self.bn3d_2(self.conv3d_2(out)))
        out = F.gelu(self.bn3d_compress(self.spectral_compress(out)))
        # out shape: (Batch, channels=32, compressed_spectral, H, W)

        # Step 2: Reshape to spatial tokens
        # Flatten channels and compressed spectral into feature vector per spatial location
        out = out.permute(0, 3, 4, 1, 2).contiguous()  # (Batch, H, W, 32, compressed_spectral)
        out = out.view(b, h * w, -1)  # (Batch, num_tokens, feature_dim)

        # Step 3: Project to Transformer embedding dimension
        tokens = self.token_proj(out)  # (Batch, num_tokens, embed_dim)

        # Step 4: Prepend [CLS] token and add positional embeddings
        cls_tokens = self.cls_token.expand(b, -1, -1)
        tokens = torch.cat((cls_tokens, tokens), dim=1)
        tokens = self.pos_dropout(tokens + self.pos_embed)

        # Step 5: Transformer Self-Attention blocks
        encoded = self.transformer(tokens)

        # Step 6: Classification using [CLS] token
        cls_rep = self.norm(encoded[:, 0])
        logits = self.classifier(cls_rep)
        return logits
