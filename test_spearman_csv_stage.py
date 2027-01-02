import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from spearman_csv_stage import load,sha,stage,read,parse_json,check
RAW="row,metric,counter\n001,0.5,1152921504606846976\n002,1.0,1152921504606846977\n003,0.75,1152921504606846978\n".encode()
def plan(raw=RAW,rows=None,names=None):
    return json.dumps(dict(source_sha256=sha(raw),row_id="row",rows=rows or ["001","002","003"],columns=names or ["counter","metric"])).encode()
class CsvStageTest(unittest.TestCase):
    def test_refusals(self):
        for raw in (RAW.replace(b"002",b"001"),RAW.replace(b"0.75",b""),RAW.replace(b"0.75",b"NaN"),RAW.replace(b"metric,counter",b"metric,metric"),RAW+b"004,2,1152921504606846979\n"):
            p=plan(raw)
            with self.assertRaises(ValueError):load(raw,p,sha(p))
        p=plan(rows=["003","002","001"])
        with self.assertRaises(ValueError):load(RAW,p,sha(p))
        p=plan()
        with self.assertRaises(ValueError):load(RAW,p,"0"*64)
        with self.assertRaises(ValueError):load(RAW.replace(b"0.75",b"0.5"),p,sha(p))
    def test_stage_review_and_nonoverwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);src=p/"src.csv";approval=p/"plan.json";out=p/"matrix.json"
            src.write_bytes(RAW);raw=plan();approval.write_bytes(raw);pin=sha(raw)
            self.assertTrue(stage(src,approval,pin,out)["accepted"])
            saved=out.read_bytes()
            value,identity=load(RAW,raw,pin)
            artifact=parse_json(saved)
            self.assertTrue(check(value,identity,artifact)["accepted"])
            artifact["observed"][0][1]=0
            self.assertFalse(check(value,identity,artifact)["accepted"])
            artifact["row_count"]=2
            with self.assertRaises(ValueError):check(value,identity,artifact)
            with self.assertRaises(ValueError):stage(src,approval,pin,out)
            self.assertEqual(out.read_bytes(),saved);self.assertEqual(src.read_bytes(),RAW)
    def test_file_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);src=p/"src.csv";approval=p/"plan.json";out=p/"matrix.json"
            src.write_bytes(RAW);raw=plan();approval.write_bytes(raw);pin=sha(raw)
            script=Path(__file__).resolve().with_name("spearman_csv_stage.py")
            for mode in ("stage","review"):
                proc=subprocess.run([sys.executable,"-S",str(script),mode,str(src),str(approval),str(out),"--plan-sha256",pin],capture_output=True)
                self.assertEqual(proc.returncode,0,proc.stdout)
                self.assertTrue(json.loads(proc.stdout)["accepted"])
    def test_native_observations(self):
        for v in ("223","312"):
            rows=json.loads((Path(__file__).resolve().parent/f"spearman-csv-{v}-observed.json").read_text())["cases"]
            self.assertEqual(len(rows),6)
            self.assertEqual(sum(r["raw_code"]==1 for r in rows),4)
            self.assertTrue(all(r["stage_code"]==r["review_code"]==0 for r in rows))
