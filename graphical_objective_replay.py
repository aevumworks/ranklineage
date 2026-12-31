"""Native sklearn GraphicalLasso objective convention, synthetic SPD inputs only."""
import itertools,json,math
import numpy as np
import sklearn
from sklearn.covariance import graphical_lasso
from graphical_objective_receipt import objectives,review

def run():
    counts={}
    example=[]
    for n in (2,3,5,8):
        total=dict(calls=0,penalized_matches=0,gaussian_matches=0,legacy_matches=0,
                   independent_oracle_matches=0,finite_gap=0)
        for scale,rho,alpha,mode in itertools.product((0.5,1,2),(0,0.1,0.2),(0,0.03,0.1,0.4),("cd","lars")):
            # SPD with explicit equicorrelation and positive scale.
            a=scale*((1-rho)*np.eye(n)+rho*np.ones((n,n)))
            cov,prec,costs=graphical_lasso(a,alpha=alpha,mode=mode,return_costs=True)
            observed,gap=costs if alpha==0 and isinstance(costs,tuple) else costs[-1]
            vals=objectives(a.tolist(),prec.tolist(),alpha)
            oracle=float(np.trace(a@prec)-np.linalg.slogdet(prec)[1]+alpha*(np.abs(prec).sum()-np.abs(np.diag(prec)).sum()))
            r=review(a.tolist(),prec.tolist(),alpha,float(observed),"penalized")
            total["calls"]+=1
            total["penalized_matches"]+="penalized" in r["matching_conventions"]
            total["gaussian_matches"]+="gaussian_nll2" in r["matching_conventions"]
            total["legacy_matches"]+="legacy_shifted" in r["matching_conventions"]
            total["independent_oracle_matches"]+=abs(oracle-vals["penalized"])<=1e-8
            total["finite_gap"]+=math.isfinite(gap)
            if scale==1 and rho==0 and alpha==0 and mode=="cd":
                example.append(dict(dimension=n,reported=round(float(observed),9),expected=round(vals["penalized"],9),shift=round(float(observed)-vals["penalized"],9)))
        counts[str(n)]=total
    return dict(sklearn=sklearn.__version__,counts=counts,examples=example)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
