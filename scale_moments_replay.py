"""Actual SciPy scale-boundary matrix; exact oracle uses binary64 rational values."""
import json,math,warnings
import numpy as np
import scipy
from scipy import stats
from scale_moments_receipt import reference,classify

PATTERNS=[[-3,-1,1,3],[-2,-1,0,8],[0,1,1,9],[-5,-5,1,1,8],
          [1,2,4,8,16,32],[0,0,0,1,-1,7]]
EXPONENTS=(-700,-530,-300,0,300,530,700)

def replay():
    rows=[]
    for i,pattern in enumerate(PATTERNS):
        baseline=reference([float(v) for v in pattern])
        for exponent in EXPONENTS:
            values=[math.ldexp(float(v),exponent) for v in pattern]
            expected=reference(values)
            if expected!=baseline:raise ValueError("exact power-of-two invariance failed")
            a=np.asarray(values,dtype=np.float64)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",RuntimeWarning)
                old={"zscore":[float(x) for x in stats.zscore(a)],
                     "skew":float(stats.skew(a)),"kurtosis":float(stats.kurtosis(a))}
                # Explicit positive power-of-two rescaling for this synthetic matrix.
                b=np.ldexp(a,-exponent)
                candidate={"zscore":[float(x) for x in stats.zscore(b)],
                           "skew":float(stats.skew(b)),"kurtosis":float(stats.kurtosis(b))}
            rows.append({"pattern":i,"exponent":exponent,
                         "native":{k:classify(old[k],expected[k]) for k in expected},
                         "scaled":{k:classify(candidate[k],expected[k]) for k in expected}})
    return {"scipy":scipy.__version__,"numpy":np.__version__,"rows":rows}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
