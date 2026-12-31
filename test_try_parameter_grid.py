import json
from pathlib import Path
import unittest
from try_parameter_grid import run


class TryParameterGridTests(unittest.TestCase):
    def test_independent_native_capture_replay(self):
        recorded = json.loads(Path(__file__).with_name("try-parameter-grid-observed.json").read_bytes())
        self.assertEqual(json.loads(json.dumps(run())), recorded)
        self.assertEqual(len(recorded["outcomes"]), 8)


if __name__ == "__main__":
    unittest.main()
