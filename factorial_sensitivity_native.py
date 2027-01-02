"""Compare exact factorial indices to actual native quasi-Monte Carlo estimates."""
import itertools,json
from fractions import Fraction
from factorial_sensitivity import calculate
import numpy as np
import scipy
from scipy.stats import sobol_indices,randint


def make(level_counts,fun):
    keys=list(itertools.product(*(range(k) for k in level_counts)))
    values={k:fun(k) for k in keys}
    plan=dict(axes=[dict(name=f"x{i}",levels=list(map(str,range(k)))) for i,k in enumerate(level_counts)],
              rows=[dict(levels=list(map(str,k)),value=v) for k,v in values.items()])
    return plan,values


def independent(plan):
    rows=[(tuple(r["levels"]),Fraction(r["value"])) for r in plan["rows"]]
    n=len(rows);mean=sum(v for _,v in rows)/n
    variance=sum((v-mean)**2 for _,v in rows)/n
    # Conditional pairwise squared differences: V(Y|X) = E[(Y-Y')²|X]/2.
    out=[]
    for i,a in enumerate(plan["axes"]):
        first_loss=Fraction(0);total=Fraction(0)
        for x,v in rows:
            for y,w in rows:
                if x[i]==y[i]:first_loss+=(v-w)**2
                if x[:i]+x[i+1:]==y[:i]+y[i+1:]:total+=(v-w)**2
        first=1-first_loss/(2*n*(n//len(a["levels"]))*variance)
        total=total/(2*n*len(a["levels"])*variance)
        out.append(dict(axis=a["name"],first=str(first),total=str(total)))
    return out


def run():
    cases=[
        ((2,2),lambda x:(2*x[0]-1)+2*(2*x[1]-1)),
        ((2,2),lambda x:(2*x[0]-1)*(2*x[1]-1)),
        ((3,4),lambda x:x[0]+2*x[1]+x[0]*x[1]),
        ((2,3,4),lambda x:x[0]+3*x[1]*x[2]),
        ((2,2,2,2),lambda x:sum(x[:2])+3*x[2]*x[3]),
    ]
    out=[]
    for i,(counts,fun) in enumerate(cases):
        plan,values=make(counts,fun); exact=calculate(plan)
        assert exact["indices"]==independent(plan)
        for n in (256,2048):
            for seed in (27,52):
                seen=[]
                def f(x):
                    seen.append(x.shape[1])
                    return np.array([values[tuple(map(int,k))] for k in x.T],dtype=float)
                result=sobol_indices(func=f,n=n,dists=[randint(0,k) for k in counts],rng=seed)
                estimated=[list(map(float,result.first_order)),list(map(float,result.total_order))]
                expect=[[float(Fraction(r[key])) for r in exact["indices"]] for key in ("first","total")]
                err=max(abs(a-b) for x,y in zip(estimated,expect) for a,b in zip(x,y))
                out.append(dict(case=i,levels=counts,n=n,seed=seed,grid_rows=len(values),
                                evaluations=sum(seen),exact=exact["indices"],
                                first=[round(v,8) for v in estimated[0]],
                                total=[round(v,8) for v in estimated[1]],max_abs_error=round(err,8)))
    return dict(scipy=scipy.__version__,numpy=np.__version__,observations=out)

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
