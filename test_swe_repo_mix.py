import json
from fractions import Fraction as Q
from pathlib import Path
import tempfile
import unittest
from swe_repo_mix import analyze, load_records, mix_envelope, select_roster


class SweRepoMixTests(unittest.TestCase):
    def test_roster_uses_exact_scores_and_lexicographic_ties(self):
        rows = [{"folder": f"m{i:02d}+x", "resolved": Q(i)} for i in range(12)]
        rows[1]["resolved"] = Q(11)
        board = {"leaderboards": [{"name": "Verified", "results": rows}]}
        selected = select_roster(board)
        self.assertEqual(selected[:2], [("m01+x", Q(11)), ("m11+x", Q(11))])
        self.assertEqual(len(selected), 10)
        rows[-1]["folder"] = "../outside"
        with self.assertRaises(ValueError):
            select_roster(board)

    def test_exact_envelope_keeps_tie_and_endpoint(self):
        r = mix_envelope({"a": (Q(1), Q(0)), "b": (Q(0), Q(1)), "c": (Q(-1), Q(1))})
        self.assertEqual(r["open_intervals"], [
            {"lower":"0","upper":"1/2","winners":["a"]},
            {"lower":"1/2","upper":"1","winners":["b"]}])
        self.assertEqual(r["boundary_winners"][1]["winners"], ["a","b"])
        self.assertEqual(r["boundary_winners"][-1]["winners"], ["b","c"])

    def test_two_report_formats_and_independent_denominators(self):
        ids = [f"django__django-{i}" for i in range(250)] + [
            f"other__app-{i}" for i in range(250)]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"evaluation"/"verified"
            (root/"a").mkdir(parents=True)
            detail={i:{"resolved":j<250} for j,i in enumerate(ids)}
            (root/"a"/"per_instance_details.json").write_text(json.dumps(detail))
            p=root/"b"/"results";p.mkdir(parents=True)
            resolved=ids[250:]
            raw={"resolved":resolved,"no_generation":[],"no_logs":[]}
            (p/"results.json").write_text(json.dumps(raw))
            by={"django/django":{"resolved":0,"total":250},"other/app":{"resolved":250,"total":250}}
            (p/"resolved_by_repo.json").write_text(json.dumps(by))
            roster=[("a",Q(50)),("b",Q(50))]
            r=analyze(*load_records(roster,Path(d)))
            self.assertEqual(r["baseline"]["winners"],["a","b"])
            self.assertEqual(r["leave_one_repo_out"]["django/django"]["winners"],["b"])
            self.assertEqual(r["observed_focus_weight"],"1/2")
            by["django/django"]["total"]=249
            (p/"resolved_by_repo.json").write_text(json.dumps(by))
            with self.assertRaises(ValueError): load_records(roster,Path(d))
            by["django/django"]["total"]=250
            (p/"resolved_by_repo.json").write_text(json.dumps(by))
            raw["no_logs"]=["other__app-999"]
            (p/"results.json").write_text(json.dumps(raw))
            with self.assertRaises(ValueError): load_records(roster,Path(d))
