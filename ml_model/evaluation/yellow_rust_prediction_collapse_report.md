# Yellow Rust Hybrid Model – Prediction Collapse Investigation

Date: 24 November 2026
Branch: feature/hybrid-ml-model

## 1. Objective

Investigate why the hybrid CNN–Vision Transformer model produces nearly constant yellow rust severity predictions despite receiving valid input samples.

## 2. Model architecture

- CNN feature extractor: 32 features.
- Vision Transformer feature extractor: 64 features.
- Combined representation: 96 features.
- Regression head: Linear(96, 64), GELU, Dropout(0.2), Linear(64, 1), Sigmoid.
- Output scale: 0–100 severity.

## 3. Checkpoint comparison

| Checkpoint | Training samples | Validation samples | MAE | RMSE | R2 |
|---|---:|---:|---:|---:|---:|
| Original | 16 | 4 | 32.6945 | 37.8421 | Not recorded |
| 100 samples | 80 | 20 | 25.7854 | 30.2990 | -0.1107 |
| Cleaned | 32 | 8 | 21.5115 | 25.1118 | -0.6113 |
| Experiment | 160 | 40 | 23.3054 | 27.9140 | -0.0113 |
| Full | 1592 | 398 | 23.7094 | 27.7728 | -0.0064 |

The cleaned checkpoint has the lowest MAE but uses only eight validation samples. The full checkpoint provides a more meaningful evaluation with 398 validation samples.

## 4. Full checkpoint evaluation

- Validation MAE: 23.7094
- Validation RMSE: 27.7728
- Validation R2: -0.0064
- Mean-baseline MAE: approximately 23.7161
- Mean-baseline RMSE: approximately 27.6840

The full model performs approximately at the mean-prediction baseline and does not demonstrate useful predictive performance.

## 5. Prediction distribution diagnostic

On a random sample of 100 usable training examples:

- Prediction minimum: 47.094
- Prediction maximum: 48.334
- Prediction mean: 47.235
- Prediction standard deviation: 0.142
- Actual label standard deviation: 28.714
- Prediction-label correlation: -0.1392

The narrow prediction range indicates prediction collapse.

## 6. Feature variation

Across the same 100-sample diagnostic:

- CNN average feature standard deviation: 0.023836
- ViT average feature standard deviation: 0.045336

Both feature extractors produce some variation across inputs. This does not establish that the features encode severity effectively.

## 7. Gradient-flow diagnostic

A backward pass on a batch of four training samples confirmed gradients in all three components:

| Component | Parameters with gradients | Sum of gradient norms |
|---|---:|---:|
| CNN | 12 | 564.8160 |
| ViT | 27 | 1982.9824 |
| Final regression head | 4 | 3819.1785 |

This rules out a complete absence of gradient flow in the tested batch. It does not establish that optimization is effective.

## 8. Four-sample overfitting experiment

The full checkpoint was loaded into a fresh in-memory model and trained for 100 optimizer steps on the same four samples.

Actual labels: [54, 63, 41, 9]

Initial predictions:
[46.5267, 46.5199, 48.1623, 45.2498]

Final predictions:
[43.6382, 41.5910, 40.8271, 40.3535]

- Initial MSE: 423.1971
- Final MSE: 387.1955
- Loss reduction: approximately 8.5%
- Initial prediction standard deviation: 1.1937
- Final prediction standard deviation: 1.4497

The model changes its predictions, but fits this tiny batch slowly under the tested configuration.

## 9. Findings and limitations

1. The model receives valid data and produces finite predictions.
2. CNN, ViT, and the final regression head receive gradients.
3. Feature representations show some variation.
4. Predictions remain concentrated around the middle of the target range.
5. The four-sample experiment shows limited learning under the tested settings.
6. The exact root cause has not yet been established.
7. A single batch gradient test and a four-sample experiment are diagnostic observations, not proof of general training behavior.

## 10. Recommended next experiments

- Inspect input normalization and target distribution.
- Compare the current sigmoid regression head with a controlled alternative.
- Test target standardization while preserving correct inverse transformation.
- Compare learning rates and training schedules.
- Run controlled experiments with fixed splits and multiple seeds.
- Compare against a mean-prediction baseline and retain the best model only when validation performance improves.

## 11. Current model status

The current hybrid model is experimental and is not yet suitable for production severity prediction. The full checkpoint is retained for reproducibility and further investigation.

No existing model architecture, inference code, or checkpoint was modified during these diagnostics.
