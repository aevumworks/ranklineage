import copy
from datetime import date, timedelta
import itertools
import unittest
from business_window_receipt import expected, review


def plan(days, values, direction, closed, offset=1):
    return {"direction": direction, "business_days": offset, "closed": closed,
            "rows": [{"id": str(i), "date": day, "value": value}
                     for i, (day, value) in enumerate(zip(days, values))]}


class BusinessWindowTests(unittest.TestCase):
    def test_literal_boundaries(self):
        days = ["2020-01-08", "2020-01-07", "2020-01-06"]
        for closed, sums in (("both", [1, 3, 5]), ("left", [0, 1, 2]),
                             ("right", [1, 2, 3]), ("neither", [0, 0, 0])):
            self.assertEqual([r["sum"] for r in expected(plan(days, [1, 2, 3], "desc", closed))], sums)

    def test_weekend(self):
        days = ["2020-01-10", "2020-01-11", "2020-01-12", "2020-01-13"]
        self.assertEqual([r["sum"] for r in expected(plan(days, [1, 2, 4, 8], "asc", "both"))], [1, 3, 7, 15])

    def test_independent_brute_membership(self):
        for start, length, gap, reverse, offset, closed in itertools.product(
                (date(2020, 1, 6), date(2020, 1, 10)), (3, 9), (1, 2), (False, True),
                (1, 2, 3), ("both", "left", "right", "neither")):
            dates = [start + timedelta(days=i*gap) for i in range(length)]
            if reverse:
                dates.reverse()
            direction = -1 if reverse else 1
            values = [2**i for i in range(length)]
            want = []
            for i, current in enumerate(dates):
                boundary = current
                for _ in range(offset):
                    boundary -= timedelta(days=direction)
                    while boundary.weekday() >= 5:
                        boundary -= timedelta(days=direction)
                selected = 0
                for past, value in zip(dates[:i+1], values[:i+1]):
                    from_left = (past-boundary).days*direction
                    from_right = (current-past).days*direction
                    if ((from_left > 0 or from_left == 0 and closed in ("both","left"))
                            and (from_right > 0 or from_right == 0 and closed in ("both","right"))):
                        selected += value
                want.append(selected)
            p = plan([d.isoformat() for d in dates], values, "desc" if reverse else "asc", closed, offset)
            self.assertEqual([r["sum"] for r in expected(p)], want)

    def test_missing_and_invalid(self):
        p = plan(["2020-01-08", "2020-01-07", "2020-01-06"], [1, 2, 3], "desc", "both")
        got = expected(p)
        self.assertTrue(review(p, got[::-1])["matched"])
        self.assertEqual(review(p, got[:-1])["missing_ids"], ["2"])
        self.assertEqual(review(p, [{"id":"0","sum":1},{"id":"1","sum":2},{"id":"3","sum":5}]),
                         {"matched": False, "expected_rows":3, "observed_rows":3, "missing_ids":["2"],
                          "unexpected_ids":["3"], "wrong_sum_ids":["1"]})
        with self.assertRaises(ValueError):
            review(p, got + got[:1])
        bad = copy.deepcopy(p)
        bad["rows"][1]["date"] = bad["rows"][0]["date"]
        with self.assertRaises(ValueError):
            expected(bad)
        bad = copy.deepcopy(p)
        bad["rows"][1]["value"] = True
        with self.assertRaises(ValueError):
            expected(bad)
        with self.assertRaises(ValueError):
            review(p, [{"id":"0","sum":1.0}])

    def test_exact_integer(self):
        p = plan(["2020-01-06","2020-01-07"], [2**63-1, 2**63-1], "asc", "both")
        self.assertEqual(expected(p)[1]["sum"], 2**64-2)

    def test_pinned_reports(self):
        import hashlib
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parent
        for version, digest in (
                ("223", "8a69a6fb3fec6d31b9dbfe51e7ae24a74d85df9782ec63dcf06aba30feb1cbf3"),
                ("312", "09653b5493c49b7c516b2e4bb7e74f3e7568b44a62dff2af1c3d988eb5828113")):
            raw = (root / f"business-window-{version}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
            report = json.loads(raw)
            self.assertEqual(sum(r["cases"] for r in report["counts"].values()), 192)
            self.assertEqual(sum(r["rows"] for r in report["counts"].values()), 1152)
            self.assertEqual(sum(r["wrong_rows"] for r in report["counts"].values()), 122)
            for example in report["examples"]:
                self.assertEqual(expected(example["plan"]), example["expected"])
                self.assertFalse(review(example["plan"], example["actual"])["matched"])

    def test_cli_and_pin(self):
        import hashlib
        import json
        from pathlib import Path
        import subprocess
        import sys
        import tempfile
        p = plan(["2020-01-08", "2020-01-07", "2020-01-06"], [1, 2, 3], "desc", "both")
        with tempfile.TemporaryDirectory(prefix="工作 day ") as tmp:
            a, b = Path(tmp)/"计划.json", Path(tmp)/"结果.json"
            a.write_text(json.dumps(p), encoding="utf-8")
            pin = hashlib.sha256(a.read_bytes()).hexdigest()
            cli = [sys.executable, "-S", "-B", str(Path(__file__).with_name("business_window_receipt.py")),
                   str(a),str(b),"--plan-sha256"]
            b.write_text(json.dumps(expected(p)),encoding="utf-8")
            self.assertEqual(subprocess.run(cli+[pin],capture_output=True).returncode,0)
            b.write_text(json.dumps([{"id":"0","sum":1},{"id":"1","sum":2},{"id":"2","sum":3}]),encoding="utf-8")
            result = subprocess.run(cli+[pin],capture_output=True)
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stdout)["wrong_sum_ids"],["1","2"])
            self.assertEqual(subprocess.run(cli+["0"*64],capture_output=True).returncode,2)
