# Yellow Rust Hybrid Model - Initial Evaluation

## Dataset
- Dataset: Beyond Visible Spectrum AI for Agriculture 2025
- Task: Yellow Rust severity regression
- Target: Severity score from 0 to 100
- Original training samples: 2177
- Excluded unreadable sample: sample2451.npy
- Samples available for training: 2176
- Input shape: (1, 125, 128, 128)

## Model
- Architecture: Hybrid 3D-CNN + Vision Transformer
- CNN features: 32
- ViT features: 64
- Combined features: 96
- Total parameters: 1,737,795

## Smoke Training
- Device: CPU
- Epochs: 1
- Training samples: 16
- Validation samples: 4
- Training MSE: 1441.1855

## Initial Validation Results
- MAE: 32.6945
- RMSE: 37.8421
- R2: -0.7054

## Inference Test
- Sample: sample697.npy
- Actual label: 7
- Predicted severity: 61.56
- Status: Inference pipeline executed successfully.

## Important Limitations
These results are from a small smoke test and must not be treated as final model performance.
The negative R2 indicates poor performance on the small validation subset.
Full training, broader validation, and independent test evaluation are pending.

The dataset provides continuous severity labels. It does not directly provide
healthy-versus-chemically-stressed binary labels.

## Checkpoint
ml_model/artifacts/yellow_rust/hybrid_yellow_rust.pth
