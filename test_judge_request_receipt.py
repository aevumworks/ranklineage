import json
import unittest
from pathlib import Path
from judge_request_receipt import bind,review
class JudgeRequestReceiptTests(unittest.TestCase):
    def test_exact_question_and_row_binding(self):
        p={"question":"How many cats?","model_answer":"3","correct_answer":"3","citation_text":"Three cats and three dogs."}
        q={**p,"question":"How many dogs?"}
        contract={"a":bind(p),"b":bind(q)}
        rows=[{"id":"a","payload":p},{"id":"b","payload":q}]
        self.assertTrue(review(contract,rows)["matched"])
        swapped=[{"id":"a","payload":q},{"id":"b","payload":p}]
        self.assertEqual(review(contract,swapped)["findings"],{"question":2})
        self.assertEqual(review(contract,rows[:1])["findings"],{"missing":1})
        self.assertEqual(review(contract,rows+rows[:1])["findings"],{"duplicate":1})
        self.assertFalse(review(contract,[{"id":"a","payload":{**p,"question":""}},rows[1]])["matched"])
        with self.assertRaises(ValueError):review({"a":bind({**p,"question":""})},rows[:1])
    def test_real_dataset_observed_collision_count(self):
        r=json.loads(Path(__file__).with_name("squad-judge-request-observed.json").read_text())
        self.assertEqual(r["rows"],648)
        self.assertEqual(r["legacy_receipt"]["findings"],{"question":648})
        self.assertEqual(r["legacy_collisions"]["different_question_collision_groups"],31)
        self.assertEqual(r["legacy_collisions"]["largest_distinct_question_group"],4)
        self.assertEqual(r["corrected_projection_collisions"]["different_question_collision_groups"],0)
        self.assertTrue(r["corrected_projection_receipt"]["matched"])
