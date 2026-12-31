"""Actual xarray covariance on independently invented label rosters."""
import json
from labeled_covariance_receipt import review

def replay():
    import xarray as xr
    import numpy as np
    rows=[]
    def arr(rows):
        return xr.DataArray([float(v) for _,v in rows],dims="day",coords={"day":[k for k,_ in rows]})
    for xkeys,ykeys,wkeys in (
        ("abcd","abcd","abcd"),("abcd","abcd","bc"),("abcd","bcde","bcd"),
        ("abcd","bcde","cd"),("abcd","dcba","dc"),("abcd","abcd","fedc")):
        for weight_values in ((1,1,1,1,1,1),(1,3,2,4,1,2),(3,1,4,1,5,9)):
            x=[[k,ord(k)-95] for k in xkeys]
            y=[[k,(ord(k)-96)**2-5] for k in ykeys]
            w=[[k,weight_values[ord(k)-97]] for k in wkeys]
            for d in (0,1):
                plan={"x":x,"y":y,"weights":w,"ddof":d}
                a,b,c=map(arr,(x,y,w))
                for route in ("implicit","explicit"):
                    p,q,r=xr.align(a,b,c,join="inner") if route=="explicit" else (a,b,c)
                    value=float(xr.cov(p,q,dim="day",weights=r,ddof=d).item())
                    rows.append({"plan":plan,"route":route,"receipt":review(plan,value)})
    return {"xarray":xr.__version__,"numpy":np.__version__,"cases":rows}
def summarize(report):
    cases=report["cases"]
    return {**{k:v for k,v in report.items() if k!="cases"},"counts":[
        {"route":route,"ddof":d,"calls":sum(x["route"]==route and x["plan"]["ddof"]==d for x in cases),
         "mismatches":sum(x["route"]==route and x["plan"]["ddof"]==d and not x["receipt"]["match"] for x in cases)}
        for route in ("implicit","explicit") for d in (0,1)]}
if __name__=="__main__":
    import sys
    report=replay()
    print(json.dumps(summarize(report) if "--summary" in sys.argv else report,sort_keys=True,separators=(",",":")))
