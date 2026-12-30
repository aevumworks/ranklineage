"""Native equal-size binary-sample group-swap replay near an independently pinned threshold."""
import argparse,collections,hashlib,importlib.util,itertools,json,sys
from pathlib import Path
import numpy as np
import scipy
from scipy.stats import mannwhitneyu
from mannwhitney_receipt import reference,review

SOURCE_PINS={"main":"b656235877ef474a6368a40cf5f37977488d7ff98b97aca32fc6503b84813015",
             "pr":"f0dfadf1e8a3b32514c9bdf688efbb39653f8a351be997a62139d47cda942d69"}
def run():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--route",choices=("stable","main","pr"),default="stable");p.add_argument("--source",type=Path);args=p.parse_args()
    fn=mannwhitneyu
    if args.route!="stable":
        if args.source is None or scipy.__version__!="1.18.1" or hashlib.sha256(args.source.read_bytes()).hexdigest()!=SOURCE_PINS[args.route]:raise ValueError("pinned source module and 1.18.1 runtime required")
        spec=importlib.util.spec_from_file_location("scipy.stats._swap_"+args.route,args.source)
        mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod);fn=mod.mannwhitneyu
    elif args.source is not None:raise ValueError("source is only used for a pinned module replay")
    counts=collections.Counter();examples=[]
    for (n,a,b),delta,dtype,reverse in itertools.product(((4105,795,726),(4113,507,450),(4119,228,189),(4127,1668,1581)),(-1,0,1),(np.float32,np.float64),(False,True)):
        a+=delta;b-=delta;x=[0]*(n-a)+[1]*a;y=[0]*(n-b)+[1]*b
        if reverse:x.reverse();y.reverse()
        rx,ry=reference(x,y),reference(y,x)
        assert rx["twice_u"]+ry["twice_u"]==2*n*n and rx["pvalue"]==ry["pvalue"]
        vals=[];label=dtype.__name__
        for inputs,ones in (((x,y),(a,b)),((y,x),(b,a))):
            native=fn(np.array(inputs[0],dtype=dtype),np.array(inputs[1],dtype=dtype),method="asymptotic",alternative="two-sided",use_continuity=True)
            value=float(native.pvalue);u=float(native.statistic);vals.append(value)
            plan={"x":[[0,n-ones[0]],[1,ones[0]]],"y":[[0,n-ones[1]],[1,ones[1]]],
                  "decision":{"threshold":"0.05","guard_band":"0.000000000001"}}
            raw=json.dumps(plan).encode();pin=hashlib.sha256(raw).hexdigest()
            observed=json.dumps({"plan_sha256":pin,"twice_u":int(2*u),"pvalue_hex":value.hex()}).encode()
            result=review(raw,observed,pin)
            assert result["decision_matches"]==((value<.05)==(rx["pvalue"]<.05))
            counts[label+"-calls"]+=1
            counts[label+"-u-exact"]+=int(result["u_matches"])
            counts[label+"-decision-different"]+=int(not result["decision_matches"])
            counts[label+"-receipt-matched"]+=int(result["matched"])
        counts[label+"-swap-disagrees"]+=int((vals[0]<.05)!=(vals[1]<.05))
        if n==4105 and delta==0 and not reverse:examples.append({"dtype":label,"p":vals,"reference":rx["pvalue"]})
    assert counts["float64-receipt-matched"]==48 and counts["float64-swap-disagrees"]==0
    print(json.dumps({"scipy_runtime":scipy.__version__,"numpy":np.__version__,"route":args.route,"counts":dict(counts),"examples":examples},sort_keys=True))
if __name__=="__main__":run()
