import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

import numpy as np

from data_pipeline.yellow_rust.ingestion.inspect_dataset import (
    PIPELINE_ROOT,
    analyze_labels,
    new_report_path,
    run_inspection,
    write_json_report,
)
from data_pipeline.yellow_rust.ingestion.inspect_metadata import inspect_metadata
from data_pipeline.yellow_rust.preprocessing.validate_data import validate_audit


class PipelineValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=PIPELINE_ROOT / "tests")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "fixture.zip"
        with zipfile.ZipFile(self.source, "x") as archive:
            for name, columns, rows in (
                ("train.csv", ["id", "label"], [("a.npy", "0"),
                                                ("b.npy", "100")]),
                ("test.csv", ["id"], [("c.npy",)]),
            ):
                stream = StringIO(newline="")
                writer = csv.writer(stream)
                writer.writerow(columns)
                writer.writerows(rows)
                archive.writestr(name, stream.getvalue())
            for index, name in enumerate(("a.npy", "b.npy", "c.npy")):
                stream = BytesIO()
                array = np.full((2, 2, 3), index, dtype=np.uint16)
                np.save(stream, array, allow_pickle=False)
                archive.writestr(f"ot/ot/{name}", stream.getvalue())
        self.audit_dir = self.root / "audit"

    def test_label_statistics_preserve_zero_and_original_values(self):
        rows = [{"id": "a.npy", "label": "0"},
                {"id": "b.npy", "label": "100"}]
        original = [dict(row) for row in rows]
        report = analyze_labels(rows)
        self.assertEqual(report["numeric_min"], 0)
        self.assertEqual(report["numeric_max"], 100)
        self.assertEqual(report["numeric_mean"], 50)
        self.assertEqual(report["numeric_std"], 50)
        self.assertEqual(report["std_ddof"], 0)
        self.assertEqual(report["zero_label_count"], 1)
        self.assertEqual(rows, original)
        self.assertIsNone(report["percentage_denominator"])
        self.assertIsNone(report["derived_target_representation"])

    def test_invalid_labels_are_reported_without_replacement(self):
        raw = ["NaN", "inf", "unknown", "-1", "101", "0"]
        rows = [{"id": str(index), "label": value}
                for index, value in enumerate(raw)]
        report = analyze_labels(rows)
        self.assertEqual(len(report["invalid_numeric_labels"]), 3)
        self.assertEqual(len(report["outside_percentage_range"]), 2)
        self.assertFalse(report["all_numeric_finite"])
        self.assertEqual(report["finite_numeric_count"], 3)
        self.assertEqual([row["label"] for row in rows], raw)
        json.dumps(report, allow_nan=False)

    def test_public_dates_do_not_become_per_sample_metadata(self):
        report = inspect_metadata(self.source)
        self.assertEqual(report["provenance"]["status"], "missing")
        self.assertFalse(report["provenance"]["verified_mapping_available"])
        self.assertEqual(report["split_status"]["status"], "blocked")
        self.assertIsNone(report["split_status"]["train_validation_test_counts"])
        self.assertFalse(report["public_description_not_sample_metadata"][
            "individual_sample_assignments_verified"
        ])
        self.assertFalse(report["forecasting_supported_by_available_evidence"])
        self.assertEqual(report["manifests"]["train.csv"]["rows"], 2)

    def test_additional_metadata_requires_review_not_assumed_provenance(self):
        with zipfile.ZipFile(self.source, "a") as archive:
            archive.writestr("provenance.csv", "id,plot_id\na.npy,fixture-plot\n")
        report = inspect_metadata(self.source)
        self.assertEqual(report["additional_non_array_members"],
                         ["provenance.csv"])
        self.assertEqual(report["provenance"]["status"], "unreviewed_metadata")
        self.assertFalse(report["split_status"]["splits_created"])

    def test_audit_validation_matches_source_but_blocks_model_readiness(self):
        run_inspection(self.source, self.audit_dir)
        report = validate_audit(self.source, self.audit_dir)
        self.assertTrue(report["audit_consistent"])
        self.assertTrue(all(report["audit_consistency_checks"].values()))
        self.assertEqual(report["real_data_checks"]["array_loading"][
            "readable"
        ], 3)
        self.assertEqual(report["real_data_checks"]["regression_labels"][
            "zero_labels_preserved"
        ], 1)
        self.assertIn("verified_group_overlap", report["not_run"])
        self.assertIn("normalized_output_finiteness", report["not_run"])
        self.assertFalse(report["model_ready"])
        self.assertFalse(report["member_1_fully_complete"])
        self.assertFalse(report["preprocessing_applied"])

    def test_tampered_audit_label_fails_consistency(self):
        run_inspection(self.source, self.audit_dir)
        path = self.audit_dir / "arrays.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            rows = list(reader)
            columns = reader.fieldnames
        rows[0]["label_raw"] = "99"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        report = validate_audit(self.source, self.audit_dir)
        self.assertFalse(report["audit_consistent"])
        self.assertFalse(report["audit_consistency_checks"][
            "original_labels_preserved"
        ])

    def test_changed_archive_rejects_stale_audit(self):
        run_inspection(self.source, self.audit_dir)
        with zipfile.ZipFile(self.source, "a") as archive:
            archive.writestr("new-metadata.txt", "Synthetic fixture update.")
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_audit(self.source, self.audit_dir)

    def test_reports_are_scoped_and_never_overwritten(self):
        path = self.root / "metadata.json"
        write_json_report(path, {"status": "blocked"})
        with self.assertRaises(FileExistsError):
            write_json_report(path, {"status": "changed"})
        with self.assertRaisesRegex(ValueError, "must stay inside"):
            new_report_path(PIPELINE_ROOT.parent / "forbidden.json")
        self.assertEqual(json.loads(path.read_text()), {"status": "blocked"})

    def test_metadata_cli_returns_explicit_blocked_exit_code(self):
        path = self.root / "metadata.json"
        result = subprocess.run(
            [sys.executable, "-B", "-m",
             "data_pipeline.yellow_rust.ingestion.inspect_metadata",
             "--source", str(self.source), "--output", str(path)],
            cwd=PIPELINE_ROOT.parents[1], capture_output=True, text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(path.read_text())["split_status"][
            "status"
        ], "blocked")

    def test_validation_cli_returns_blocked_not_success(self):
        run_inspection(self.source, self.audit_dir)
        path = self.root / "validation.json"
        result = subprocess.run(
            [sys.executable, "-B", "-m",
             "data_pipeline.yellow_rust.preprocessing.validate_data",
             "--source", str(self.source), "--audit-dir", str(self.audit_dir),
             "--output", str(path)],
            cwd=PIPELINE_ROOT.parents[1], capture_output=True, text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertTrue(json.loads(path.read_text())["audit_consistent"])
        self.assertFalse(json.loads(path.read_text())["member_1_fully_complete"])


if __name__ == "__main__":
    unittest.main()
