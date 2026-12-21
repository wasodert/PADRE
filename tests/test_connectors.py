import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

from padre.connectors import CSVMeasurementSource, load_system, write_system
from padre.contracts import SystemSpec
from padre.engine import fit_error_model, reconcile


class ConnectorTests(unittest.TestCase):
    def setUp(self):
        self.system = SystemSpec("s", ("a", "b", "c"), ("u",) * 3, ("x", "y"),
                                 np.array([[1, 0], [0, 1], [1, 1]]), np.ones(3))

    def test_json_and_csv_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            model_path = Path(directory) / "system.json"
            write_system(self.system, model_path)
            loaded = load_system(model_path)
            np.testing.assert_allclose(loaded.matrix, self.system.matrix)
            data = Path(directory) / "data.csv"
            with data.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["window_id", *self.system.channels])
                writer.writerow(["w1", 1, 2, 3])
                writer.writerow(["w1", 1.1, 2, 3.2])
                writer.writerow(["w2", 2, 3, 5])
            windows = list(CSVMeasurementSource(data, loaded).iter_windows())
            self.assertEqual(len(windows), 2)
            self.assertEqual(windows[0].values.shape, (2, 3))
            self.assertEqual(reconcile(loaded, windows[1],
                                       fit_error_model(loaded, "wls", None)).status, "OK")

    def test_invalid_reading_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            path.write_text("window_id,a,b,c\nw1,1,2,nan\n")
            with self.assertRaisesRegex(ValueError, "finite"):
                list(CSVMeasurementSource(path, self.system).iter_windows())


if __name__ == "__main__":
    unittest.main()
