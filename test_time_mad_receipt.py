import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from time_mad_receipt import receipt, utc_microseconds

class TimeMADTests(unittest.TestCase):
    def test_offset_equal_instant(self):
        self.assertEqual(receipt(['10:00:00+02:00','04:30:00-03:30',None]),
                         {'count':2,'missing':1,'median_us':'28800000000','mad_us':'0'})
    def test_exact_even_half(self):
        self.assertEqual(receipt(['10:00:00.000001+00:00','10:00:00.000002+00:00'])['mad_us'],'1/2')
    def test_mixed_offsets(self):
        self.assertEqual(receipt(['10:00:00+00:00','10:00:00+01:00','10:00:00+02:00'])['mad_us'],'3600000000')
    def test_reject(self):
        for v in ['00:00:00+01:00','23:59:59-01:00','24:00:00+00:00','10:00:00','10:00:00+24:00','10:00:00.1234567+00:00']:
            with self.subTest(v=v),self.assertRaises(ValueError): utc_microseconds(v)
        with self.assertRaises(ValueError): receipt([None])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'clocks.csv'
            original=b'time\n10:00:00+00:00\n10:00:00+01:00\n10:00:00+02:00\n'
            f.write_bytes(original)
            found=subprocess.check_output([sys.executable,'-S','-B',str(Path(__file__).with_name('time_mad_receipt.py')),str(f)])
            self.assertEqual(json.loads(found)['mad_us'],'3600000000')
            self.assertEqual(f.read_bytes(),original)

    def test_captured_fixtures(self):
        import hashlib
        for name, sha in {'time-mad-156-observed.json': 'f1c014a98f80e9ed683644b282fa92d990dd3ce8fab9885408e6080e4b255758', 'time-mad-201-observed.json': 'f6a910f0cdbbd4cc8bae8dc401520fcfd63079783147b7be0ab900dfde9b8a26'}.items():
            self.assertEqual(hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest(),sha)
