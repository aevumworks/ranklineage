from copy import deepcopy
from itertools import combinations, product
import json
from pathlib import Path
import unittest

from certificate_size import audit, minimum


HERE = Path(__file__).resolve().parent


class CertificateSizeTests(unittest.TestCase):
    def test_published_reports_and_example(self):
        pair = json.loads((HERE / "observed.json").read_text())
        top = json.loads((HERE / "top1-observed.json").read_text())
        result = audit(pair, top)
        for policy, acquired in (("largest_initial_upper_first", 431), ("task_interleave", 976)):
            self.assertEqual(result["totals"][policy]["unique_reads"], acquired)
            self.assertEqual(result["totals"][policy]["size"], 356)
        row = next(r for r in result["rows"]
                   if (r["domain"], r["heldout_repetition_zero_based"]) == ("retail", 3))
        a, b = [row["policies"][p] for p in ("largest_initial_upper_first", "task_interleave")]
        self.assertEqual((a["winner_passes"], sum(a["rival_failures"].values())), (66, 0))
        self.assertEqual(b["size"], 66)
        self.assertGreater(sum(b["rival_failures"].values()), 0)

    def test_join_rejects_disagreement_and_missing_data(self):
        pair = json.loads((HERE / "observed.json").read_text())
        top = json.loads((HERE / "top1-observed.json").read_text())
        changed = deepcopy(pair)
        scope = changed["comparisons"][0]
        model = scope["pair"][0]
        scope["policies"]["largest_initial_upper_first"]["initial_upper"][model] += 1
        with self.assertRaises(ValueError):
            audit(changed, top)
        changed = deepcopy(top)
        changed["rows"][0]["policies"]["task_interleave"]["top1"]["unique_reads"] += 1
        with self.assertRaises(ValueError):
            audit(pair, changed)
        trimmed = deepcopy(pair)
        trimmed["comparisons"].pop()
        with self.assertRaises(ValueError):
            audit(trimmed, top)

    def test_acquired_evidence_need_not_reach_hindsight_minimum(self):
        u = dict(zip("abc", (6, 5, 5)))
        l = dict(zip("abc", (3, 0, 0)))
        h = dict(zip("abc", (6, 2, 2)))
        self.assertEqual(minimum(u, l, h, "a")["size"], 9)
        self.assertEqual(minimum(u, {**l, "a": 6}, h, "a")["size"], 6)

    def test_no_proof_from_tie_or_noninteger_counts(self):
        with self.assertRaises(ValueError):
            minimum({"a": 2, "b": 2}, {"a": 1, "b": 0}, {"a": 2, "b": 1}, "a")
        with self.assertRaises(ValueError):
            minimum({"a": True, "b": 2}, {"a": 1, "b": 0}, {"a": 1, "b": 0}, "a")

    def test_exhaustive_against_subset_search(self):
        def bounds(roster, selected):
            lower = dict.fromkeys(roster, 0)
            upper = roster.copy()
            for model, result in selected:
                if result:
                    lower[model] += 1
                else:
                    upper[model] -= 1
            best = next((m for m in roster
                         if all(lower[m] > upper[r] for r in roster if m != r)), None)
            return lower, upper, best

        cases = certificates = 0
        for counts in product(range(3), repeat=3):
            roster = dict(zip("abc", counts))
            keys = [m for m, n in roster.items() for _ in range(n)]
            for values in product((None, False, True), repeat=len(keys)):
                cases += 1
                rows = tuple((m, value) for m, value in zip(keys, values) if value is not None)
                low, high, winner = bounds(roster, rows)
                if winner is None:
                    continue
                certificates += 1
                expected = next(k for k in range(len(rows) + 1)
                                if any(bounds(roster, subset)[2] == winner
                                       for subset in combinations(rows, k)))
                self.assertEqual(minimum(roster, low, high, winner)["size"], expected)
        self.assertEqual(cases, 2197)
        self.assertGreater(certificates, 100)


if __name__ == "__main__":
    unittest.main()
