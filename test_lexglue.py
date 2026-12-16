import copy
import io
from pathlib import Path
import tempfile
import unittest

from lexglue_report import BASELINE, MODELS, TASKS, analysis, extract, normalize, read_pinned, weight_path
from rankdiff import load_rows


def synthetic_readme():
    rows = [("Dataset", *TASKS), ("Model", *("μ-F1 / m-F1",) * len(TASKS))]
    rows.append((BASELINE, *("10.0 / 11.1",) * 6, "n/a"))
    rows.extend((m, *("<b>10.0</b> / 11.1",) * 6, "12.2") for m in MODELS)
    html = "".join("".join(f"<td>{v}</td>" for v in row) + "</tr>\n" for row in rows)
    return f"#### Medium-sized (:man:) Models [2]\n<table>\n{html}</table>\n#### Small-sized\n"


class LexGLUE(unittest.TestCase):
    def test_recover_missing_row_openings_and_parse_micro(self):
        data = extract(synthetic_readme())
        self.assertEqual(data["BERT"]["SCOTUS"], "10.0")
        self.assertEqual(data["BERT"]["CaseHOLD"], "12.2")
        self.assertNotIn("CaseHOLD", data[BASELINE])
        self.assertEqual(len(load_rows(io.StringIO(normalize(data)))), 49)

    def test_fail_closed_on_scope_header_or_cell_changes(self):
        sample = synthetic_readme()
        for malformed in (
            sample.replace("SCOTUS", "wrong"),
            sample.replace("10.0 / 11.1", "nan / 11.1"),
            sample.replace("<td>CaseHOLD</td>", ""),
            sample.replace("#### Medium", "#### Other"),
        ):
            with self.subTest(malformed=malformed[:90]), self.assertRaises(ValueError):
                extract(malformed)

    def test_wrong_pins_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            path.write_text(synthetic_readme(), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                read_pinned(path, "before")

    def test_swap_holds_symmetrics_and_forces_exact_switch(self):
        old = extract(synthetic_readme())
        old["BERT"].update({"SCOTUS": "50.0", "EUR-LEX": "40.0", "LEDGAR": "40.0"})
        old["Longformer"].update({"SCOTUS": "10.0", "EUR-LEX": "50.0", "LEDGAR": "60.0"})
        new = copy.deepcopy(old)
        for model in MODELS:
            new[model]["SCOTUS"], new[model]["EUR-LEX"] = old[model]["EUR-LEX"], old[model]["SCOTUS"]
        report, csv_files = analysis(dict(before=old, corrected=new, later=new))
        self.assertEqual(report["matched_cells"]["score_changes"], 4)
        self.assertEqual(report["later_control_cells"]["score_changes"], 0)
        self.assertTrue(report["scoped_scotus_eurlex_columns_are_an_exact_value_swap"])
        self.assertEqual(csv_files["later"], csv_files["corrected"])
        for method in report["fixed_roster_aggregates"].values():
            self.assertEqual(method["before_vs_corrected"]["reversals"], [])
        self.assertEqual(weight_path(new, "SCOTUS")[-1],
                         {"at": ["BERT", "Longformer"], "after": ["Longformer"],
                          "extra_weight": "1", "task_weight_vs_each_other": "2"})

    def test_reject_later_drift(self):
        original = extract(synthetic_readme())
        later = copy.deepcopy(original)
        later["BERT"]["SCOTUS"] = "11.0"
        with self.assertRaisesRegex(ValueError, "later control"):
            analysis(dict(before=original, corrected=original, later=later))
