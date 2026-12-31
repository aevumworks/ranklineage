import unittest
from least_squares_endpoint import stationarity


class LeastSquaresEndpointTest(unittest.TestCase):
    def test_exact_nonzero_residual_optimum(self):
        self.assertTrue(stationarity([[1], [1]], [1, 3], ["2"], tolerance="0")["stationary_within_tolerance"])
        self.assertFalse(stationarity([[1], [1]], [1, 3], ["1"], tolerance="0")["stationary_within_tolerance"])

    def test_intercept_gradient_checked_separately(self):
        self.assertTrue(stationarity([[-1], [1]], [1, 3], ["1"], intercept="2", tolerance="0")["stationary_within_tolerance"])
        self.assertEqual(stationarity([[-1], [1]], [1, 3], ["1"], intercept="1", tolerance="0")["failed_gradient_indices"], [1])

    def test_normalized_threshold_and_rank_deficiency(self):
        a = [[1000000, 1000000], [2000000, 2000000]]
        y = [1000000, 2000000]
        self.assertTrue(stationarity(a, y, ["0.5", "0.5"], tolerance="0")["stationary_within_tolerance"])
        self.assertTrue(stationarity(a, y, ["1", "0"], tolerance="0")["stationary_within_tolerance"])
        self.assertTrue(stationarity(a, y, ["1.000000001", "0"])["stationary_within_tolerance"])
        self.assertFalse(stationarity(a, y, ["1.01", "0"])["stationary_within_tolerance"])

    def test_reject_invalid(self):
        for rows, y, beta in [([], [], ["1"]), ([[1]], [True], ["1"]), ([[1, 2]], [1], ["1"]),
                              ([[1]], [1], ["nan"]), ([[1]], [1], ["1e999999"]), ([[1.0]], [1], ["1"])]:
            with self.subTest(rows=rows, beta=beta), self.assertRaises(ValueError):
                stationarity(rows, y, beta)


if __name__ == "__main__":
    unittest.main()
