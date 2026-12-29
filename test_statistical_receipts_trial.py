import json,unittest
from unittest.mock import patch
from try_statistical_receipts import ROOT,PINS,run,validate
class StatisticalReceiptsTrial(unittest.TestCase):
    def test_actual_three_trials(self):
        result=run()
        self.assertEqual(result,json.loads((ROOT/"statistical-receipts-trial.json").read_bytes()))
        self.assertEqual([result[k] for k in ("accepted_controls","rejected_captures","stale_pins_refused")],[6,8,3])
    def test_wrong_capture_pin_refused(self):
        name=next(iter(PINS))
        with patch.dict(PINS,{name:"0"*64}):
            with self.assertRaises(ValueError):validate()
