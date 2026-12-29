"""Capture actual SciPy results, then qualify them in a Python-only subprocess."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from collections import Counter
import json,math,subprocess,sys,warnings
import numpy as np
import scipy
from scipy.stats import mannwhitneyu
from mannwhitney_receipt import reference

def replay():
    rows=[]
    with TemporaryDirectory() as d:
        plan=Path(d)/"approved.json";observed=Path(d)/"observed.json"
        for label,x,y in (("degenerate",[0]*11587,[0]*11587),
                          ("tied",[i%3 for i in range(11587)],[i%3 for i in range(11587)]),
                          ("separated",[1]*20,[0]*20)):
            data=json.dumps({"x":list(Counter(x).items()),"y":list(Counter(y).items())},sort_keys=True).encode()
            plan.write_bytes(data);pin=sha256(data).hexdigest()
            cases=[]
            for dt in (np.float32,np.float64):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore",RuntimeWarning)
                    r=mannwhitneyu(np.array(x,dt),np.array(y,dt),method="asymptotic")
                cases.append((dt.__name__,int(2*float(r.statistic)),float(r.pvalue)))
            expected=reference(x,y)
            cases.append(("reference",expected["twice_u"],expected["pvalue"]))
            for name,u,p in cases:
                raw=json.dumps({"plan_sha256":pin,"twice_u":u,"pvalue_hex":None if p is None or math.isnan(p) else p.hex()}).encode()
                observed.write_bytes(raw)
                cmd=[sys.executable,"-S","-B","mannwhitney_receipt.py",str(plan),str(observed),"--require-approved-sha256",pin]
                result=subprocess.run(cmd,capture_output=True,check=False)
                assert result.returncode in (0,1),result.stderr
                parsed=json.loads(result.stdout)
                assert plan.read_bytes()==data and observed.read_bytes()==raw
                rows.append({"case":label,"capture":name,"exit":result.returncode,
                              "u_matches":parsed["u_matches"],"p_matches":parsed["p_matches"]})
                bad=subprocess.run(cmd[:-1]+["0"*64],capture_output=True,check=False)
                assert bad.returncode==2
    assert all(r["exit"]==0 for r in rows if r["capture"]=="reference")
    return {"scipy":scipy.__version__,"cases":rows,"stale_pin_refused":len(rows)}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
