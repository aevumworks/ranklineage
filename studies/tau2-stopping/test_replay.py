from decimal import Decimal
from itertools import product
import unittest

from replay import ORDERS, alive_tasks, parse_panel, source_rows, stop, strict_success, task_order


class ReplayTests(unittest.TestCase):
    def test_source_manifest(self):
        p = list(source_rows())
        self.assertEqual(len(p), 6)
        self.assertEqual({d for d, *_ in p}, {"airline", "retail"})
        self.assertEqual(len({n for _, _, _, n, _ in p}), 6)
        self.assertTrue(all(len(h) == 40 for _, _, _, _, h in p))

    def test_no_threshold_rounding(self):
        self.assertTrue(strict_success(Decimal("1.000")))
        self.assertFalse(strict_success(Decimal("0.99999999999999999")))
        self.assertFalse(strict_success(Decimal("0")))
        for invalid in (True, "1.0", None, Decimal("NaN"), Decimal("1.01")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                strict_success(invalid)

    def test_missing_and_duplicate_repetitions_fail_closed(self):
        data = {"info": {"num_trials": 4}, "tasks": [{"id": "2"}], "simulations": [
            {"task_id": "2", "trial": i, "reward_info": {"reward": 1}} for i in range(4)]}
        self.assertEqual(parse_panel(data, 1), {"2": (True,) * 4})
        data["simulations"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            parse_panel(data, 1)
        data["simulations"].append(data["simulations"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse_panel(data, 1)

    def test_exact_liveness_and_numerical_order(self):
        tasks = sorted(("10", "X", "2"), key=task_order)
        self.assertEqual(tasks, ["2", "10", "X"])
        panels = {"a": {t: (True,) * 4 for t in tasks},
                  "b": {t: (True, False, True, False) for t in tasks}}
        self.assertEqual(alive_tasks(panels, ("a", "b"), tasks, 3),
                         {"a": frozenset(tasks), "b": frozenset()})

    def test_bound_equality_cannot_certify(self):
        models, tasks = ("a", "b"), ("1", "2")
        alive = {m: frozenset(tasks) for m in models}
        answers = {("a", "1"): True, ("a", "2"): True,
                   ("b", "1"): True, ("b", "2"): False}
        for order in ORDERS:
            control = stop(models, tasks, alive, lambda m, t: answers[m, t], order)
            self.assertEqual(control["winner"], "a")
            self.assertEqual(control["reads"], 4)  # Equality persists until final reveal.

    def test_exhaustive_small_replays_no_false_winner(self):
        models, tasks = ("a", "b"), ("1", "2", "3")
        alive = {m: frozenset(tasks) for m in models}
        keys = list(product(models, tasks))
        for bits in product((False, True), repeat=len(keys)):
            answers = dict(zip(keys, bits))
            scores = {m: sum(answers[m, t] for t in tasks) for m in models}
            wanted = None if scores["a"] == scores["b"] else max(scores, key=scores.get)
            for order in ORDERS:
                visited = []

                def reveal(model, task):
                    visited.append((model, task))
                    return answers[model, task]

                actual = stop(models, tasks, alive, reveal, order)
                self.assertEqual(actual["winner"], wanted)
                self.assertEqual(len(set(visited)), actual["reads"])
                # Check every hidden completion consistent with that prefix.
                unknown = [k for k in keys if k not in visited]
                for suffix in product((False, True), repeat=len(unknown)):
                    completion = {**{k: answers[k] for k in visited}, **dict(zip(unknown, suffix))}
                    counts = {m: sum(completion[m, t] for t in tasks) for m in models}
                    if wanted is None:
                        self.assertEqual(counts["a"], counts["b"])
                    else:
                        loser = next(m for m in models if m != wanted)
                        self.assertGreater(counts[wanted], counts[loser])


if __name__ == "__main__":
    unittest.main()
