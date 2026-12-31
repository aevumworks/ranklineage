import json
import os
from pathlib import Path
import unittest


def validate(report):
    cases = report["cases"]
    expected = {(s, k, large, text) for s in range(4) for k in (3, 9)
                for large in (False, True) for text in (False, True)}
    assert len(cases) == len(expected)
    assert {(c["seed"], c["k"], c["large_ids"], c["text_cells"]) for c in cases} == expected
    bad = 0
    for c in cases:
        assert c["rows"] == c["joined_rows"] == 540 and c["votes_unchanged"]
        if c["large_ids"] and not c["text_cells"]:
            bad += 1
            assert c["missing_ids"] == c["duplicate_ids"] == 270
            assert not c["receipt_matches"] and not c["exact_ids"] and not c["one_to_one_passes"]
            assert c["approved_accuracy"] - c["unvalidated_join_accuracy"] > .35
        else:
            assert c["missing_ids"] == c["duplicate_ids"] == 0
            assert c["receipt_matches"] and c["exact_ids"] and c["one_to_one_passes"]
            assert c["approved_accuracy"] == c["unvalidated_join_accuracy"]
    assert bad == 8


class SpreadsheetEvaluationTests(unittest.TestCase):
    def test_captured_evidence(self):
        validate(json.loads(Path(__file__).with_name("spreadsheet-evaluation-observed.json").read_text()))

    @unittest.skipUnless(os.environ.get("RANKLINEAGE_NATIVE_SPREADSHEET") == "1", "optional ML and workbook dependencies")
    def test_native_replay(self):
        from spreadsheet_evaluation_replay import replay
        validate(replay())
