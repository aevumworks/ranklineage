"""Try actual captured sparse threshold sweeps without NumPy or scikit-learn."""
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CAPTURES={"1.8.0":("18","a419f9cb3246f7519ec3ffed457a8f89fe0e0c8fb669cd40ab102203ceb8e889"),
          "1.9.1":("191","5a53d5fc47a76ebbd4769e5014137dfba82e83e365a9d4c908de3a3d1f0ea3b5")}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def run():
    results=[]
    with tempfile.TemporaryDirectory(prefix="阈值 复验 ") as td:
        d=Path(td);plan_file=d/"批准 计划.json";observed_file=d/"实际 结果.json"
        for version,(suffix,pin) in CAPTURES.items():
            raw=(ROOT/f"sparse-threshold-{suffix}-captured.json").read_bytes()
            if sha(raw)!=pin:raise ValueError("native capture pin mismatch")
            capture=json.loads(raw)
            if capture["sklearn"]!=version:raise ValueError("native version mismatch")
            def trial(name,plan,observed,expected,bad_pin=False):
                a,b=encode(plan),encode(observed)
                plan_file.write_bytes(a);observed_file.write_bytes(b)
                q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"sparse_threshold_sweep_receipt.py"),
                                  str(plan_file),str(observed_file),"--plan-sha256","0"*64 if bad_pin else sha(a)],
                                 capture_output=True,timeout=30)
                if q.returncode!=expected or plan_file.read_bytes()!=a or observed_file.read_bytes()!=b:
                    raise ValueError(f"unexpected verdict {version}/{name}/{q.returncode}")
                report=json.loads(q.stdout) if expected!=2 else None
                results.append({"version":version,"case":name,"exit":q.returncode,
                                "changed_source_steps":len(report["source_changed_thresholds"]) if report else None,
                                "wrong_prediction_steps":sum(bool(x) for x in report["wrong_prediction_rows"].values()) if report else None,
                                "expected_best":report["expected_best"] if report else None,
                                "observed_best":report["observed_best"] if report else None})
            records=capture["records"]
            for name,case in records.items():
                trial(name,case["plan"],case["observed"],1 if name.endswith("/reuse") else 0)
            c=records["binary-csr/ascending/copy"]
            changed=copy.deepcopy(c["observed"]);changed[0]["source_after_sha256"]="0"*64
            trial("correct-predictions-mutated-source",c["plan"],changed,1)
            trial("missing-threshold",c["plan"],c["observed"][:-1],1)
            trial("wrong-plan-pin",c["plan"],c["observed"],2,True)
    return {"cases":results,"source":"pinned native captures plus explicit negative controls"}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
