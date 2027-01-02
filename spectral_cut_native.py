"""Actual eigsh residuals vs exact guarded rank count on invented matrices."""
import json,itertools
import numpy as np
import scipy
from scipy.sparse import diags
from scipy.sparse.linalg import eigsh,ArpackNoConvergence
from spectral_cut_receipt import review


def replay():
    rows=[]
    for gap in (1,100):
        spec=np.r_[np.linspace(1000000,90000000,92).astype(np.int64),
                   100000000+np.arange(5)*gap,103000000,104000000,105000000]
        matrix=np.diag(spec).tolist()
        plan={"matrix":matrix,"cut":95000000,"guard":1000000,"k":8}
        # Exact matrix count first, independent of ARPACK.
        if not review(plan,list(map(int,spec[-8:])) )["match"]:raise RuntimeError("cut control")
        A=diags(spec.astype(float),format="csr")
        for tol,ncv,seed in itertools.product((1e-6,1e-10),(20,40),range(5)):
            try:w,v=eigsh(A,k=8,which="LA",tol=tol,ncv=ncv,v0=np.random.default_rng(seed).random(100))
            except ArpackNoConvergence:
                rows.append({"gap":gap,"tol":tol,"ncv":ncv,"seed":seed,"status":"refused"});continue
            # Decimal fixed-point string of actual returned finite eigenvalue.
            result=review(plan,[format(float(x),".12f") for x in w])
            residual=float(np.max(np.linalg.norm(A@v-v*w,axis=0)/np.abs(w)))
            orth=float(np.max(np.abs(v.T@v-np.eye(8))))
            rows.append({"gap":gap,"tol":tol,"ncv":ncv,"seed":seed,
                         "status":"matched" if result["match"] else "wrong_cut",
                         "returned_above_guard":result["returned_above_guard"],
                         "residual_le_requested":residual<=tol,
                         "relative_residual":format(residual,".2e"),
                         "orthogonality_max":format(orth,".2e")})
    return {"scipy":scipy.__version__,"numpy":np.__version__,"rows":rows}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
