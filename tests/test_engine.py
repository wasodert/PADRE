import unittest

import numpy as np

from padre.contracts import MeasurementBatch, SystemSpec
from padre.engine import fit_error_model, reconcile


def small_system():
    return SystemSpec("balance", ("a", "b", "total"), ("u",) * 3,
                      ("a", "b"), np.array([[1, 0], [0, 1], [1, 1]]), np.ones(3))


class EngineTests(unittest.TestCase):
    def test_wls_is_weighted_projection_onto_constraint(self):
        system = small_system()
        y = np.array([1.2, 1.9, 3.3])
        result = reconcile(system, MeasurementBatch("w1", system.channels, y[None, :]),
                           fit_error_model(system, "wls", None))
        expected = system.matrix @ np.linalg.solve(system.matrix.T @ system.matrix,
                                                    system.matrix.T @ y)
        self.assertEqual(result.status, "OK")
        np.testing.assert_allclose(result.estimate, expected)
        self.assertAlmostEqual(result.estimate[2], sum(result.estimate[:2]))
        self.assertLess(result.normalized_constraint_error, 1e-12)

    def test_huber_resists_a_single_large_repeated_reading(self):
        system = small_system()
        y = np.tile([1., 2., 3.], (9, 1))
        y[0, 0] = 60.
        batch = MeasurementBatch("w2", system.channels, y)
        wls = reconcile(system, batch, fit_error_model(system, "wls", None))
        huber = reconcile(system, batch, fit_error_model(system, "huber", None))
        self.assertEqual(wls.status, "OK")
        self.assertEqual(huber.status, "OK")
        self.assertLess(np.linalg.norm(huber.estimate - [1, 2, 3]),
                        np.linalg.norm(wls.estimate - [1, 2, 3]))

    def test_unidentifiable_system_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "identifiable"):
            SystemSpec("bad", ("a", "b", "c"), ("u",) * 3, ("x", "y"),
                       np.ones((3, 2)), np.ones(3))

    def test_gls_requires_reference_errors(self):
        system = small_system()
        batch = MeasurementBatch("w3", system.channels, np.ones((2, 3)))
        result = reconcile(system, batch, fit_error_model(system, "gls", None))
        self.assertEqual(result.status, "INCOMPATIBLE")


if __name__ == "__main__":
    unittest.main()
