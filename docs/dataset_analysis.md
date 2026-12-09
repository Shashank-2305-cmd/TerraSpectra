# TerraSpectra — Dataset Analysis

## 1. Dataset Overview

**Dataset:** High Resolution Drone-Based Hyperspectral Imagery for Precision Agriculture Applications.

**Total identified files:** 13 TIFF images.

- Drone hyperspectral imagery: 11 files.
- Terrestrial hyperspectral imagery: 2 files.

## 2. Drone Hyperspectral Data

### 2017 — 8 Images

1. 20m_multicrop.tiff
2. 25m_multicrop.tiff
3. 30m_Cabbage_crop.tiff
4. 30m_Eggplant_crop.tiff
5. 30m_Multi-crop1.tiff
6. 30m_Multi-crop2.tiff
7. 30m_Tomato_crop.tiff
8. 40m_multicrop.tiff

### 2018 — 3 Images

1. 100m_multicrop.tif
2. 20m_multicrop.tif
3. 50m_multicrop.tif

### Representative Drone Image Specifications

- Spectral bands: 138
- Width: 1000 pixels
- Height: 1000 pixels
- Data type: uint16
- CRS: Not available in inspected images.

## 3. Terrestrial Hyperspectral Data

### Available Images

1. thsi_cabbage.tif
2. thsi_multicrop.tif

### Image Specifications

| Image | Bands | Dimensions | Data Type |
|---|---:|---:|---|
| thsi_cabbage.tif | 618 | 159 × 121 | float32 |
| thsi_multicrop.tif | 854 | 358 × 242 | float32 |

CRS: Not available in inspected images.

## 4. Technical Observations

- Drone and terrestrial images have different spectral dimensions.
- Separate preprocessing workflows are recommended initially.
- Wavelength information was not found in the inspected TIFF metadata.
- Georeferencing information was not found in the inspected TIFF files.
- Spectral calibration and sensor documentation need further investigation.
- Disease labels and temporal observations have not yet been verified.

## 5. Pending Work

1. Verify spectral wavelength ranges and sensor calibration.
2. Investigate disease labels and ground-truth information.
3. Inspect metadata of the remaining TIFF images.
4. Develop separate drone and terrestrial preprocessing workflows.
5. Investigate availability of temporal data for three-week forecasting.
6. Define standardized model input and prediction formats.

## 6. Backend Integration

The FastAPI backend will consume processed hyperspectral image data and predictions from the data pipeline and ML modules.

Original large TIFF files should remain outside GitHub. Processed data and model artifacts should follow the team's agreed storage and integration strategy.