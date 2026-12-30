"""Native SciPy comparison for a fixed, fictional binary tied fixture."""
import json,math
from fractions import Fraction
from mannwhitney_binary_conditional import exact

def replay():
    import scipy,numpy as np
    from scipy.stats import mannwhitneyu,PermutationMethod,hypergeom
    x=np.array([1]*57+[0]*43,dtype=np.float64);y=np.array([1]*43+[0]*57,dtype=np.float64)
    ref=exact(100,57,43);p=float(Fraction(ref["p"]))
    if not math.isclose(p,float(2*hypergeom.sf(56,200,100,100)),rel_tol=1e-13,abs_tol=0):
        raise ValueError("hypergeometric reference disagreement")
    observed={}
    for label,method in (("auto","auto"),("asymptotic","asymptotic"),("untied_exact","exact"),
                         ("permutation",PermutationMethod(n_resamples=99999,batch=1000,rng=np.random.default_rng(42)))):
        r=mannwhitneyu(x,y,alternative="two-sided",method=method,use_continuity=True)
        if r.statistic!=ref["twice_u"]/2:raise ValueError("native U differs")
        observed[label]={"u":float(r.statistic),"p":float(r.pvalue),"reject_005":bool(r.pvalue<=.05)}
    return {"scipy":scipy.__version__,"numpy":np.__version__,"reference":ref,"observed":observed}
if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
