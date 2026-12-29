import json,unittest
from pathlib import Path
from try_partitioned_topk import run
class Trial(unittest.TestCase):
    def test_capture(self):
        result=run()
        self.assertEqual(result,json.loads(Path(__file__).with_name('try-partitioned-topk-observed.json').read_text(encoding='utf8')))
        self.assertTrue(result['outcomes']['native']['final_matches'])
        self.assertFalse(result['outcomes']['native']['all_match'])
