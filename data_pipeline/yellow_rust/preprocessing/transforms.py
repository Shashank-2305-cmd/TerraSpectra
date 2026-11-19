import ast
import hashlib
from io import BytesIO

import numpy as np


def load_cube(archive, record):
    payload = archive.read(record["member"])
    if hashlib.sha256(payload).hexdigest() != record["npy_sha256"]:
        raise ValueError(f"Source member hash mismatch: {record['id']}")
    array = np.load(BytesIO(payload), allow_pickle=False)
    expected_shape = record["shape"]
    if isinstance(expected_shape, str):
        expected_shape = ast.literal_eval(expected_shape)
    if (array.ndim != 3 or tuple(array.shape) != tuple(expected_shape)
            or array.dtype.kind not in "uif" or not np.isfinite(array).all()):
        raise ValueError(f"Invalid cube: {record['id']}")
    if str(array.dtype) != record["dtype"]:
        raise ValueError(f"Source dtype mismatch: {record['id']}")
    return array


def fit_transforms(archive, records, seed=42, pixels_per_sample=64,
                   variance_threshold=0.99, progress=False):
    if not records or any(row["partition"] != "train"
                          or row["quality_status"] != "accepted"
                          or row["official_manifest"] != "train.csv"
                          for row in records):
        raise ValueError("Fit requires accepted, labeled training records only")
    if not 0 < variance_threshold <= 1 or pixels_per_sample < 2:
        raise ValueError("Invalid PCA variance threshold or pixel sample size")
    rng = np.random.default_rng(seed)
    mean = m2 = None
    count = 0
    samples = []
    for index, row in enumerate(sorted(records, key=lambda row: row["id"]), 1):
        cube = load_cube(archive, row)
        flat = cube.reshape(-1, cube.shape[-1]).astype(np.float64)
        if mean is None:
            mean = np.zeros(flat.shape[1])
            m2 = np.zeros(flat.shape[1])
        if flat.shape[1] != len(mean):
            raise ValueError("Training channel counts differ")
        batch_mean = flat.mean(axis=0)
        centered = flat - batch_mean
        batch_m2 = np.einsum("ij,ij->j", centered, centered)
        delta = batch_mean - mean
        combined = count + len(flat)
        mean += delta * (len(flat) / combined)
        m2 += batch_m2 + delta * delta * count * (len(flat) / combined)
        count = combined
        selected = rng.choice(len(flat), min(pixels_per_sample, len(flat)), replace=False)
        samples.append(flat[selected])
        if progress and index % 250 == 0:
            print(f"Fitted training moments for {index}/{len(records)} cubes", flush=True)
    variance = m2 / count
    scale = np.sqrt(variance)
    constant = scale == 0
    scale[constant] = 1.0
    sampled = (np.concatenate(samples) - mean) / scale
    pca_mean = sampled.mean(axis=0)
    sampled -= pca_mean
    covariance = sampled.T @ sampled / (len(sampled) - 1)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    order = np.argsort(eigenvalues)[::-1]
    eigenvalues = np.maximum(eigenvalues[order], 0)
    if eigenvalues.sum() <= 0:
        raise ValueError("PCA requires nonconstant training measurements")
    ratios = eigenvalues / eigenvalues.sum()
    count_components = min(len(ratios), int(np.searchsorted(
        np.cumsum(ratios), variance_threshold,
    )) + 1)
    components = eigenvectors[:, order[:count_components]].T
    signs = np.sign(components[np.arange(count_components), np.argmax(abs(components), axis=1)])
    components *= signs[:, None]
    parameters = {
        "scaler_mean": mean, "scaler_scale": scale,
        "scaler_variance": variance, "pca_mean": pca_mean,
        "pca_components": components,
        "explained_variance_ratio": ratios,
        "explained_variance": eigenvalues,
    }
    if not all(np.isfinite(value).all() for value in parameters.values()):
        raise ValueError("Nonfinite fitted transformation parameters")
    metadata = {
        "fit_partition": "train", "training_samples": len(records),
        "normalization_pixels": count, "normalization_ddof": 0,
        "normalization_method": "per_channel_standardization",
        "zero_variance_bands": np.flatnonzero(constant).tolist(),
        "pca_method": "eigendecomposition_of_sampled_training_covariance",
        "pca_sampled_pixels": len(sampled), "pca_pixels_per_image": pixels_per_sample,
        "pca_seed": seed, "variance_threshold": variance_threshold,
        "selected_components": count_components,
        "retained_sampled_training_variance": float(ratios[:count_components].sum()),
        "explained_variance_ratio": ratios.tolist(),
        "fit_sample_ids": sorted(row["id"] for row in records),
        "zero_pixels_masked": False, "channel_order_preserved": True,
    }
    return parameters, metadata


def normalize_cube(array, parameters):
    if array.ndim != 3 or array.shape[-1] != len(parameters["scaler_mean"]):
        raise ValueError("Normalization shape mismatch")
    scale = parameters["scaler_scale"].astype(np.float32)
    if not np.isfinite(scale).all() or (scale <= 0).any():
        raise ValueError("Normalization scales must be finite and positive")
    result = (array.astype(np.float32) - parameters["scaler_mean"].astype(np.float32)) / scale
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite normalized cube")
    return result


def project_cube(normalized, parameters):
    centered = normalized - parameters["pca_mean"].astype(np.float32)
    result = centered @ parameters["pca_components"].astype(np.float32).T
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite PCA cube")
    return result
