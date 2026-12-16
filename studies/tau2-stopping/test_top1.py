from itertools import product
import unittest

from replay import ORDERS
from top1_replay import ask_top1, cache_all_pairs, exact_winners, scope

MODELS = ("a", "b", "c")
TASKS = ("1", "2")
KEYS = tuple(product(MODELS, TASKS))
ALIVE = {m: frozenset(TASKS) for m in MODELS}


class UniqueTopOne(unittest.TestCase):
    def test_closed_top_tie_has_no_winner_and_exhausts_reads(self):
        panel = {m: {t: (True, True, True, m != "c") for t in TASKS} for m in MODELS}
        result = scope(MODELS, TASKS, panel, 3)
        self.assertEqual(result["full_winners"], ["a", "b"])
        self.assertEqual(result["direct_filtered_unique_reads"], 6)
        for _, p in result["policies"].items():
            self.assertIsNone(p["top1"]["winner"])
            self.assertEqual(p["top1"]["status"], "exact-top-tie")
            self.assertEqual(p["top1"]["unique_reads"], 6)

    def test_close_race_can_require_the_full_filtered_budget(self):
        answers = {key: key[0] == "a" or key[1] == "1" for key in KEYS}
        for order in ORDERS:
            out = ask_top1(MODELS, TASKS, ALIVE, lambda m, t: answers[m, t], order)
            self.assertEqual(out["winner"], "a")
            self.assertEqual(out["unique_reads"], 6)

    def test_pair_success_is_not_a_roster_certificate(self):
        # a beats b in the restricted pair; c is the actual three-model winner.
        answers = {key: key[0] == "c" or key == ("a", "1") for key in KEYS}
        for order in ORDERS:
            result = ask_top1(MODELS, TASKS, ALIVE, lambda m, t: answers[m, t], order)
            self.assertEqual(result["winner"], "c")

    def test_shared_pair_cache_counts_unique_reads_not_logical_reads(self):
        result = cache_all_pairs(MODELS, TASKS, ALIVE, lambda *_: True,
                                 ORDERS[0], dict.fromkeys(MODELS, 2))
        self.assertEqual(result, {"unique_reads": 6, "logical_reads_without_cache": 12})

    def test_all_small_hidden_completions_respect_top1_certificate(self):
        for answers in product((False, True), repeat=len(KEYS)):
            matrix = dict(zip(KEYS, answers))
            full = {m: sum(matrix[m, t] for t in TASKS) for m in MODELS}
            expected = exact_winners(full, MODELS)
            for order in ORDERS:
                seen = {}

                def reveal(m, t):
                    seen[m, t] = matrix[m, t]
                    return seen[m, t]

                result = ask_top1(MODELS, TASKS, ALIVE, reveal, order)
                self.assertEqual(result["winner"], expected[0] if len(expected) == 1 else None)
                self.assertEqual(result["unique_reads"], len(seen))
                remaining = [key for key in KEYS if key not in seen]
                for suffix in product((False, True), repeat=len(remaining)):
                    completion = {**seen, **dict(zip(remaining, suffix))}
                    counts = {m: sum(completion[m, t] for t in TASKS) for m in MODELS}
                    self.assertEqual(exact_winners(counts, MODELS), expected)


if __name__ == "__main__":
    unittest.main()
