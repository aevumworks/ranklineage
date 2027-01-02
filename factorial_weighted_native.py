"""Actual SciPy samples under explicit rational independent level weights."""
from fractions import Fraction
import itertools,json
import numpy as np
import scipy
from scipy.stats import sobol_indices,rv_discrete
from factorial_weighted import calculate
from factorial_sensitivity_native import make

def make_weighted(weights,fun):
    plan,values=make(tuple(map(len,weights)),fun)
    for axis,w in zip(plan["axes"],weights):axis["weights"]=list(w)
    return plan,values

def replicated_oracle(plan):
    # Expand only the small synthetic controls, independently of the integer sums.
    expanded=[]
    for row in plan["rows"]:
        repeat=1
        for a,level in zip(plan["axes"],row["levels"]):repeat*=a["weights"][a["levels"].index(level)]
        expanded.extend([(tuple(row["levels"]),Fraction(row["value"]))]*repeat)
    n=len(expanded);mean=sum(v for _,v in expanded)/n
    variance=sum((v-mean)**2 for _,v in expanded)/n
    result=[]
    for i,a in enumerate(plan["axes"]):
        def conditional(project):
            groups={}
            for k,v in expanded:groups.setdefault(project(k),[]).append(v)
            return sum(Fraction(len(v),n)*(sum(v)/len(v)-mean)**2 for v in groups.values())/variance
        result.append(dict(axis=a["name"],first=str(conditional(lambda k:k[i])),
                           total=str(1-conditional(lambda k:k[:i]+k[i+1:]))))
    return result,n

def run():
    cases=[
        (((1,3),(2,1)),lambda x:(2*x[0]-1)+2*(2*x[1]-1)),
        (((1,3),(2,1)),lambda x:(2*x[0]-1)*(2*x[1]-1)),
        (((1,2,3),(3,1,2,1)),lambda x:x[0]+2*x[1]+x[0]*x[1]),
        (((2,1),(1,2,1),(1,1,2,3)),lambda x:x[0]+3*x[1]*x[2]),
        (((1,2),(2,1),(3,1),(2,3)),lambda x:sum(x[:2])+3*x[2]*x[3]),
    ]
    out=[]
    for i,(weights,fun) in enumerate(cases):
        plan,values=make_weighted(weights,fun);exact=calculate(plan);independent,mass=replicated_oracle(plan)
        assert exact["indices"]==independent
        for n in (256,2048):
            for seed in (27,52):
                seen=[]
                def f(x):
                    seen.append(x.shape[1])
                    return np.array([values[tuple(map(int,k))] for k in x.T],dtype=float)
                dists=[rv_discrete(values=(np.arange(len(w)),np.asarray(w)/sum(w))) for w in weights]
                result=sobol_indices(func=f,n=n,dists=dists,rng=seed)
                estimate=[list(map(float,result.first_order)),list(map(float,result.total_order))]
                expect=[[float(Fraction(r[key])) for r in exact["indices"]] for key in ("first","total")]
                err=max(abs(a-b) for x,y in zip(estimate,expect) for a,b in zip(x,y))
                out.append(dict(case=i,weights=weights,n=n,seed=seed,grid_rows=len(values),
                                replicated_rows=mass,evaluations=sum(seen),exact=exact["indices"],
                                first=[round(v,8) for v in estimate[0]],total=[round(v,8) for v in estimate[1]],
                                max_abs_error=round(err,8)))
    return dict(scipy=scipy.__version__,numpy=np.__version__,observations=out)

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
