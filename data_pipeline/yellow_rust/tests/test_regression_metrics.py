"""Synthetic-only checks; fixtures and CLI reports stay in yellow_rust/tests."""

import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from data_pipeline.yellow_rust.evaluation.regression_metrics import (
    evaluate_prediction_file,
    regression_metrics,
)
from data_pipeline.yellow_rust.ingestion.inspect_dataset import PIPELINE_ROOT


MANIFEST_COLUMNS = (
    "id", "member", "label_raw", "official_manifest", "quality_status",
    "quality_reason", "exact_group", "partition", "npy_sha256", "pca_file",
)


class RegressionMetricsTests(unittest.TestCase):
    def test_known_metric_answers_and_json_types(self):
        result = regression_metrics([3, -0.5, 2, 7], [2.5, 0, 2, 8])
        self.assertEqual(set(result), {
            "mae", "rmse", "r2", "median_absolute_error", "sample_count",
        })
        self.assertAlmostEqual(result["mae"], 0.5)
        self.assertAlmostEqual(result["rmse"], math.sqrt(0.375))
        self.assertAlmostEqual(result["r2"], 1 - 1.5 / 29.1875)
        self.assertAlmostEqual(result["median_absolute_error"], 0.5)
        self.assertEqual(result["sample_count"], 4)
        self.assertIs(type(result["sample_count"]), int)
        for key in ("mae", "rmse", "r2", "median_absolute_error"):
            self.assertIs(type(result[key]), float)
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_perfect_nonconstant_predictions(self):
        self.assertEqual(regression_metrics([0, 20, 100], [0, 20, 100]), {
            "mae": 0.0, "rmse": 0.0, "r2": 1.0,
            "median_absolute_error": 0.0, "sample_count": 3,
        })

    def test_constant_targets_have_null_r2_even_when_perfect(self):
        for targets, predictions in (
            ([0, 0], [0, 0]), ([4, 4, 4], [4, 4, 4]),
            ([4, 4, 4], [1, 2, 3]),
        ):
            with self.subTest(targets=targets, predictions=predictions):
                result = regression_metrics(targets, predictions)
                self.assertIsNone(result["r2"])
                self.assertIn('"r2": null', json.dumps(result, allow_nan=False))

    def test_single_sample_has_errors_but_null_r2(self):
        self.assertEqual(regression_metrics([0], [3]), {
            "mae": 3.0, "rmse": 3.0, "r2": None,
            "median_absolute_error": 3.0, "sample_count": 1,
        })

    def test_negative_r2_is_not_replaced(self):
        self.assertAlmostEqual(regression_metrics([0, 1], [10, 10])["r2"], -361)

    def test_median_for_odd_and_even_sample_counts(self):
        for errors, expected in (([1, 2, 90], 2), ([1, 2, 8, 9], 5)):
            with self.subTest(errors=errors):
                result = regression_metrics(np.zeros(len(errors)), errors)
                self.assertAlmostEqual(result["median_absolute_error"], expected)

    def test_rejects_invalid_inputs_on_either_side(self):
        invalid = (
            None, [], 1, [[0, 1]], [[0], [1]], [[[0, 1]]], [[0], [1, 2]],
            [None, 1], [np.nan, 1], [np.inf, 1], [-np.inf, 1],
            ["0", "1"], ["bad", "1"], [0j, 1j], [False, True],
            np.array([0, 1], dtype=object),
            np.ma.array([0, 1], mask=[False, True]),
        )
        for values in invalid:
            for side in ("targets", "predictions"):
                with self.subTest(values=repr(values), side=side):
                    arguments = {"targets": [0, 1], "predictions": [0, 1]}
                    arguments[side] = values
                    with self.assertRaises(ValueError):
                        regression_metrics(**arguments)

    def test_rejects_unequal_lengths_without_broadcasting(self):
        with self.assertRaisesRegex(ValueError, "equally sized"):
            regression_metrics([0, 1], [0])

    def test_no_range_restriction_clipping_or_input_mutation(self):
        targets = np.array([-10, 110], dtype=np.int16)
        predictions = np.array([-20, 120], dtype=np.float32)
        original_targets, original_predictions = targets.copy(), predictions.copy()
        result = regression_metrics(targets, predictions)
        self.assertAlmostEqual(result["mae"], 10)
        self.assertAlmostEqual(result["rmse"], 10)
        self.assertAlmostEqual(result["r2"], 1 - 200 / 7200)
        np.testing.assert_array_equal(targets, original_targets)
        np.testing.assert_array_equal(predictions, original_predictions)

    def test_large_and_small_finite_values_avoid_square_overflow_underflow(self):
        for scale in (1e200, 1e-200):
            with self.subTest(scale=scale):
                result = regression_metrics([0, scale], [0, 0])
                self.assertAlmostEqual(result["mae"] / scale, 0.5)
                self.assertAlmostEqual(result["rmse"] / scale, math.sqrt(0.5))
                self.assertAlmostEqual(result["r2"], -1)
                json.dumps(result, allow_nan=False)

    def test_unrepresentable_errors_raise_instead_of_returning_infinity(self):
        with self.assertRaisesRegex(ValueError, "finite float64 range"):
            regression_metrics([1e308, 1e308], [-1e308, -1e308])


class PredictionFileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(
            prefix="regression_fixture_", dir=PIPELINE_ROOT / "tests",
        )
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sequence = 0

    def _next_path(self, name):
        self.sequence += 1
        return self.root / f"{self.sequence}_{name}"

    def _rows(self):
        specifications = (
            ("zero.npy", "0", "internal_test", "accepted", "train.csv"),
            ("full.npy", "100", "internal_test", "accepted", "train.csv"),
            ("val-a.npy", "25", "validation", "accepted", "train.csv"),
            ("val-b.npy", "75", "validation", "accepted", "train.csv"),
            ("train.npy", "50", "train", "accepted", "train.csv"),
            ("bad.npy", "", "internal_test", "rejected", "train.csv"),
            ("competition.npy", "", "competition_test", "accepted", "test.csv"),
        )
        return [
            {
                "id": identifier, "member": f"synthetic/{identifier}",
                "label_raw": label, "official_manifest": official,
                "quality_status": status, "quality_reason": "",
                "exact_group": identifier, "partition": partition,
                "npy_sha256": "synthetic-unused", "pca_file": "",
            }
            for identifier, label, partition, status, official in specifications
        ]

    def _write_csv(self, path, columns, rows):
        with path.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(columns)
            writer.writerows(rows)
        return path

    def _dataset(self, rows=None, columns=MANIFEST_COLUMNS):
        path = self._next_path("dataset")
        path.mkdir()
        if rows is None:
            rows = self._rows()
        self._write_csv(path / "sample_manifest.csv", columns,
                        ([row[column] for column in columns] for row in rows))
        return path

    def _predictions(self, rows=None, columns=("id", "prediction")):
        if rows is None:
            rows = [("full.npy", "110"), ("zero.npy", "-10")]
        return self._write_csv(self._next_path("predictions.csv"), columns, rows)

    def _cli(self, dataset, predictions, output, split=None):
        command = [
            sys.executable, "-B", "-m",
            "data_pipeline.yellow_rust.evaluation.regression_metrics",
            "--dataset-dir", str(dataset), "--predictions", str(predictions),
            "--output", str(output),
        ]
        if split is not None:
            command.extend(["--split", split])
        return subprocess.run(
            command, cwd=PIPELINE_ROOT.parents[1], capture_output=True,
            text=True, check=False,
        )

    def test_shuffled_id_join_preserves_zero_and_unclipped_predictions(self):
        dataset, predictions = self._dataset(), self._predictions()
        inputs = (dataset / "sample_manifest.csv", predictions)
        before = [path.read_bytes() for path in inputs]
        report = evaluate_prediction_file(dataset, predictions)
        self.assertEqual(report["split"], "internal_test")
        self.assertEqual(report["metrics"]["sample_count"], 2)
        for key in ("mae", "rmse", "median_absolute_error"):
            self.assertAlmostEqual(report["metrics"][key], 10)
        self.assertAlmostEqual(report["metrics"]["r2"], 0.96)
        self.assertEqual([path.read_bytes() for path in inputs], before)
        self.assertEqual(
            evaluate_prediction_file(self._dataset(list(reversed(self._rows()))),
                                     predictions), report,
        )
        json.dumps(report, allow_nan=False)

    def test_validation_partition_is_scored_independently(self):
        predictions = self._predictions([("val-b.npy", 75), ("val-a.npy", 25)])
        report = evaluate_prediction_file(self._dataset(), predictions, "validation")
        self.assertEqual(report["split"], "validation")
        self.assertEqual(report["metrics"]["sample_count"], 2)
        self.assertEqual(report["metrics"]["mae"], 0)
        self.assertEqual(report["metrics"]["r2"], 1)

    def test_unscorable_splits_rejected_before_reading_inputs(self):
        for split in ("competition_test", "train", "training", "unknown", ""):
            with self.subTest(split=split):
                with self.assertRaisesRegex(ValueError, "Only validation and internal_test"):
                    evaluate_prediction_file(self.root / "absent", self.root / "absent.csv", split)

    def test_missing_extra_duplicate_and_ineligible_prediction_ids(self):
        dataset = self._dataset()
        base = [("zero.npy", 0), ("full.npy", 100)]
        cases = [
            ([], "missing="), (base[:1], "missing="),
            (base + [("zero.npy", 1)], "duplicate sample ID"),
        ]
        for identifier in ("unknown.npy", "bad.npy", "train.npy", "val-a.npy", "competition.npy"):
            cases.append((base + [(identifier, 0)], "extra="))
        for rows, message in cases:
            with self.subTest(rows=rows):
                with self.assertRaisesRegex(ValueError, message):
                    evaluate_prediction_file(dataset, self._predictions(rows))

    def test_ids_are_not_trimmed_or_case_normalized(self):
        dataset = self._dataset()
        for identifier in ("ZERO.npy", " zero.npy", "zero.npy "):
            with self.subTest(identifier=identifier):
                predictions = self._predictions([(identifier, 0), ("full.npy", 100)])
                with self.assertRaisesRegex(ValueError, "coverage mismatch"):
                    evaluate_prediction_file(dataset, predictions)

    def test_duplicate_manifest_ids_rejected_even_across_partitions(self):
        rows = self._rows()
        rows.append({**rows[0], "partition": "train"})
        with self.assertRaisesRegex(ValueError, "duplicate sample ID"):
            evaluate_prediction_file(self._dataset(rows), self._predictions())

    def test_empty_or_no_accepted_partition_is_rejected(self):
        for rows in ([], [row for row in self._rows() if row["id"] not in ("zero.npy", "full.npy")]):
            with self.subTest(rows=rows):
                with self.assertRaisesRegex(ValueError, "No accepted samples"):
                    evaluate_prediction_file(self._dataset(rows), self._predictions())

    def test_selected_unlabeled_ids_are_not_filled_or_dropped(self):
        for raw in ("", " ", None):
            with self.subTest(label=raw):
                rows = self._rows()
                rows[0]["label_raw"] = raw
                with self.assertRaisesRegex(ValueError, "unlabeled"):
                    evaluate_prediction_file(self._dataset(rows), self._predictions())

    def test_official_test_sample_cannot_be_scored_with_an_invented_label(self):
        rows = self._rows()
        rows[0]["official_manifest"] = "test.csv"
        with self.assertRaisesRegex(ValueError, "not an officially labeled"):
            evaluate_prediction_file(self._dataset(rows), self._predictions())

    def test_invalid_nonfinite_and_out_of_range_labels_rejected(self):
        for raw in ("NaN", "inf", "-inf", "1e309", "None", "unknown", "-0.01", "100.01"):
            with self.subTest(label=raw):
                rows = self._rows()
                rows[0]["label_raw"] = raw
                with self.assertRaises(ValueError):
                    evaluate_prediction_file(self._dataset(rows), self._predictions())

    def test_invalid_and_nonfinite_predictions_rejected(self):
        dataset = self._dataset()
        for raw in ("", " ", "NaN", "inf", "-inf", "1e309", "None", "unknown"):
            with self.subTest(prediction=raw):
                predictions = self._predictions([("zero.npy", raw), ("full.npy", 100)])
                with self.assertRaisesRegex(ValueError, "finite numeric"):
                    evaluate_prediction_file(dataset, predictions)

    def test_prediction_csv_schema_and_row_shape_are_checked(self):
        dataset = self._dataset()
        for columns, rows in (
            (("id", "score"), []), (("id", "prediction", "extra"), []),
            (("id", "id"), []), (("id", "prediction"), [("zero.npy",)]),
            (("id", "prediction"), [("zero.npy", 0, 1)]),
            (("id", "prediction"), [("", 0)]),
        ):
            with self.subTest(columns=columns, rows=rows):
                with self.assertRaises(ValueError):
                    evaluate_prediction_file(dataset, self._predictions(rows, columns))

    def test_manifest_schema_missing_fields_and_blank_ids_rejected(self):
        with self.assertRaisesRegex(ValueError, "expected columns"):
            evaluate_prediction_file(self._dataset(columns=("id", "label_raw")),
                                     self._predictions())
        rows = self._rows()
        rows[0]["id"] = " "
        with self.assertRaisesRegex(ValueError, "missing sample ID"):
            evaluate_prediction_file(self._dataset(rows), self._predictions())
        dataset = self._next_path("malformed_dataset")
        dataset.mkdir()
        self._write_csv(dataset / "sample_manifest.csv", MANIFEST_COLUMNS, [("zero.npy",)])
        with self.assertRaisesRegex(ValueError, "missing or extra fields"):
            evaluate_prediction_file(dataset, self._predictions())

    def test_csv_column_order_is_not_significant(self):
        predictions = self._predictions([(100, "full.npy"), (0, "zero.npy")],
                                        ("prediction", "id"))
        report = evaluate_prediction_file(
            self._dataset(columns=tuple(reversed(MANIFEST_COLUMNS))), predictions,
        )
        self.assertEqual(report["metrics"]["mae"], 0)

    def test_cli_writes_json_once_and_refuses_overwrite(self):
        dataset, predictions = self._dataset(), self._predictions()
        output = self.root / "new_reports" / "metrics.json"
        first = self._cli(dataset, predictions, output)
        self.assertEqual(first.returncode, 0, first.stderr)
        original = output.read_bytes()
        self.assertEqual(json.loads(original), evaluate_prediction_file(dataset, predictions))
        second = self._cli(dataset, predictions, output)
        self.assertNotEqual(second.returncode, 0)
        self.assertIn("Refusing to overwrite", second.stderr)
        self.assertEqual(output.read_bytes(), original)

    def test_cli_validation_writes_null_r2_for_constant_targets(self):
        rows = self._rows()
        for row in rows:
            if row["partition"] == "validation":
                row["label_raw"] = "0"
        output = self.root / "constant.json"
        result = self._cli(
            self._dataset(rows), self._predictions([("val-a.npy", 0), ("val-b.npy", 0)]),
            output, "validation",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(report["split"], "validation")
        self.assertIsNone(report["metrics"]["r2"])
        self.assertEqual(report["metrics"]["mae"], 0)

    def test_cli_rejects_output_outside_yellow_rust(self):
        output = PIPELINE_ROOT.parent / f"{self.root.name}.json"
        self.assertFalse(output.exists())
        result = self._cli(self._dataset(), self._predictions(), output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must stay inside", result.stderr)
        self.assertFalse(output.exists())

    def test_cli_rejects_traversal_outside_yellow_rust(self):
        output = self.root / ".." / ".." / ".." / f"{self.root.name}.json"
        self.assertFalse(output.exists())
        result = self._cli(self._dataset(), self._predictions(), output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must stay inside", result.stderr)
        self.assertFalse(output.exists())

    def test_cli_rejects_competition_test_without_writing_report(self):
        output = self.root / "forbidden.json"
        result = self._cli(self._dataset(), self._predictions(), output, "competition_test")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid choice", result.stderr)
        self.assertFalse(output.exists())

    def test_cli_invalid_predictions_leave_no_report(self):
        output = self.root / "invalid.json"
        result = self._cli(self._dataset(), self._predictions([]), output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("coverage mismatch", result.stderr)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
