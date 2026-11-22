# TerraSpectra Geospatial Data Pipeline Documentation

**Module Owner:** Member 1 – Geospatial Data Pipeline Engineer  
**Folder:** `data_pipeline/`  
**Status:** Completed & Integrated

---

## 1. Module Overview

The Geospatial Data Pipeline provides end-to-end ingestion, quality validation, spectral cleaning, normalization, dimensionality reduction, and spatial dataset splitting for hyperspectral agricultural remote sensing cubes.

The pipeline ensures seamless data flow between raw satellite/sensor archives and downstream deep learning models (developed by Member 2) and REST backend services (developed by Member 3).

---

## 2. Supported Data Formats

The ingestion engine (`data_pipeline/ingestion/ingestion.py`) dynamically recognizes and ingests:
1. **GeoTIFF (`.tif`, `.tiff`)**: Multi-band rasters parsed via `rasterio` (with spatial bounds and affine transforms preserved).
2. **HDF5 (`.h5`, `.hdf5`)**: Hierarchical datasets loaded via `h5py`.
3. **MATLAB (`.mat`)**: Scientific matrices parsed via `scipy.io`.
4. **NumPy (`.npy`)**: Memory-mapped binary arrays for ultra-fast disk streaming.

All cubes are standardized to 3D arrays of shape:
$$\text{Shape: } (H, W, B)$$
where $H$ is image height, $W$ is image width, and $B$ is the number of spectral bands.

---

## 3. Preprocessing Workflow

```mermaid
flowchart TD
    Raw[Raw Hyperspectral Cube H x W x B] --> Ingest[Hyperspectral Ingestion Module]
    Ingest --> QualityCheck[Quality Check & Cleaning: NaN / Inf / Band Offset Scan]
    QualityCheck --> SpatialSplit[Spatial Block Split: Train 70% / Val 15% / Test 15%]
    SpatialSplit --> Scaler[StandardScaler: Fit on Train Pixels Only]
    Scaler --> IncrementalPCA[Incremental PCA: Reduce to 30 / 50 / 100 Bands]
    IncrementalPCA --> PatchExtraction[Spatial Patch Extraction: 11x11 Spatial Windows]
    PatchExtraction --> DataLoader[PyTorch HyperspectralDataset & DataLoaders]
```

### 3.1 Quality Inspection & Cleaning
- Missing/corrupted voxels (NaN, Inf) are detected and flagged.
- Noisy atmospheric bands are analyzed without fabricating artificial spectral signatures.
- Output clean cube: `data/processed/cleaned_cube.npy` $(1217 \times 303 \times 274)$.

### 3.2 Spatial Block Splitting (Preventing Spatial Leakage)
In hyperspectral imagery, random pixel-level train/test splitting causes severe spatial autocorrelation and overly optimistic evaluation scores. TerraSpectra implements spatial block splitting:
- **Training Set:** 70.94% (157,923 pixels)
- **Validation Set:** 15.37% (34,210 pixels)
- **Testing Set:** 13.70% (30,495 pixels)
- Masks saved at: `data/processed/splits/{train,val,test}_mask.npy`.

### 3.3 Spectral Normalization & Dimensionality Reduction (PCA)
Hyperspectral data contains 274 highly correlated spectral bands. The `HyperspectralPCA` module (`data_pipeline/dimensionality_reduction/pca.py`):
1. Normalizes spectra with `StandardScaler` fitted strictly on training pixels.
2. Applies `IncrementalPCA` to retain $>99\%$ of total spectral variance in 30, 50, and 100 components.
3. Processed cubes:
   - `data/processed/pca/pca_30.npy` $(1217 \times 303 \times 30)$
   - `data/processed/pca/pca_50.npy` $(1217 \times 303 \times 50)$
   - `data/processed/pca/pca_100.npy` $(1217 \times 303 \times 100)$
   - `data/processed/pca/pca_metadata.npz` (contains eigenvalues, eigenvectors, and scaler statistics)

### 3.4 Spatial Patch Generation & PyTorch Dataset
- **Patch Size:** $11 \times 11$ spatial window centered on target pixels.
- **Label Mapping:** 16 agricultural land/crop classes mapped to zero-indexed classes (0 to 15).
- **Indices:** `data/processed/patches/patch_indices.npz` with 143,165 train, 19,580 val, and 18,184 test patch coordinates.
- **PyTorch Dataset:** `HyperspectralDataset` in `data_pipeline/datasets/hyperspectral_dataset.py` formats batches into 5D PyTorch tensors:
  $$\text{Batch Shape: } (N, 1, \text{Bands}, 11, 11)$$

---

## 4. Reusable API for Team Integration

### For Member 2 (AI/ML Engineer):
```python
from data_pipeline.datasets.hyperspectral_dataset import create_dataloaders

train_loader, val_loader, test_loader = create_dataloaders(
    cube_path="data/processed/pca/pca_30.npy",
    indices_path="data/processed/patches/patch_indices.npz",
    batch_size=64
)
```

### For Member 3 (Backend API Engineer):
```python
from data_pipeline.preprocessing.pipeline import PreprocessingPipeline

pipeline = PreprocessingPipeline(
    pca_components=30,
    patch_size=11,
    pca_model_path="data/processed/pca/pca_metadata.npz"
)

# Process uploaded user cube
reduced_cube, info = pipeline.process_cube(raw_cube)
# Extract patches for tiled inference
batch_patches, coords = pipeline.extract_tile_patches(reduced_cube, stride=11)
```
