"""Dependency-free CLI trial for full-endpoint prediction delivery."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent

def main():
    rows=[{"id":str(i),"features":[1],"target":2} for i in range(3)]
    plan={"rows":rows,"fit_intercept":False,"tolerance":1e-8}
    correct=[{"id":str(i),"prediction":2} for i in range(3)]
    cases=[
        ("exact",plan,correct,False,0),
        ("orthogonal_wrong",plan,[{"id":str(i),"prediction":i+1} for i in range(3)],False,1),
        ("missing",plan,correct[:2],False,1),
        ("reordered",plan,list(reversed(correct)),False,1),
        ("duplicate",plan,correct+[correct[0]],False,2),
        ("wrong_pin",plan,correct,True,2),
        ("rank_deficient",dict(plan,fit_intercept=True),correct,False,2),
    ]
    rational_plan={"rows":[{"id":str(i),"features":[i],"target":v} for i,v in enumerate((1,2,4))],
                   "fit_intercept":True,"tolerance":1e-8}
    cases.append(("fractional_endpoint",rational_plan,[{"id":str(i),"prediction":v}
                   for i,v in enumerate((5/6,7/3,23/6))],False,0))
    results=[]
    with TemporaryDirectory() as temp:
        src=Path(temp)/"approved plan.json";dst=Path(temp)/"observed predictions.json"
        for name,design,pred,wrong_pin,code in cases:
            src.write_bytes(json.dumps(design).encode("utf-8"))
            dst.write_bytes(json.dumps(pred).encode("utf-8"))
            pin=hashlib.sha256(src.read_bytes()).hexdigest();before=dst.read_bytes()
            completed=subprocess.run([sys.executable,"-E","-S","-B",str(ROOT/"lars_endpoint_file_review.py"),
                                      str(src),str(dst),"--plan-sha256","0"*64 if wrong_pin else pin,
                                      "--engine","exact"],capture_output=True,timeout=10)
            receipt=json.loads(completed.stdout);numeric=receipt.get("numerical_review") or {}
            assert completed.returncode==code
            assert hashlib.sha256(src.read_bytes()).hexdigest()==pin and dst.read_bytes()==before
            results.append({"case":name,"exit":code,"status":receipt["status"],
                            "prediction_accepted":numeric.get("prediction_accepted"),
                            "normal_equation_accepted":numeric.get("normal_equation_accepted"),
                            "missing":receipt.get("missing_positions"),"order_changed":receipt.get("order_changed")})
    assert results[1]["prediction_accepted"] is False and results[1]["normal_equation_accepted"] is True
    return {"trial_ok":True,"files_unchanged":True,"native_model_fits":0,"cases":results}

if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True))
