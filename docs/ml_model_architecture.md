# TerraSpectra AI/ML – Deep Learning Architecture & Model Documentation

**Module Owner:** Member 2 – AI/ML Engineer  
**Folder:** `ml_model/`  
**Status:** Completed & Integrated

---

## 1. Overview

Member 2 is responsible for the deep learning architectures that detect, classify, and forecast crop diseases from high-dimensional hyperspectral cubes. TerraSpectra provides three modular architectures:

1. **Hyperspectral 3D-CNN (`ml_model/models/cnn3d.py`)**: Models joint spatial and inter-band spectral correlations using 3D convolutions.
2. **Hyperspectral Vision Transformer (`ml_model/models/vit.py`)**: Uses multi-head self-attention mechanisms to learn long-range spectral dependencies and global spatial context.
3. **Hybrid 3D-CNN + ViT (`ml_model/models/hybrid_model.py`)**: Combines 3D convolutions as a local feature extractor with a Transformer encoder for global representation learning.

---

## 2. Model Architectures

### 2.1 Hyperspectral 3D-CNN
```mermaid
flowchart LR
    Input["Input (B, 1, 30, 11, 11)"] --> C1["Conv3d (16, (5,3,3)) + BN + LeakyReLU"]
    C1 --> P1["MaxPool3d (2, 1, 1)"]
    P1 --> C2["Conv3d (32, (3,3,3)) + BN + LeakyReLU"]
    C2 --> C3["Conv3d (64, (3,3,3)) + BN + LeakyReLU"]
    C3 --> Pool["AdaptiveAvgPool3d (1, 2, 2)"]
    Pool --> Flatten["Flatten + Dropout(0.3)"]
    Flatten --> FC1["Dense (128) + ReLU"]
    FC1 --> FC2["Dense (16 Classes)"]
```

### 2.2 Hyperspectral Vision Transformer (ViT)
- Treats each spatial position $(x, y)$ in the $11 \times 11$ patch with its 30 spectral bands as a sequence token ($121$ tokens).
- Linear projection maps spectral dimension (30) to embedding dimension ($D = 64$).
- Learnable `[CLS]` token is prepended; 1D learnable position embeddings are added.
- $L = 3$ Transformer Encoder layers with 4 attention heads each.
- Multi-Layer Perceptron (MLP) classification head attached to `[CLS]`.

### 2.3 Hybrid 3D-CNN + ViT (State-of-the-Art)
The hybrid architecture unites the inductive bias of convolutions with the relational modeling power of self-attention:
1. **Local Spectral-Spatial Extraction:** Two 3D convolutional blocks extract localized joint spatial-spectral features.
2. **Spectral Compression:** A stride-2 3D convolution reduces spectral depth without losing spatial resolution.
3. **Token Projection:** High-dimensional spatial features are projected into Transformer embedding tokens.
4. **Self-Attention Modeling:** Multi-head self-attention layers capture global field context and complex crop stress signatures.
5. **Disease Classification Head:** LayerNorm and linear projection generate class probabilities.

---

## 3. Training & Validation Strategy

- **Data Source:** Processed 30-band PCA hyperspectral cube (`data/processed/pca/pca_30.npy`) with spatial split masks (`data/processed/patches/patch_indices.npz`).
- **Loss Function:** PyTorch `CrossEntropyLoss`.
- **Optimizer:** AdamW with initial learning rate $1\times 10^{-3}$, weight decay $1\times 10^{-4}$.
- **Learning Rate Schedule:** `CosineAnnealingLR` with minimum learning rate $1\times 10^{-5}$.
- **Regularization:** 3D Spatial-Spectral Dropout, Linear Dropout, and gradient clipping ($\|\mathbf{g}\|_2 \le 1.0$).
- **Early Stopping:** Checkpointing best validation loss and validation accuracy.

---

## 4. Evaluation Metrics

Evaluations on the independent test set calculate:
- **Overall Accuracy (OA):** Percentage of correctly classified crop pixels across all categories.
- **Average Accuracy (AA):** Mean class-wise accuracy, penalizing poor performance on minority crop classes.
- **Cohen's Kappa ($\kappa$):** Statistical agreement accounting for chance agreement.
- **Per-Class Metrics:** Precision, Recall, and F1-score for all 16 agricultural land and crop categories.
- Reports automatically exported to `reports/model_evaluation/`.

---

## 5. Inference Interface for Member 3 (Backend API)

Member 2 provides the production inference class `HyperspectralPredictor` in `ml_model/inference/inference.py`:

```python
from ml_model.inference.inference import load_model

# Load model weights and config
predictor = load_model(
    model_path="artifacts/models/best_model.pth",
    config_path="artifacts/models/model_config.json"
)

# 1. Single Patch Inference
result = predictor.predict_patch(patch_tensor)
# Returns: {"class_id": 0, "class_name": "Strawberry", "confidence": 0.96, "risk_level": "low"}

# 2. Full Cube / Tiled Dense Prediction
tiled_results = predictor.predict_cube_tiles(cube_array, stride=11)
# Returns structured dictionary matching FastAPI schema:
# {
#     "summary": {
#         "total_pixels": 10000,
#         "healthy_pixels": 8200,
#         "stressed_pixels": 1800,
#         "risk_percentage": 18.0
#     },
#     "predictions": [...]
# }
```
