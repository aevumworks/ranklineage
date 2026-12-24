import unittest
from resolved_overlap import compare, unique_object


def report(resolved, no_generation=(), no_logs=()):
    return dict(resolved=list(resolved), no_generation=list(no_generation), no_logs=list(no_logs))


class OverlapTests(unittest.TestCase):
    def test_equal_counts_different_membership(self):
        result = compare(report(["a", "b", "c"]), report(["a", "b", "d"], ["e"]))
        self.assertEqual(result["left"]["resolved"], result["right"]["resolved"])
        self.assertEqual((result["both_resolved"], result["left_only_resolved"],
                          result["right_only_resolved"], result["resolved_membership_difference"]), (2, 1, 1, 2))
        self.assertEqual(result["jaccard"], "1/2")
        self.assertEqual(result["right"]["no_generation"], 1)
        self.assertNotIn("both_unsolved", result)

    def test_identity_order_and_empty_control(self):
        self.assertEqual(compare(report(["a", "b"]), report(["b", "a"]))["jaccard"], "1")
        self.assertIsNone(compare(report([]), report([]))["jaccard"])

    def test_duplicate_and_cross_category_refused(self):
        for bad in (report(["a", "a"]), report(["a"], ["a"]), report([1]), report([" "]), {"resolved": []}):
            with self.assertRaises(ValueError):
                compare(bad, report([]))
        with self.assertRaises(ValueError):
            unique_object([("resolved", []), ("resolved", [])])


if __name__ == "__main__":
    unittest.main()
