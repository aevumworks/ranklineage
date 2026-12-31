"""Verify captured actual model predictions offline; no sklearn/model run."""
import hashlib,json,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PIN="399859826b05202394f54cf9865cac58632301bfd6268e89a34bb92147d996e9"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(value):return json.dumps(value,sort_keys=True,separators=(",",":")).encode()

def run():
    raw=(ROOT/"percentage-trial-captured.json").read_bytes()
    if sha(raw)!=PIN:raise ValueError("captured evidence digest mismatch")
    data=json.loads(raw);cases=[]
    with tempfile.TemporaryDirectory(prefix="预测排名 ") as d:
        root=Path(d);a,b=root/"approved.json",root/"observed.json"
        for case,metric,code in (("mape","mape_nonzero",0),("wape","wape_all",0),("floor","mape_floor",0),
                                 ("reordered","wape_all",0),("missing","wape_all",2),("wrong_pin","wape_all",2)):
            plan={"truth":data["truth"],"models":data["models"],"metric":metric,"floor":"1"}
            observations=[dict(m,rows=list(m["rows"])) for m in data["observations"]]
            if case=="reordered":observations[0]["rows"].reverse()
            if case=="missing":observations[0]["rows"].pop()
            approval,received=enc(plan),enc(observations);a.write_bytes(approval);b.write_bytes(received)
            q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"percentage_error_receipt.py"),str(a),str(b),
                              "--require-plan-sha256","0"*64 if case=="wrong_pin" else sha(approval)],
                             capture_output=True,timeout=30)
            if q.returncode!=code or a.read_bytes()!=approval or b.read_bytes()!=received:
                raise ValueError("CLI or file preservation discrepancy")
            winners=None
            if code==0:
                r=json.loads(q.stdout);winners=r["winners"][metric]
                if winners!=(["ridge"] if metric=="wape_all" else ["knn"]):
                    raise ValueError("captured winner discrepancy")
                for name,metrics in data["native"].items():
                    for k,v in metrics.items():
                        if format(float(Fraction(r["scores"][name][k])),".6f")!=v:raise ValueError("captured score discrepancy")
            cases.append({"case":case,"exit":q.returncode,"winners":winners})
    return {"captured_seed":data["seed"],"rows":len(data["truth"]),"models":len(data["models"]),
            "cases":cases,"files_unchanged":True,"model_fits_this_run":0}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
