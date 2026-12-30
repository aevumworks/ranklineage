"""Compare native replay reports while preserving exact decision and receipt counts."""
import argparse,json,math
from pathlib import Path
def compare(actual,expected):
    # Counts and runtime identity are categorical evidence, not floating-point tolerances.
    if set(actual)!=set(expected):return False
    for key in ("counts","numpy","route","scipy_runtime"):
        if actual[key]!=expected[key]:return False
    a,b=actual["examples"],expected["examples"]
    if len(a)!=len(b):return False
    for x,y in zip(a,b):
        if x["dtype"]!=y["dtype"] or len(x["p"])!=len(y["p"]):return False
        tol=1e-8 if x["dtype"]=="float32" else 1e-14
        for u,v in zip(x["p"],y["p"]):
            if not (math.isfinite(u) and math.isfinite(v) and (u<.05)==(v<.05) and math.isclose(u,v,rel_tol=0,abs_tol=tol)):return False
        if (x["reference"]<.05)!=(y["reference"]<.05) or not math.isclose(x["reference"],y["reference"],rel_tol=0,abs_tol=1e-14):return False
    return True
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("actual",type=Path);p.add_argument("expected",type=Path,nargs="+");a=p.parse_args()
    actual=json.loads(a.actual.read_text());expected=[json.loads(path.read_text()) for path in a.expected]
    print(json.dumps(actual,sort_keys=True))
    return int(not any(compare(actual,report) for report in expected))
if __name__=="__main__":raise SystemExit(main())
