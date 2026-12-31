import itertools
import hashlib
import json
import math
from pathlib import Path
import unittest


class EndpointReplayTests(unittest.TestCase):
    def test_captured_outcomes(self):
        planned=set(itertools.product(range(24),(False,True),(False,True),("Lars","LinearRegression")))
        for version,suffix in (("1.8.0","180"),("1.9.1","191")):
            captured=Path(__file__).with_name(f"lars-endpoint-{suffix}.json").read_bytes()
            pins={"180":"10f102a5b34fc0c151d8953616c8b2fbcae9126dc5357b28f95efd760ba04cd2",
                  "191":"ed1ab2ff62be4984c240729a2bef2f4e6dc4d0fa9dd7115161370a793934cf1b"}
            self.assertEqual(hashlib.sha256(captured).hexdigest(),pins[suffix])
            data=json.loads(captured)
            self.assertEqual(data["sklearn"],version)
            self.assertEqual(data["cases"],192)
            seen=set()
            bad=[]
            for r in data["rows"]:
                key=(r["seed"],r["scaled"],r["intercept"],r["model"])
                self.assertNotIn(key,seen)
                seen.add(key)
                self.assertTrue(all(math.isfinite(r[x]) for x in ("prediction_relative_error","normal_equation_error","excess_sse")))
                expected=r["prediction_relative_error"]<=1e-8 and r["normal_equation_error"]<=1e-8
                self.assertIs(r["accepted"],expected)
                if not expected:
                    self.assertGreater(r["excess_sse"],2)
                    self.assertEqual(r["warnings"],0)
                    bad.append(key)
            self.assertEqual(seen,planned)
            self.assertEqual(bad,[(13,True,False,"Lars"),(13,True,True,"Lars")])
            self.assertEqual(data["different"],len(bad))

if __name__=="__main__":
    unittest.main()
