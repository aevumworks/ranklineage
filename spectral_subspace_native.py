"""Actual ARPACK deliveries checked using exact binary64 rational inputs."""
from fractions import Fraction
import itertools,json
import numpy as np
import scipy
from scipy.sparse import diags,csr_matrix
from scipy.sparse.linalg import eigsh,ArpackNoConvergence
from spectral_subspace_receipt import review


def exact(x):
    # float.as_integer_ratio captures the actual delivered binary64 value.
    a,b=float(x).as_integer_ratio();return f"{a}/{b}"


def replay():
    rows=[]
    for gap in (1,100):
        spec=np.r_[np.linspace(1000000,90000000,92).astype(np.int64),
                   100000000+np.arange(5)*gap,103000000,104000000,105000000]
        plan={"matrix":np.diag(spec).tolist(),"cut":95000000,"guard":1000000,"k":8,
              "max_gram_row_sum":"1/100000000","max_leakage_sq":"1/1000000"}
        A=diags(spec.astype(float),format="csr")
        for tol,ncv,seed in itertools.product((1e-6,1e-10),(20,40),range(5)):
            try:w,v=eigsh(A,k=8,which="LA",ncv=ncv,tol=tol,v0=np.random.default_rng(seed).random(100))
            except ArpackNoConvergence:
                rows.append({"gap":gap,"tol":tol,"ncv":ncv,"seed":seed,"status":"refused"});continue
            result=review(plan,{"values":[exact(x) for x in w],
                                "vectors":[[exact(x) for x in col] for col in v.T]})
            bound=result["leakage_sq_bound"]
            # For the diagonal synthetic matrix the true wanted coordinate
            # subspace is independently known, so measure actual sine leakage.
            q,_=np.linalg.qr(v)
            actual=float(np.sum(q[:-8,:]**2))
            if bound is not None and actual>float(Fraction(bound))+1e-13:
                raise RuntimeError("known reference projection exceeds exact bound")
            rows.append({"gap":gap,"tol":tol,"ncv":ncv,"seed":seed,"status":result["status"],
                         "leakage_sq_bound":None if bound is None else format(float(Fraction(bound)),".3e"),
                         "measured_leakage_sq":format(actual,".3e"),
                         "exact_bound_checked_against_known_subspace":bound is not None})
    # Exact integer non-diagonal matrix: four 3/5,4/5 rotations of
    # low/high eigenvalues divisible by 25. Known low-space basis.
    m=np.zeros((8,8),dtype=np.int64);low_basis=np.zeros((8,4))
    for i,(lo,hi) in enumerate(zip((25,50,75,100),(250,275,300,325))):
        j=i+4;m[i,i]=(9*lo+16*hi)//25;m[j,j]=(16*lo+9*hi)//25
        m[i,j]=m[j,i]=12*(hi-lo)//25
        low_basis[i,i]=.6;low_basis[j,i]=-.8
    plan={"matrix":m.tolist(),"cut":175,"guard":25,"k":4,
          "max_gram_row_sum":"1/100000000","max_leakage_sq":"1/1000000"}
    w,v=eigsh(csr_matrix(m.astype(float)),k=4,ncv=8,which="LA",tol=1e-10,
              v0=np.random.default_rng(4).random(8))
    receipt=review(plan,{"values":[exact(x) for x in w],"vectors":[[exact(x) for x in col] for col in v.T]})
    q,_=np.linalg.qr(v);true_leakage=float(np.sum((low_basis.T@q)**2))
    if not receipt["match"] or true_leakage>float(Fraction(receipt["leakage_sq_bound"]))+1e-13:
        raise RuntimeError("non-diagonal known-subspace control")
    return {"scipy":scipy.__version__,"numpy":np.__version__,"rows":rows,
            "non_diagonal_control":{"match":True,"known_projection_bound_checked":True}}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
