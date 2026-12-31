"""Compare declared missing propagation against native SciPy on invented points."""
import hashlib,itertools,json
import numpy as np
import scipy
from scipy.stats import binned_statistic_dd
from bin_extrema_receipt import review

def run():
    rows=[]
    for dims,missing,order,offset in itertools.product((1,2),('none','one','all'),(False,True),(-5,0,7)):
        edges=[[-2,0,2]]*dims
        points=[[-2]*dims,[-1]*dims,[0]*dims,[2]*dims,[3]*dims]
        vals=[offset+1,offset-1,offset+4,offset+2,999]
        if missing!='none':vals[0]=None
        if missing=='all':vals[1]=None
        if order:points.reverse();vals.reverse()
        plan=dict(edges=edges,points=points,values=vals,missing='propagate')
        arr=np.asarray([np.nan if x is None else x for x in vals],dtype=float)
        for method,policy in itertools.product(('name','callable'),('propagate','omit')):
            plan['missing']=policy
            selected=~np.isnan(arr) if policy=='omit' else np.ones(len(arr),dtype=bool)
            result=[binned_statistic_dd(np.array(points)[selected],arr[selected],statistic=op if method=='name' else getattr(np,op),bins=edges).statistic for op in ('min','max')]
            def val(x):
                if np.isnan(x):return None
                if not np.isfinite(x) or x!=int(x):raise ValueError('unexpected non-integer native result')
                return int(x)
            actual=[dict(bin=list(i),min=val(result[0][i]),max=val(result[1][i])) for i in np.ndindex(*result[0].shape)]
            r=review(plan,actual)
            rows.append(dict(dims=dims,missing=missing,reversed=order,offset=offset,method=method,policy=policy,report=r))
    return dict(scipy=scipy.__version__,numpy=np.__version__,cases=len(rows),min_mismatches=sum(not all(a['min_matches'] for a in r['report']['rows']) for r in rows),max_mismatches=sum(not all(a['max_matches'] for a in r['report']['rows']) for r in rows),omit_mismatches=sum(not r['report']['matched'] and r['policy']=='omit' for r in rows),rows_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest())
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
