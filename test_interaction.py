import unittest
from interaction import pair_signatures,summarize

class ContrastTests(unittest.TestCase):
    def test_assignment_and_ties(self):
        self.assertEqual(pair_signatures(
            dict(a=3,b=2,c=1),dict(a=2,b=2,c=1),
            dict(a=3,b=2,c=1),dict(a=1,b=2,c=0)),
            {">=><":1,">>>>":2})

    def test_no_double_count_for_interaction(self):
        self.assertEqual(summarize({"<<>>":10,"<><>":11,"<>><":17,"<<<<":8,"<==<":9}),
                         dict(unchanged=8,formula_only=11,data_only=10,both_axes=26))

    def test_unequal_rosters_do_not_disappear_silently(self):
        with self.assertRaises(ValueError):
            pair_signatures({"a":1},{"a":1,"b":2},{"a":1},{"a":1})
