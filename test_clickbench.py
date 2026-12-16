"""Offline regression tests with generated, complete timing grids."""
from fractions import Fraction
import json
import unittest

import clickbench as cb


def system(name, cold, **fields):
    row = dict(system=name, machine="c6a.4xlarge", cluster_size=1,
               hardware="cpu", tuned="no", tags=["PostgreSQL compatible"],
               category="production", result=[[cold, 1, 1] for _ in range(43)])
    row.update(fields)
    return row


def literal(*rows):
    return "const data = " + json.dumps(rows) + ";\n"


class ColdRun(unittest.TestCase):
    def test_exact_keys_and_startup_exception(self):
        rows = cb.parse(literal(
            system("plain", 0.1), system("measured", 0.1, startup_time=0.2),
            system("included", 0.1, startup_time=0.2, query_time_includes_startup="yes"),
            system("zero", 0.1, startup_time=0),
        ))
        base = Fraction(11, 100)**43
        self.assertEqual(set(cb.scores(rows, False).values()), {base})
        self.assertEqual(cb.scores(rows, True), {
            "plain": base, "measured": Fraction(31, 100)**43,
            "included": base, "zero": base,
        })

    def test_product_not_arithmetic_and_hot_runs_ignored(self):
        a, b = system("a", 1), system("b", 1)
        a["result"][:2] = [[0, 100, 100], [5, 100, 100]]
        self.assertEqual(cb.winners(cb.scores(cb.parse(literal(a, b)), True)), ["a"])

    def test_filter_and_category_control(self):
        keep = system("keep", 1)
        hidden = system("hidden", 0, category="enthusiast")
        skip = [system("excluded", 1, **kw) for kw in (
            dict(machine="other"), dict(cluster_size=2), dict(hardware="gpu"),
            dict(tuned="yes"), dict(tags=[]),
            dict(tags=["PostgreSQL compatible", "no-cold"]),
            dict(tags=["PostgreSQL compatible", "in-memory"]),
        )]
        rows = cb.parse(literal(keep, hidden, *skip))
        self.assertEqual(set(rows), {"keep", "hidden"})
        self.assertEqual(cb.category_control(rows)["new_rule_winners"], ["keep"])

    def test_reject_incompatible_data_or_javascript(self):
        a = system("a", 1)
        for bad in (literal(a, a), literal(a) + "f();", "const data = [f()];",
                    literal(system("a", 1, result=[])), literal(system("a", None)),
                    literal(system("a", -1)), literal(system("a", True))):
            with self.subTest(bad=bad[:40]), self.assertRaises(ValueError):
                cb.parse(bad)

    def test_ties_not_counted_as_reversals(self):
        old = dict(a=1, b=1, c=2, d=2)
        new = dict(a=3, b=1, c=1, d=1)
        self.assertEqual(cb.compare(old, new), dict(
            reversed=2, tied_then_strict=1, strict_then_tied=2,
            tied_both=1, unchanged_strict=0))

    def test_roster_and_data_not_confounded(self):
        a, b = system("a", 1), system("b", 2)
        old = cb.parse(literal(a, b))
        a["startup_time"] = 2
        a["result"][0][1] = 5
        new = cb.parse(literal(a, b, system("c", 2)))
        result = cb.report(old, new)
        self.assertEqual(result["shared_inputs"]["changed_cold"], 0)
        self.assertEqual(result["shared_inputs"]["changed_timings"], 1)
        self.assertEqual(result["shared_inputs"]["startup_adjustments_changed"], ["a"])
        self.assertEqual(result["shared_comparisons"]["change_rule_on_old_data"]["reversed"], 0)
        self.assertEqual(result["shared_comparisons"]["change_rule_on_new_data"]["reversed"], 1)
        self.assertEqual(result["full_new"]["new_rule"]["winners"], ["b", "c"])
        self.assertEqual(result["full_new"]["new_rule"]["entrant_ranks"], {"c": 1})
        self.assertEqual(result["full_new"]["old_rule"]["entrant_ranks"], {"c": 2})


if __name__ == "__main__":
    unittest.main()
