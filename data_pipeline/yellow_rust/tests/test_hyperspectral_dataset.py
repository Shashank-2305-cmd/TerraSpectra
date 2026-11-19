"""Synthetic artifact tests; temporary files stay within this tests directory."""

import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import zipfile

import numpy as np
import torch
from torch.utils.data import RandomSampler, SequentialSampler

from data_pipeline.yellow_rust.datasets.hyperspectral_dataset import (
    HyperspectralDataset,
    create_dataloader,
)


class HyperspectralDatasetTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.dataset_dir = self.root / "dataset"
        (self.dataset_dir / "pca").mkdir(parents=True)
        self.source = self.root / "original.zip"
        self.rows = []
        self.raw_members = {}
        self.cubes = []
        self.pca_cubes = []
        partitions = ["train", "train", "train", "validation", "internal_test", "competition_test"]
        labels = ["0", "25.5", "100", "15", "65", ""]
        for index, (partition, label) in enumerate(zip(partitions, labels)):
            cube = np.arange(18, dtype=np.uint16).reshape(2, 3, 3) + index * 10
            if index == 0:
                cube.fill(0)
            self.cubes.append(cube)
            raw = self._npy_bytes(cube)
            member = f"nested/original/sample{index}.npy"
            self.raw_members[member] = raw
            # Deliberately distinctive saved projections: the loader must not recompute them.
            pca_cube = np.asfortranarray(
                np.arange(12, dtype=np.float32).reshape(2, 3, 2) + index + 0.25
            )
            self.pca_cubes.append(pca_cube)
            pca_file = f"pca/sample{index}.npz"
            np.savez(self.dataset_dir / pca_file, cube=pca_cube)
            self.rows.append({
                "id": f"sample{index}.npy", "member": member, "label_raw": label,
                "official_manifest": "test.csv" if partition == "competition_test" else "train.csv",
                "quality_status": "accepted", "quality_reason": "", "exact_group": str(index),
                "partition": partition, "npy_sha256": hashlib.sha256(raw).hexdigest(),
                "pca_file": pca_file,
            })
        excluded = dict(self.rows[0], id="excluded.npy", quality_status="excluded",
                        label_raw="broken", pca_file="../outside.npz", npy_sha256="bad")
        self.rows.append(excluded)
        self.rows.append(dict(excluded, id="excluded_partition.npy", partition="excluded"))
        self._write_source()
        self.metadata = {
            "source": {"name": self.source.name, "bytes": self.source.stat().st_size,
                       "sha256": hashlib.sha256(self.source.read_bytes()).hexdigest()},
            "normalized_shape_chw": [3, 2, 3], "pca_shape_chw": [2, 2, 3],
            "normalization_storage": "on_demand_from_original_zip", "pca_storage": "npz",
            "split_strategy": "exploratory_exact_content_groups",
            "spatial_independence_verified": False,
        }
        self._write_metadata(self.metadata)
        self.transforms = {
            "scaler_mean": np.array([0.1, 2.25, 4.5], dtype=np.float64),
            "scaler_scale": np.array([0.3, 2, 4], dtype=np.float64),
            "pca_mean": np.array([0.1, -0.2, 0.3], dtype=np.float64),
            "pca_components": np.array([[0.7, 0.2, -0.1], [-0.5, 0.4, 0.6]], dtype=np.float64),
            "pca_explained_variance": np.ones(2, dtype=np.float64),
        }
        self._write_transforms(self.transforms)
        self._write_manifest()

    @staticmethod
    def _npy_bytes(array):
        stream = BytesIO()
        # Object-array fixtures intentionally exercise rejection of pickled input.
        np.save(stream, array, allow_pickle=True)
        return stream.getvalue()

    def _write_source(self):
        with zipfile.ZipFile(self.source, "w") as archive:
            for member, raw in self.raw_members.items():
                archive.writestr(member, raw)

    def _write_metadata(self, metadata):
        (self.dataset_dir / "dataset_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")

    def _write_manifest(self, columns=None):
        with (self.dataset_dir / "sample_manifest.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns or list(self.rows[0]), extrasaction="ignore")
            writer.writeheader()
            writer.writerows(self.rows)

    def _write_transforms(self, transforms):
        np.savez(self.dataset_dir / "transforms.npz", **transforms)

    def _replace_source_bytes(self, raw):
        self.raw_members[self.rows[0]["member"]] = raw
        self.rows[0]["npy_sha256"] = hashlib.sha256(raw).hexdigest()
        self._write_source()
        self._write_manifest()

    def _normalized_dataset(self, split="train"):
        return HyperspectralDataset(self.dataset_dir, split, "normalized", self.source)

    def _expected_normalized(self, index):
        expected = (self.cubes[index].astype(np.float32)
                    - self.transforms["scaler_mean"].astype(np.float32))
        expected /= self.transforms["scaler_scale"].astype(np.float32)
        return expected.transpose(2, 0, 1)

    def test_pca_images_labels_ids_and_writable_contiguous_storage(self):
        dataset = HyperspectralDataset(self.dataset_dir, "train")
        self.assertEqual(len(dataset), 3)
        for index, target in enumerate([0, 25.5, 100]):
            with self.subTest(index=index):
                sample = dataset[index]
                self.assertEqual(set(sample), {"image", "sample_id", "target"})
                self.assertEqual(sample["sample_id"], f"sample{index}.npy")
                self.assertEqual(sample["image"].shape, (2, 2, 3))
                self.assertEqual(sample["image"].dtype, torch.float32)
                self.assertTrue(sample["image"].is_contiguous())
                self.assertTrue(sample["image"].numpy().flags.writeable)
                self.assertEqual(sample["target"].shape, torch.Size([]))
                self.assertEqual(sample["target"].dtype, torch.float32)
                self.assertEqual(sample["target"].item(), target)
                np.testing.assert_array_equal(sample["image"].numpy(), self.pca_cubes[index].transpose(2, 0, 1))
                sample["image"].fill_(999)
                self.assertNotEqual(dataset[index]["image"][0, 0, 0].item(), 999)

    def test_normalization_uses_saved_float32_scaler_without_refitting_or_zero_masking(self):
        before = (self.dataset_dir / "transforms.npz").read_bytes()
        for split, indices in [("train", [0, 1, 2]), ("validation", [3]), ("internal_test", [4])]:
            dataset = self._normalized_dataset(split)
            for item_index, source_index in enumerate(indices):
                with self.subTest(split=split, index=item_index):
                    sample = dataset[item_index]
                    self.assertEqual(sample["image"].dtype, torch.float32)
                    self.assertEqual(sample["image"].shape, (3, 2, 3))
                    self.assertTrue(sample["image"].is_contiguous())
                    self.assertTrue(sample["image"].numpy().flags.writeable)
                    np.testing.assert_array_equal(sample["image"].numpy(), self._expected_normalized(source_index))
                    self.assertEqual(sample["sample_id"], self.rows[source_index]["id"])
                    self.assertEqual(sample["target"].item(), float(self.rows[source_index]["label_raw"]))
        zero_sample = self._normalized_dataset()[0]
        self.assertTrue(torch.all(zero_sample["image"] < 0).item())
        self.assertEqual(zero_sample["target"].item(), 0)
        zero_sample["image"].zero_()
        self.assertTrue(torch.all(self._normalized_dataset()[0]["image"] < 0).item())
        self.assertEqual((self.dataset_dir / "transforms.npz").read_bytes(), before)
        self.assertFalse((self.root / "nested").exists())
        self.assertFalse((self.dataset_dir / "nested").exists())

    def test_competition_samples_never_have_targets_even_with_spurious_labels(self):
        for raw_label in ["", "0", "not a label", "NaN"]:
            self.rows[5]["label_raw"] = raw_label
            self._write_manifest()
            for representation in ["pca", "normalized"]:
                with self.subTest(label=raw_label, representation=representation):
                    dataset = HyperspectralDataset(self.dataset_dir, "competition_test", representation, self.source)
                    self.assertEqual(len(dataset), 1)
                    sample = dataset[0]
                    self.assertEqual(set(sample), {"image", "sample_id"})
                    self.assertEqual(sample["sample_id"], "sample5.npy")

    def test_excluded_records_and_other_partitions_are_not_loaded(self):
        for representation in ["pca", "normalized"]:
            for split, expected_ids in [("train", ["sample0.npy", "sample1.npy", "sample2.npy"]),
                                        ("validation", ["sample3.npy"]), ("internal_test", ["sample4.npy"])]:
                with self.subTest(representation=representation, split=split):
                    dataset = HyperspectralDataset(self.dataset_dir, split, representation, self.source)
                    self.assertEqual([sample["sample_id"] for sample in dataset], expected_ids)

    def test_invalid_or_missing_labeled_targets_are_rejected(self):
        for label in [None, "", " ", "unknown", "25%", "NaN", "inf", "-inf", "1e400", "-1", "101"]:
            self.rows[0]["label_raw"] = label
            self._write_manifest()
            for representation in ["pca", "normalized"]:
                with self.subTest(label=label, representation=representation):
                    with self.assertRaisesRegex(ValueError, "[Ll]abel"):
                        HyperspectralDataset(self.dataset_dir, "train", representation, self.source)

    def test_label_validation_applies_to_requested_partition(self):
        self.rows[3]["label_raw"] = "broken"
        self._write_manifest()
        self.assertEqual(len(HyperspectralDataset(self.dataset_dir, "train")), 3)
        with self.assertRaisesRegex(ValueError, "label"):
            HyperspectralDataset(self.dataset_dir, "validation")

    def test_manifest_missing_columns_and_empty_ids_are_rejected(self):
        for column in ["label_raw", "quality_status", "partition", "id", "pca_file"]:
            with self.subTest(column=column):
                self._write_manifest([key for key in self.rows[0] if key != column])
                with self.assertRaisesRegex(ValueError, "missing columns"):
                    HyperspectralDataset(self.dataset_dir, "train")
        self.rows[0]["id"] = " "
        self._write_manifest()
        with self.assertRaisesRegex(ValueError, "nonempty id"):
            HyperspectralDataset(self.dataset_dir, "train")

    def test_pca_does_not_need_or_open_source_zip(self):
        self.source.unlink()
        self.rows[0]["member"] = ""
        self.rows[0]["npy_sha256"] = ""
        self._write_manifest()
        dataset = HyperspectralDataset(self.dataset_dir, "train")
        np.testing.assert_array_equal(dataset[0]["image"].numpy(), self.pca_cubes[0].transpose(2, 0, 1))

    def test_corrupt_source_hash_is_rejected_before_array_loading(self):
        self.rows[0]["npy_sha256"] = "f" * 64
        self._write_manifest()
        dataset = self._normalized_dataset()
        with mock.patch("data_pipeline.yellow_rust.datasets.hyperspectral_dataset.np.load") as load:
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                dataset[0]
            load.assert_not_called()

    def test_source_is_reopened_and_verified_on_every_access(self):
        dataset = self._normalized_dataset()
        dataset[0]
        self.raw_members[self.rows[0]["member"]] = self._npy_bytes(self.cubes[0] + 1)
        self._write_source()
        with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
            dataset[0]

    def test_invalid_hash_and_missing_zip_member_are_rejected(self):
        original_hash = self.rows[0]["npy_sha256"]
        for digest in ["", "abc", "g" * 64]:
            with self.subTest(digest=digest):
                self.rows[0]["npy_sha256"] = digest
                self._write_manifest()
                with self.assertRaisesRegex(ValueError, "npy_sha256"):
                    self._normalized_dataset()
        self.rows[0]["npy_sha256"] = original_hash
        self.rows[0]["member"] = ""
        self._write_manifest()
        with self.assertRaisesRegex(ValueError, "Missing ZIP member"):
            self._normalized_dataset()
        self.rows[0]["member"] = "missing.npy"
        self._write_manifest()
        with self.assertRaises(KeyError):
            self._normalized_dataset()[0]

    def test_normalized_input_requires_exact_hwc_shape(self):
        for shape in [(3, 2, 3), (2, 3, 2), (2, 3), (1, 2, 3, 3)]:
            with self.subTest(shape=shape):
                self._replace_source_bytes(self._npy_bytes(np.zeros(shape, dtype=np.float32)))
                with self.assertRaisesRegex(ValueError, "shape"):
                    self._normalized_dataset()[0]

    def test_normalized_input_requires_finite_real_numeric_values(self):
        invalid = [np.full((2, 3, 3), value) for value in [np.nan, np.inf, -np.inf, "bad", True, 1 + 2j]]
        invalid.append(np.full((2, 3, 3), None, dtype=object))
        invalid.append(np.full((2, 3, 3), 1e300, dtype=np.float64))
        invalid.append(np.full((2, 3, 3), np.finfo(np.float32).max, dtype=np.float32))
        for cube in invalid:
            with self.subTest(dtype=cube.dtype, first=cube.flat[0]):
                self._replace_source_bytes(self._npy_bytes(cube))
                with self.assertRaises(ValueError):
                    self._normalized_dataset()[0]

    def test_npz_disguised_as_source_npy_is_rejected(self):
        stream = BytesIO()
        np.savez(stream, cube=self.cubes[0])
        self._replace_source_bytes(stream.getvalue())
        with self.assertRaisesRegex(ValueError, "single NPY array"):
            self._normalized_dataset()[0]

    def test_pca_cube_requires_exact_hwc_shape(self):
        for shape in [(2, 2, 3), (2, 3, 3), (2, 3), (1, 2, 3, 2)]:
            with self.subTest(shape=shape):
                np.savez(self.dataset_dir / self.rows[0]["pca_file"], cube=np.zeros(shape, dtype=np.float32))
                with self.assertRaisesRegex(ValueError, "shape"):
                    HyperspectralDataset(self.dataset_dir, "train")[0]

    def test_pca_cube_requires_finite_real_numeric_and_float32_representable_values(self):
        for value in [np.nan, np.inf, -np.inf, "bad", True, 1 + 2j, None, 1e300]:
            with self.subTest(value=value):
                np.savez(self.dataset_dir / self.rows[0]["pca_file"], cube=np.full((2, 3, 2), value))
                with self.assertRaises(ValueError):
                    HyperspectralDataset(self.dataset_dir, "train")[0]

    def test_pca_archive_requires_cube_key_and_npz_format(self):
        path = self.dataset_dir / self.rows[0]["pca_file"]
        np.savez(path, wrong_key=self.pca_cubes[0])
        with self.assertRaisesRegex(ValueError, "missing arrays: cube"):
            HyperspectralDataset(self.dataset_dir, "train")[0]
        path.write_bytes(self._npy_bytes(self.pca_cubes[0]))
        with self.assertRaisesRegex(ValueError, "NPZ archive"):
            HyperspectralDataset(self.dataset_dir, "train")[0]
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            HyperspectralDataset(self.dataset_dir, "train")[0]

    def test_bad_transform_shapes_and_values_are_rejected_for_both_representations(self):
        invalid = [
            ("scaler_mean", np.zeros(2)), ("scaler_mean", np.zeros((1, 3))),
            ("scaler_scale", np.ones(2)), ("pca_mean", np.zeros(2)),
            ("pca_components", np.zeros((3, 2))), ("scaler_scale", np.zeros(3)),
            ("scaler_scale", -np.ones(3)), ("scaler_scale", np.full(3, 1e-300)),
            ("scaler_mean", np.full(3, 1e300)), ("scaler_scale", np.full(3, 1e300)),
            ("scaler_mean", np.array(["a", "b", "c"])),
            ("scaler_mean", np.ones(3, dtype=complex)),
            ("scaler_scale", np.ones(3, dtype=bool)),
        ]
        for name in ["scaler_mean", "scaler_scale", "pca_mean", "pca_components"]:
            for value in [np.nan, np.inf]:
                invalid.append((name, np.full_like(self.transforms[name], value)))
        for name, value in invalid:
            self._write_transforms(dict(self.transforms, **{name: value}))
            for representation in ["pca", "normalized"]:
                with self.subTest(name=name, value=value, representation=representation):
                    with self.assertRaises(ValueError):
                        HyperspectralDataset(self.dataset_dir, "train", representation, self.source)

    def test_missing_transform_arrays_and_file_are_rejected(self):
        for name in ["scaler_mean", "scaler_scale", "pca_mean", "pca_components"]:
            with self.subTest(name=name):
                self._write_transforms({key: value for key, value in self.transforms.items() if key != name})
                with self.assertRaisesRegex(ValueError, f"missing arrays: {name}"):
                    HyperspectralDataset(self.dataset_dir, "train")
        (self.dataset_dir / "transforms.npz").unlink()
        with self.assertRaises(FileNotFoundError):
            HyperspectralDataset(self.dataset_dir, "train")

    def test_extra_transform_fields_are_ignored_without_loading_pickle(self):
        transforms = dict(self.transforms, ignored=np.array([{"unused": True}], dtype=object))
        self._write_transforms(transforms)
        self.assertEqual(HyperspectralDataset(self.dataset_dir, "train")[0]["target"].item(), 0)
        self.assertEqual(self._normalized_dataset()[0]["target"].item(), 0)

    def test_metadata_shapes_and_storage_are_validated(self):
        invalid = []
        for key in ["normalized_shape_chw", "pca_shape_chw"]:
            for value in [None, [], [3, 2], [3, 2, 0], [3, -2, 3], [3.0, 2, 3], [True, 2, 3]]:
                invalid.append((key, value))
        invalid.extend([("pca_shape_chw", [2, 4, 3]), ("pca_storage", "npy"),
                        ("normalization_storage", "per_image")])
        for key, value in invalid:
            with self.subTest(key=key, value=value):
                self._write_metadata(dict(self.metadata, **{key: value}))
                with self.assertRaises(ValueError):
                    HyperspectralDataset(self.dataset_dir, "train")
        self._write_metadata([])
        with self.assertRaisesRegex(ValueError, "JSON object"):
            HyperspectralDataset(self.dataset_dir, "train")

    def test_pca_paths_cannot_escape_dataset_directory(self):
        invalid = ["", None, "../outside.npz", "pca/../../outside.npz", "..\\outside.npz",
                   "C:\\outside.npz", "C:outside.npz", "\\\\server\\share\\cube.npz",
                   "/outside.npz", "\\outside.npz", str(self.root / "outside.npz")]
        for relative in invalid:
            with self.subTest(path=relative):
                self.rows[0]["pca_file"] = relative
                self._write_manifest()
                with self.assertRaisesRegex(ValueError, "relative"):
                    HyperspectralDataset(self.dataset_dir, "train")

    def test_pca_symlink_cannot_escape_dataset_directory(self):
        outside = self.root / "outside.npz"
        np.savez(outside, cube=self.pca_cubes[0])
        link = self.dataset_dir / "pca" / "link.npz"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"File symlinks unavailable: {error}")
        self.rows[0]["pca_file"] = "pca/link.npz"
        self._write_manifest()
        with self.assertRaisesRegex(ValueError, "inside dataset_dir"):
            HyperspectralDataset(self.dataset_dir, "train")

    def test_invalid_splits_representations_and_source_arguments_are_rejected(self):
        for split in ["", "test", "excluded", "TRAIN", None, []]:
            with self.subTest(split=split):
                with self.assertRaisesRegex(ValueError, "Invalid split"):
                    HyperspectralDataset(self.dataset_dir, split)
        for representation in ["", "raw", "PCA", None, []]:
            with self.subTest(representation=representation):
                with self.assertRaisesRegex(ValueError, "representation"):
                    HyperspectralDataset(self.dataset_dir, "train", representation)
        with self.assertRaisesRegex(ValueError, "source_zip is required"):
            HyperspectralDataset(self.dataset_dir, "train", "normalized")
        with self.assertRaises(FileNotFoundError):
            HyperspectralDataset(self.dataset_dir, "train", "normalized", self.root / "missing.zip")

    def test_dataloader_batches_images_scalar_targets_and_ids_including_final_partial_batch(self):
        for representation, channels in [("pca", 2), ("normalized", 3)]:
            with self.subTest(representation=representation):
                loader = create_dataloader(self.dataset_dir, "train", representation, self.source,
                                           batch_size=2, shuffle=False)
                batches = list(loader)
                self.assertEqual(len(batches), 2)
                self.assertEqual(batches[0]["image"].shape, (2, channels, 2, 3))
                self.assertEqual(batches[1]["image"].shape, (1, channels, 2, 3))
                self.assertEqual(batches[0]["image"].dtype, torch.float32)
                self.assertEqual(batches[0]["target"].shape, (2,))
                self.assertEqual(batches[0]["target"].dtype, torch.float32)
                self.assertEqual(batches[0]["target"].tolist(), [0, 25.5])
                self.assertEqual(batches[1]["target"].tolist(), [100])
                self.assertEqual(batches[0]["sample_id"], ["sample0.npy", "sample1.npy"])

    def test_dataloader_default_shuffle_and_explicit_overrides(self):
        for split in ["train", "validation", "internal_test", "competition_test"]:
            with self.subTest(split=split):
                loader = create_dataloader(self.dataset_dir, split)
                self.assertIsInstance(loader.sampler, RandomSampler if split == "train" else SequentialSampler)
                self.assertEqual(loader.batch_size, 8)
                self.assertEqual(loader.num_workers, 0)
                self.assertEqual(loader.generator.initial_seed(), 42)
        self.assertIsInstance(create_dataloader(self.dataset_dir, "train", shuffle=False).sampler, SequentialSampler)
        self.assertIsInstance(create_dataloader(self.dataset_dir, "validation", shuffle=True).sampler, RandomSampler)

    def test_dataloader_shuffle_is_reproducible_with_independent_seeded_generators(self):
        first = create_dataloader(self.dataset_dir, "train", batch_size=2, seed=123)
        torch.manual_seed(999)
        second = create_dataloader(self.dataset_dir, "train", batch_size=2, seed=123)
        for epoch in range(2):
            with self.subTest(epoch=epoch):
                first_ids = [sample_id for batch in first for sample_id in batch["sample_id"]]
                second_ids = [sample_id for batch in second for sample_id in batch["sample_id"]]
                self.assertEqual(first_ids, second_ids)
                self.assertCountEqual(first_ids, ["sample0.npy", "sample1.npy", "sample2.npy"])

    def test_dataloader_competition_batches_omit_targets(self):
        for representation in ["pca", "normalized"]:
            with self.subTest(representation=representation):
                batch = next(iter(create_dataloader(self.dataset_dir, "competition_test", representation, self.source)))
                self.assertEqual(set(batch), {"image", "sample_id"})
                self.assertEqual(batch["sample_id"], ["sample5.npy"])

    def test_dataloader_parameter_guards(self):
        invalid = {
            "batch_size": [0, -1, 1.5, True, None],
            "num_workers": [-1, 0.5, False, None],
            "seed": [True, 1.5, "42", None, -(2 ** 63) - 1, 2 ** 64],
            "shuffle": [0, 1, "yes", []],
        }
        for name, values in invalid.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    with self.assertRaisesRegex(ValueError, name):
                        create_dataloader(self.dataset_dir, "train", **{name: value})

    def test_normalized_dataloader_supports_spawned_workers(self):
        loader = create_dataloader(self.dataset_dir, "train", "normalized", self.source,
                                   batch_size=2, num_workers=1, shuffle=False)
        loader.multiprocessing_context = "spawn"
        batches = list(loader)
        self.assertEqual([sample_id for batch in batches for sample_id in batch["sample_id"]],
                         ["sample0.npy", "sample1.npy", "sample2.npy"])
        np.testing.assert_array_equal(batches[0]["image"][0].numpy(), self._expected_normalized(0))
        self.assertEqual(batches[0]["target"].tolist(), [0, 25.5])


if __name__ == "__main__":
    unittest.main()
