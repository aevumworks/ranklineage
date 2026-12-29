"""Replay public SciPy issue 27472 with precision and degenerate-tie controls."""
import json,math,warnings,sys
import numpy as np
import scipy
from scipy.stats import mannwhitneyu
from mannwhitney_receipt import reference

def replay(full=False):
    rows=[]
    for n,m in ((1,1),(511,509),(4096,4096),(8192,8192),(11586,11587),
                (11587,11587),(11588,11587),(16384,16384),(30000,29999)):
        for shape in ("constant","balanced_ties","unequal_ties"):
            if shape=="constant":x=[0]*n;y=[0]*m
            elif shape=="balanced_ties":x=[i%3 for i in range(n)];y=[i%3 for i in range(m)]
            else:x=[i%3 for i in range(n)];y=[(i+1)%4 for i in range(m)]
            for order in ("original","reverse"):
                xx=x if order=="original" else x[::-1]
                yy=y if order=="original" else y[::-1]
                expected=reference(xx,yy)
                for dtype in (np.float32,np.float64):
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore",RuntimeWarning)
                        result=mannwhitneyu(np.array(xx,dtype),np.array(yy,dtype),method="asymptotic",alternative="two-sided")
                    u,p=float(result.statistic),float(result.pvalue)
                    exp=expected["pvalue"]
                    # For all ties, both NaN (undefined) and the conventional
                    # degenerate non-rejection value 1 are distinguished from
                    # spurious rejection, not treated as equivalent numerics.
                    actual_p=("undefined" if math.isnan(p) else "one" if p==1 else "zero" if p==0 else "interior")
                    rows.append({"n":n,"m":m,"shape":shape,"order":order,"dtype":dtype.__name__,
                                 "twice_u_expected":expected["twice_u"],"twice_u_actual":int(2*u),
                                 "u_exact":2*u==expected["twice_u"],
                                 "p_status":actual_p,"p_matches_nondegenerate":None if exp is None else math.isclose(p,exp,rel_tol=1e-5,abs_tol=1e-7),
                                 "degenerate_false_rejection":exp is None and math.isfinite(p) and p<.05})
    summary={}
    for dtype in ("float32","float64"):
        cases=[r for r in rows if r["dtype"]==dtype]
        summary[dtype]={"cases":len(cases),"wrong_u":sum(not r["u_exact"] for r in cases),
          "nondegenerate_p_mismatches":sum(r["p_matches_nondegenerate"] is False for r in cases),
          "degenerate_false_rejections":sum(r["degenerate_false_rejection"] for r in cases),
          "degenerate_cases":sum(r["p_matches_nondegenerate"] is None for r in cases)}
    result={"scipy":scipy.__version__,"numpy":np.__version__,"total_cases":len(rows),
            "summary":summary,"issue_examples":[r for r in rows if r["n"]==r["m"]==11587 and r["shape"]=="constant" and r["order"]=="original"]}
    if full:result["cases"]=rows
    return result
if __name__=="__main__":print(json.dumps(replay("--full" in sys.argv),sort_keys=True,indent=2))
