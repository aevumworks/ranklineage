"""Real native quadratic controls for SciPy #27480."""
import json,sys
import numpy as np
import scipy
from scipy.optimize import minimize
from optimization_gradient_gate import guarded_gradient,quadratic_receipt

def replay(full=False):
    rows=[]
    for method in ("L-BFGS-B","SLSQP","BFGS"):
        for n in (2,10,100):
            for kind in ("short","zero_last","valid"):
                for mode in ("native","guarded"):
                    def jac(x):
                        if kind=="short":return 2*x[:-1]
                        if kind=="zero_last":return np.r_[2*x[:-1],0.]
                        return 2*x
                    try:
                        result=minimize(lambda x: (x*x).sum(),np.ones(n),jac=guarded_gradient(jac) if mode=="guarded" else jac,method=method)
                        receipt=quadratic_receipt(result.x.tolist(),bool(result.success),float(result.fun))
                        state="success" if result.success else "failure"
                    except ValueError:
                        state="rejected";receipt=None
                    rows.append({"method":method,"size":n,"gradient":kind,"mode":mode,"state":state,"receipt":receipt})
    assert all(r["receipt"]["accepted"] for r in rows if r["gradient"]=="valid")
    assert all(r["state"]=="rejected" for r in rows if r["mode"]=="guarded" and r["gradient"]=="short")
    assert all(not r["receipt"]["accepted"] for r in rows if r["gradient"]=="zero_last")
    counts={}
    for r in rows:
        key="/".join((r["gradient"],r["mode"],r["state"],"no_receipt" if r["receipt"] is None else "accepted" if r["receipt"]["accepted"] else "refused"))
        counts[key]=counts.get(key,0)+1
    out={"scipy":scipy.__version__,"numpy":np.__version__,"count":len(rows),"summary":counts}
    if full:out["cases"]=rows
    return out
if __name__=="__main__":print(json.dumps(replay("--full" in sys.argv),sort_keys=True,indent=2))
