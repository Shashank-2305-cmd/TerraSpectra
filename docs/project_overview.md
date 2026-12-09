# TerraSpectra – Project Overview

## 1. Introduction

TerraSpectra is an AI-powered agricultural intelligence platform that uses hyperspectral imaging and deep learning to analyse crop conditions and predict disease severity.

The project focuses on Yellow Rust severity prediction using hyperspectral data and a hybrid deep learning architecture combining a 3D Convolutional Neural Network (3D-CNN) and Vision Transformer (ViT).

## 2. Problem Statement

Crop diseases such as Yellow Rust can affect agricultural productivity and crop health. Identifying and estimating disease severity from hyperspectral information can support more informed crop monitoring.

TerraSpectra aims to use spatial and spectral information from hyperspectral images to estimate Yellow Rust severity through deep learning.

## 3. Project Objectives

1. Work with hyperspectral agricultural image data.
2. Inspect, validate and preprocess spectral information.
3. Prepare training, validation and testing datasets.
4. Develop a 3D-CNN architecture for feature extraction.
5. Implement a Vision Transformer for spatial-spectral feature learning.
6. Integrate both architectures into a hybrid deep learning model.
7. Train and evaluate the model for Yellow Rust severity prediction.
8. Develop a reusable inference function for backend integration.
9. Support future integration with geospatial processing and visualization.

## 4. Dataset and Prediction Objective

**Dataset:** Beyond Visible Spectrum AI for Agriculture 2025.

**Disease focus:** Yellow Rust.

**Prediction task:** Regression.

The model predicts a continuous severity score ranging from 0 to 100 rather than assigning samples to healthy or stressed classes.

The dataset contains hyperspectral samples represented as NumPy arrays, with corresponding severity labels in the training data.

## 5. Proposed System

The TerraSpectra system consists of four major modules.

### Module 1: Geospatial Data Pipeline

Technologies:
- Python
- Rasterio
- GDAL
- NumPy
- Pandas
- Scikit-learn

Responsibilities:
- Hyperspectral data ingestion.
- Image validation and inspection.
- Spectral data preprocessing.
- Handling missing or invalid samples.
- Preparing model-compatible data.

### Module 2: Hybrid Deep Learning Model

Technologies:
- Python
- PyTorch
- 3D-CNN
- Vision Transformer

Responsibilities:
- Dataset preparation.
- 3D-CNN architecture development.
- Vision Transformer implementation.
- Hybrid model development.
- Yellow Rust severity regression.
- Model training and evaluation.
- Model artifact generation.
- Reusable inference functions.

### Module 3: Backend API

Technologies:
- Python
- FastAPI
- Pydantic

Responsibilities:
- REST API development.
- Hyperspectral image upload.
- Preprocessing integration.
- ML model integration.
- Image tiling and inference.
- Prediction result generation.
- Geospatial JSON responses.
- API testing and documentation.

### Module 4: GIS Dashboard

Technologies:
- React
- Deck.gl
- Mapbox

Responsibilities:
- Dashboard development.
- Geographical farm visualization.
- Hyperspectral image visualization.
- Disease severity visualization.
- Crop risk analytics.
- Backend API integration.

## 6. System Workflow

1. Hyperspectral agricultural data is obtained.
2. Data is inspected and prepared for model training.
3. Invalid and unusable samples are identified and handled.
4. The hybrid 3D-CNN and Vision Transformer model learns spatial and spectral features.
5. The model predicts Yellow Rust severity scores.
6. The backend integrates the inference function and processes prediction results.
7. Geospatial information is associated with predictions where available.
8. The frontend visualizes the resulting agricultural information.

## 7. Expected Output

- Hyperspectral data preparation workflow.
- 3D-CNN implementation.
- Vision Transformer implementation.
- Hybrid deep learning model.
- Yellow Rust severity prediction.
- Training and evaluation reports.
- Saved model checkpoints.
- Reusable inference functions.
- FastAPI backend integration.
- GIS dashboard integration.

**Development note:** The current model is an experimental implementation. Its evaluation indicates that prediction performance needs further improvement before it can be considered production-ready.

## 8. Technology Stack

| Component | Technology |
|-----------|------------|
| Programming | Python |
| Deep Learning | PyTorch |
| Computer Vision | 3D-CNN, Vision Transformer |
| Data Processing | NumPy, Pandas |
| Machine Learning | Scikit-learn |
| Backend | FastAPI |
| Frontend | React |
| GIS Visualization | Deck.gl, Mapbox |

## 9. Project Domain

Precision Agriculture, Hyperspectral Imaging and Deep Learning.

## 10. Organization

Infotact Solutions

Project Name: TerraSpectra