

\# Yellow Rust Hybrid Model - Initial Evaluation Report



\## 1. Dataset



\- Dataset: Beyond Visible Spectrum AI for Agriculture 2025

\- Task: Yellow Rust severity regression

\- Target: Severity score from 0 to 100

\- Original training samples: 2,177

\- Test samples: 545

\- Total samples: 2,722

\- Expected input shape: (128, 128, 125)

\- Model input shape: (1, 125, 128, 128)



\### Dataset Quality Audit



A complete quality audit was performed and saved as:



`ml\_model/evaluation/yellow\_rust\_quality\_manifest.json`



| Finding | Count |

|---|---:|

| Completely zero-valued samples | 231 |

| Partially zero-valued samples | 233 |

| Unreadable/invalid samples | 1 |

| Unexpected-shape samples | 40 |

| All-zero training samples | 186 |

| All-zero test samples | 45 |



\- Unreadable training sample: `sample2451.npy`

\- Unusable training samples excluded: 187

\- Usable training samples remaining: 1,990

\- Partially zero-valued samples were retained.

\- All 545 test IDs remain represented in the dataset records.

\- Unusable test samples are flagged rather than assigned fabricated predictions.



\## 2. Model Architecture



\- Architecture: Hybrid 3D-CNN + Vision Transformer

\- CNN features: 32

\- ViT features: 64

\- Combined features: 96

\- Total parameters: 1,737,795

\- Framework: PyTorch

\- Training device: CPU



\## 3. Initial Smoke Training



\- Training samples: 16

\- Validation samples: 4

\- Epochs: 1

\- Training MSE: 1441.1855

\- Validation MAE: 32.6945

\- Validation RMSE: 37.8421

\- Validation R2: -0.7054



Checkpoint:



`ml\_model/artifacts/yellow\_rust/hybrid\_yellow\_rust.pth`



\## 4. Cleaned-Data Training Experiment A



\- Total selected samples: 40

\- Training samples: 32

\- Validation samples: 8

\- Epochs: 2

\- Batch size: 1

\- Optimizer: AdamW

\- Learning rate: 0.0001



| Metric | Epoch 1 | Epoch 2 |

|---|---:|---:|

| Training MSE | 895.9409 | 796.9492 |

| Validation MAE | 23.1661 | 21.5115 |

| Validation RMSE | 26.5022 | 25.1118 |

| Validation R2 | -0.7947 | -0.6113 |



Best checkpoint:



`ml\_model/artifacts/yellow\_rust/hybrid\_yellow\_rust\_cleaned.pth`



\## 5. Cleaned-Data Training Experiment B



\- Total selected samples: 100

\- Training samples: 80

\- Validation samples: 20

\- Epochs: 1

\- Batch size: 1

\- Optimizer: AdamW

\- Learning rate: 0.0001



| Metric | Result |

|---|---:|

| Training MSE | 959.3640 |

| Validation MAE | 25.7854 |

| Validation RMSE | 30.2990 |

| Validation R2 | -0.1107 |



Checkpoint:



`ml\_model/artifacts/yellow\_rust/hybrid\_yellow\_rust\_100\_samples.pth`



\## 6. Inference Test



\- Sample: `sample697.npy`

\- Actual label: 7

\- Predicted severity: 61.56

\- Status: Inference pipeline executed successfully.



This inference test used the earlier smoke-test checkpoint, not the two newer cleaned-data checkpoints.



\## 7. Important Limitations



\- Current training experiments use small subsets of the 1,990 usable training samples.

\- The experiments use different validation subsets and are not directly comparable.

\- Negative R2 values indicate that predictive performance remains inadequate.

\- Full-dataset training and final independent test evaluation are pending.

\- The dataset contains continuous severity labels from 0 to 100. It does not directly provide healthy-versus-chemically-stressed binary labels.

\- Confidence scores have not yet been implemented.

\- The normalization factor of 10,000 is provisional and requires validation against dataset characteristics.



\## 8. Next Steps



1\. Train using a larger portion of the cleaned dataset.

2\. Tune model architecture and hyperparameters.

3\. Compare against a simple baseline model.

4\. Perform robust validation and independent test evaluation.

5\. Implement prediction confidence or uncertainty estimation.

6\. Add safe test inference handling for unusable inputs.

7\. Coordinate inference interface with the backend team.



\## 9. Checkpoints



\- Original smoke checkpoint:

&#x20; `ml\_model/artifacts/yellow\_rust/hybrid\_yellow\_rust.pth`

\- Cleaned 40-sample experiment:

&#x20; `ml\_model/artifacts/yellow\_rust/hybrid\_yellow\_rust\_cleaned.pth`

\- Cleaned 100-sample experiment:

&#x20; `ml\_model/artifacts/yellow\_rust/hybrid\_yellow\_rust\_100\_samples.pth`



All reported training metrics are preliminary and should not be presented as final model performance.



