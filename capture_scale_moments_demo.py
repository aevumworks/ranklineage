"""Capture actual SciPy arrays into exact binary64 hex files."""
import json,math,warnings
from pathlib import Path
import numpy as np
from scipy import stats
import scipy

def save(path,obj):path.write_text(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n",encoding="utf8")
def h(v):return float(v).hex() if math.isfinite(float(v)) else None
def capture(directory):
    directory.mkdir(parents=True,exist_ok=True)
    for exp in (-700,700):
        a=np.ldexp(np.array([-2,-1,0,8],dtype=np.float64),exp)
        norm=np.ldexp(a,-exp)
        save(directory/f"plan-{exp}.json",{"values_hex":[x.hex() for x in map(float,a)],
                                          "absolute_tolerance_hex":(1e-12).hex()})
        for name,v in (("native",a),("scaled",norm)):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",RuntimeWarning)
                save(directory/f"{name}-{exp}.json",{"zscore":[h(x) for x in stats.zscore(v)],
                    "skew":h(stats.skew(v)),"kurtosis":h(stats.kurtosis(v))})
    return scipy.__version__
if __name__=="__main__":
    import sys
    print(capture(Path(sys.argv[1])))
