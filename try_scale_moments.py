"""No-install verifier over captured native SciPy results, no recalibration."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def run():
    directory=ROOT/"studies/scale-moments";rows=[]
    for exponent in (-700,700):
        plan=directory/f"plan-{exponent}.json";raw=plan.read_bytes();pin=hashlib.sha256(raw).hexdigest()
        for kind,expected in (("native",1),("scaled",0)):
            observed=directory/f"{kind}-{exponent}.json";before=observed.read_bytes()
            args=[sys.executable,"-S","-B","-m","scale_moments_receipt",str(plan),str(observed),"--plan-sha256",pin]
            p=subprocess.run(args,cwd=ROOT,capture_output=True,timeout=15)
            if p.returncode!=expected:raise ValueError("unexpected native capture verdict")
            r=json.loads(p.stdout)
            if r["matched"]!=(expected==0) or r["capture_sha256"]!=hashlib.sha256(before).hexdigest():
                raise ValueError("receipt mismatch")
            if plan.read_bytes()!=raw or observed.read_bytes()!=before:raise ValueError("input changed")
            rows.append({"exponent":exponent,"kind":kind,"exit":expected,"metrics":r["metrics"]})
        p=subprocess.run(args[:-1]+["0"*64],cwd=ROOT,capture_output=True,timeout=15)
        if p.returncode!=2 or p.stdout:raise ValueError("stale source approval accepted")
    return {"cases":rows,"stale_pins_refused":2,"unchanged_inputs":True}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
