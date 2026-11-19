import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile

import numpy as np

from data_pipeline.yellow_rust.ingestion.inspect_dataset import (
    PIPELINE_ROOT,
    array_header,
    band_records,
    inspect_archive,
    measure_array,
    new_band_totals,
    run_inspection,
    sha256_file,
)


def npy_bytes(array):
    output = BytesIO()
    np.save(output, array, allow_pickle=False)
    return output.getvalue()


def csv_bytes(columns, rows):
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(columns)
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


class InspectDatasetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=PIPELINE_ROOT / "tests")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def make_archive(
        self, payloads, train_rows, test_rows, compression=zipfile.ZIP_STORED,
    ):
        path = self.root / "fixture.zip"
        with zipfile.ZipFile(path, "x", compression=compression) as archive:
            archive.writestr("train.csv", csv_bytes(["id", "label"], train_rows))
            archive.writestr("test.csv", csv_bytes(["id"], test_rows))
            for identifier, payload in payloads.items():
                archive.writestr(f"ot/ot/{identifier}", payload)
        return path

    def test_real_statistics_match_numpy_and_source_is_unchanged(self):
        first = np.arange(24, dtype=np.uint16).reshape(2, 4, 3)
        second = np.full((2, 2, 3), 2, dtype=np.uint16)
        source = self.make_archive(
            {"a.npy": npy_bytes(first), "b.npy": npy_bytes(second)},
            [("a.npy", "0")], [("b.npy",)],
        )
        before = sha256_file(source)
        report, records, bands = inspect_archive(source)
        flat = np.concatenate([first.reshape(-1, 3), second.reshape(-1, 3)])
        np.testing.assert_allclose([band["mean"] for band in bands], flat.mean(axis=0))
        np.testing.assert_allclose([band["std"] for band in bands], flat.std(axis=0))
        self.assertEqual(report["quality"]["readable_measurements"], flat.size)
        self.assertEqual(records[0]["label_raw"], "0")
        self.assertEqual(sha256_file(source), before)
        self.assertTrue(report["source"]["unchanged"])
        self.assertEqual(report["arrays"]["errors"], 0)

    def test_blank_duplicates_conflicting_labels_and_official_overlap(self):
        payload = npy_bytes(np.zeros((2, 2, 3), dtype=np.uint16))
        source = self.make_archive(
            {name: payload for name in ("a.npy", "b.npy", "c.npy")},
            [("a.npy", "0"), ("b.npy", "100")], [("c.npy",)],
        )
        report, records, _ = inspect_archive(source)
        self.assertEqual(report["quality"]["all_zero_arrays"], 3)
        self.assertEqual(report["duplicates"]["conflicting_label_groups"], 1)
        self.assertEqual(report["duplicates"]["cross_official_split_groups"], 1)
        self.assertEqual(report["quality"]["all_zero_pixels"], 12)
        self.assertTrue(all(row["constant_band_count"] == 3 for row in records))
        self.assertFalse(report["decisions"]["model_ready"])

    def test_truncated_array_does_not_stop_other_arrays(self):
        payload = npy_bytes(np.ones((2, 2, 3), dtype=np.uint16))
        source = self.make_archive(
            {"a.npy": payload[:-2], "b.npy": payload},
            [("a.npy", "3")], [("b.npy",)],
        )
        report, records, _ = inspect_archive(source)
        self.assertEqual(report["arrays"]["errors"], 1)
        self.assertEqual(report["arrays"]["readable"], 1)
        self.assertIn("payload size mismatch", records[0]["error"])
        self.assertEqual(report["quality"]["readable_pixels"], 4)
        self.assertEqual(report["arrays"]["error_details"][0]["id"], "a.npy")

    def test_nonfinite_and_negative_values_are_reported_not_replaced(self):
        array = np.array([[[np.nan, np.inf, -1.0], [np.nan, -np.inf, 2.0]]])
        source = self.make_archive(
            {"a.npy": npy_bytes(array), "b.npy": npy_bytes(array)},
            [("a.npy", "unknown")], [("b.npy",)],
        )
        report, records, bands = inspect_archive(source)
        self.assertEqual(report["quality"]["nan_count"], 4)
        self.assertEqual(report["quality"]["inf_count"], 4)
        self.assertEqual(bands[0]["finite"], 0)
        self.assertIsNone(bands[0]["mean"])
        self.assertEqual(records[0]["label_raw"], "unknown")
        self.assertFalse(report["labels"]["all_numeric_finite"])
        json.dumps(report, allow_nan=False)
        json.dumps(bands, allow_nan=False)

    def test_channel_inconsistency_is_not_hidden(self):
        source = self.make_archive(
            {
                "a.npy": npy_bytes(np.ones((2, 2, 3), dtype=np.uint16)),
                "b.npy": npy_bytes(np.ones((2, 2, 4), dtype=np.uint16)),
            }, [("a.npy", "1")], [("b.npy",)],
        )
        report, _, bands = inspect_archive(source)
        self.assertFalse(report["arrays"]["channel_count_consistent"])
        self.assertEqual(len(bands), 7)

    def test_missing_unlisted_and_overlap_ids_are_reported(self):
        payload = npy_bytes(np.ones((2, 2, 3), dtype=np.uint16))
        source = self.make_archive(
            {"a.npy": payload, "extra.npy": payload},
            [("a.npy", "5"), ("missing.npy", "6")], [("a.npy",)],
        )
        report, _, _ = inspect_archive(source)
        self.assertEqual(report["labels"]["missing_arrays"], ["missing.npy"])
        self.assertEqual(report["labels"]["unlisted_arrays"], ["extra.npy"])
        self.assertEqual(report["labels"]["official_id_overlap"], ["a.npy"])

    def test_duplicate_manifest_ids_fail(self):
        source = self.make_archive(
            {}, [("a.npy", "1"), ("a.npy", "2")], [("b.npy",)],
        )
        with self.assertRaisesRegex(ValueError, "duplicate sample IDs"):
            inspect_archive(source)

    def test_missing_label_fails(self):
        source = self.make_archive({}, [("a.npy", "")], [("b.npy",)])
        with self.assertRaisesRegex(ValueError, "missing or extra fields"):
            inspect_archive(source)

    def test_object_and_rank_two_arrays_are_rejected(self):
        object_payload = BytesIO()
        np.save(object_payload, np.array([[[object()]]], dtype=object))
        with self.assertRaisesRegex(ValueError, "Unsupported measurement dtype"):
            array_header(object_payload.getvalue())
        with self.assertRaisesRegex(ValueError, "rank-3"):
            array_header(npy_bytes(np.ones((2, 2))))

    def test_boolean_dimensions_are_rejected(self):
        payload = BytesIO()
        np.lib.format.write_array_header_1_0(payload, {
            "descr": "<u2", "fortran_order": False, "shape": (True, 2, 3),
        })
        payload.write(bytes(12))
        with self.assertRaisesRegex(ValueError, "rank-3"):
            array_header(payload.getvalue())

    def test_deflate_corruption_is_recorded_without_stopping(self):
        payload = npy_bytes(np.ones((2, 2, 3), dtype=np.uint16))
        source = self.make_archive(
            {"a.npy": payload, "b.npy": payload},
            [("a.npy", "1")], [("b.npy",)], zipfile.ZIP_DEFLATED,
        )
        with zipfile.ZipFile(source) as archive:
            offset = archive.getinfo("ot/ot/a.npy").header_offset
        contents = bytearray(source.read_bytes())
        name_length, extra_length = struct.unpack_from(
            "<HH", contents, offset + 26,
        )
        contents[offset + 30 + name_length + extra_length] |= 0b110
        source.write_bytes(contents)
        report, records, _ = inspect_archive(source)
        self.assertEqual(report["arrays"]["errors"], 1)
        self.assertEqual(report["arrays"]["readable"], 1)
        self.assertIn("invalid block type", records[0]["error"])

    def test_nearly_constant_high_value_variance_is_preserved(self):
        count = 44597247
        totals = new_band_totals(1)
        totals["finite"][0] = count
        totals["mean"][0] = 65534
        totals["min"][0] = 65534
        totals["max"][0] = 65534
        measure_array(np.array([[[65535]]], dtype=np.uint16), totals)
        band = band_records({1: totals})[0]
        expected = np.sqrt(count) / (count + 1)
        self.assertAlmostEqual(band["std"], expected, places=14)
        self.assertGreater(band["std"], 0)

    def test_nonfinite_band_is_not_flagged_as_globally_constant(self):
        totals = new_band_totals(1)
        measure_array(np.array([[[5.0], [np.nan], [np.inf]]]), totals)
        band = band_records({1: totals})[0]
        self.assertFalse(band["globally_constant"])
        self.assertEqual(band["constant_arrays"], 0)

    def test_output_is_scoped_and_existing_reports_are_never_overwritten(self):
        payload = npy_bytes(np.ones((2, 2, 3), dtype=np.uint16))
        source = self.make_archive(
            {"a.npy": payload, "b.npy": payload},
            [("a.npy", "1")], [("b.npy",)],
        )
        output_dir = self.root / "results"
        report = run_inspection(source, output_dir)
        self.assertTrue(report["source"]["unchanged"])
        self.assertEqual(
            {path.name for path in output_dir.iterdir()},
            {"inspection.json", "arrays.csv", "bands.csv"},
        )
        with self.assertRaises(FileExistsError):
            run_inspection(source, output_dir)
        with self.assertRaisesRegex(ValueError, "must stay inside"):
            run_inspection(source, PIPELINE_ROOT.parent / "forbidden-output")
        with (output_dir / "arrays.csv").open(newline="", encoding="utf-8") as saved:
            self.assertEqual(len(list(csv.DictReader(saved))), 2)
        saved_report = json.loads(
            (output_dir / "inspection.json").read_text(encoding="utf-8")
        )
        self.assertEqual(saved_report, report)


if __name__ == "__main__":
    unittest.main()
