"""Native regression-score policy and unit-scale sensitivity controls."""
from itertools import product
import json
from fractions import Fraction
import math
import warnings
from r2_roster_receipt import analyze, exact


def fixture(scale=1, constant=False):
    # Two targets in different units, one optionally constant.
    y = [[-4,-scale], [0,0], [4,scale]]
    if constant: y = [[a,7] for a,b in y]
    a = [[x+2,z] for x,z in y]
    b = [[x,z+scale] for x,z in y]
    def rows(values):
        return [dict(id=str(i), values=dict(x=x,z=z)) for i,(x,z) in enumerate(values)]
    return dict(columns=["x","z"],truth=rows(y),models=["A","B"],policy="uniform_finite"), [
        dict(model="A",rows=rows(a)),dict(model="B",rows=rows(b))]


def replay():
    import numpy as np
    import sklearn
    from sklearn.metrics import r2_score
    calls = 0
    for scale, constant, shift, dx, dz in product((1,2,10), (False,True), (-5,0,5), (0,1,2), (0,1,2)):
        y = np.array([[-2+shift,-scale+shift],[shift,shift],[2+shift,scale+shift]])
        if constant:y[:,1] = 7+shift
        p = y+np.array([dx,dz*scale])
        def d(a):return {str(i):dict(x=int(x),z=int(z)) for i,(x,z) in enumerate(a)}
        scores, parts = exact(d(y),d(p),{"x","z"})
        for native, own in [("uniform_average","uniform_finite"),("variance_weighted","variance_finite")]:
            value=r2_score(y,p,multioutput=native,force_finite=True)
            if not math.isclose(value,float(scores[own]),abs_tol=1e-12,rel_tol=0):
                raise RuntimeError("native finite score mismatch")
            calls+=1
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",RuntimeWarning)
            raw=r2_score(y,p,multioutput="raw_values",force_finite=False)
        for col,v in zip(("x","z"),raw):
            expected=parts[col]["raw"]
            if expected=="undefined_perfect": ok=math.isnan(v)
            elif expected=="negative_infinity": ok=v==float("-inf")
            else:
                ok=math.isclose(v,float(Fraction(expected)),abs_tol=1e-12,rel_tol=0)
            if not ok:raise RuntimeError("native raw score mismatch")
        calls+=1
    examples={}
    for name,scale,constant in [("unit1",1,False),("unit10",10,False),("constant",1,True)]:
        plan, observations = fixture(scale,constant)
        report = analyze(plan,observations)
        arr = lambda rows: np.array([[r["values"][col] for col in ("x","z")] for r in rows])
        y = arr(plan["truth"])
        for obs in observations:
            for native, own in [("uniform_average","uniform_finite"),("variance_weighted","variance_finite")]:
                actual=r2_score(y,arr(obs["rows"]),multioutput=native,force_finite=True)
                if not math.isclose(actual,float(Fraction(report["scores"][obs["model"]][own])),abs_tol=1e-12,rel_tol=0):
                    raise RuntimeError("example score mismatch")
                calls += 1
        examples[name]=report
    return dict(sklearn=sklearn.__version__,numpy=np.__version__,native_calls=calls,examples=examples)


if __name__ == "__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
