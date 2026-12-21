import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from padre import benchmark
from padre.contracts import MeasurementBatch, SystemSpec


class BenchmarkTests(unittest.TestCase):
    def test_benchmark_replays_and_keeps_truth_outside_controller(self):
        calls = []
        original = benchmark.ConservativePolicy.choose

        def observe(self, system, batch, calibration, candidates):
            assert isinstance(system, SystemSpec)
            assert isinstance(batch, MeasurementBatch)
            assert not hasattr(batch, "truth")
            calls.append(batch.window_id)
            return original(self, system, batch, calibration, candidates)

        with tempfile.TemporaryDirectory() as directory, patch.object(
                benchmark.ConservativePolicy, "choose", observe):
            root = Path(directory)
            config = {"schema_version": "padre.benchmark.v1", "root_seed": 12,
                      "scenarios": [{"name": "normal", "n_calibration": 20,
                                     "windows": 3, "repeats": 3, "sessions": 2}]}
            spec = root / "spec.json"
            spec.write_text(json.dumps(config))
            first = benchmark.run_benchmark(spec, root / "one")
            second = benchmark.run_benchmark(spec, root / "two")
            self.assertEqual(len(calls), 12)
            for filename in ("case_metrics.csv", "decisions.csv", "summary.csv", "ground_truth.csv"):
                self.assertEqual((first / filename).read_bytes(), (second / filename).read_bytes())
            with (first / "summary.csv").open() as stream:
                summary = list(csv.DictReader(stream))
            self.assertEqual({row["method"] for row in summary},
                             {"wls", "gls", "huber", "conservative"})
            self.assertTrue(all(row["coverage"] == "1.0" for row in summary))

    def test_existing_benchmark_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "already-there"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                benchmark.run_benchmark("configs/quickstart.json", output)


if __name__ == "__main__":
    unittest.main()
