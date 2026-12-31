"""Local xarray and Bottleneck comparisons; no network or real records."""
import json,math,warnings
from rolling_variance_receipt import review

def replay():
    import xarray as xr
    import numpy as np
    import bottleneck as bn
    rows=[]
    for values in ([1,2,3,4,7,11],[3,None,-2,0,None,8],[7]*6,[-5,-4,4,5,6,10]):
        for window in (2,3,4):
            for minimum in (window,1):
                for ddof in (0,1,2):
                    plan={"values":values,"window":window,"min_periods":minimum,"ddof":ddof}
                    a=np.array([float("nan") if x is None else x for x in values],dtype=float)
                    for fast in (False,True):
                        with warnings.catch_warnings(), xr.set_options(use_bottleneck=fast,use_numbagg=False):
                            warnings.simplefilter("ignore",RuntimeWarning)
                            result=xr.DataArray(a,dims="time").rolling(time=window,min_periods=minimum).var(ddof=ddof).values
                        observed=[None if math.isnan(x) else float(x) for x in result]
                        rows.append({"plan":plan,"fast":fast,"observed":observed,"receipt":review(plan,observed)})
    return {"xarray":xr.__version__,"bottleneck":bn.__version__,"numpy":np.__version__,"cases":rows}
def summarize(report):
    cases=report["cases"]
    return {**{k:v for k,v in report.items() if k!="cases"},
            "counts":[{"fast":fast,"ddof":d,"calls":sum(r["fast"]==fast and r["plan"]["ddof"]==d for r in cases),
                       "mismatches":sum(r["fast"]==fast and r["plan"]["ddof"]==d and not r["receipt"]["match"] for r in cases)}
                      for fast in (False,True) for d in (0,1,2)]}

if __name__=="__main__":
    import sys
    report=replay()
    print(json.dumps(summarize(report) if "--summary" in sys.argv else report,sort_keys=True,separators=(",",":")))
