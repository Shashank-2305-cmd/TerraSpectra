import torch
import torch.nn as nn

from ml_model.models.cnn_3d import CNN3D
from ml_model.models.vision_transformer import VisionTransformer


class HybridModel(nn.Module):
    def __init__(self):
        super().__init__()

        self.cnn = CNN3D()
        self.vit = VisionTransformer()

        self.regressor = nn.Sequential(
            nn.Linear(96, 64),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )

    def forward(self, x):
        cnn_features = self.cnn.forward_features(x)
        vit_features = self.vit.forward_features(x)

        combined = torch.cat((cnn_features, vit_features), dim=1)

        return self.regressor(combined).squeeze(-1) * 100
