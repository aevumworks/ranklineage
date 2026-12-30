"""Independent Mann–Whitney two-sided asymptotic reference for bounded integer samples."""
from collections import Counter
from fractions import Fraction
from math import erfc, sqrt, isclose, isfinite
import argparse, hashlib, json, re
from pathlib import Path

MAX_COUNT=200_000
MAX_ABS=2**24

def reference(x,y):
    """Exact doubled U and tie-adjusted variance; null p for zero variance.

    Inputs are integer observations exactly representable in float32. Only
    the two-sided asymptotic normal approximation with continuity correction.
    No inference about whether sampling assumptions hold.
    """
    if not 1<=len(x)<=MAX_COUNT or not 1<=len(y)<=MAX_COUNT:
        raise ValueError("sample count")
    if any(type(v) is not int or abs(v)>MAX_ABS for group in (x,y) for v in group):
        raise ValueError("bounded exact integer observations")
    return _from_counts(Counter(x),Counter(y))

def _from_counts(a,b):
    lower=twice_u=ties=0
    for v in sorted(a.keys()|b.keys()):
        ac,bc=a.get(v,0),b.get(v,0)
        twice_u+=ac*(2*lower+bc)
        lower+=bc
        t=ac+bc
        ties+=t**3-t
    n,m=sum(a.values()),sum(b.values());total=n+m
    variance=Fraction(n*m,12)*(total+1-Fraction(ties,total*(total-1)))
    if not variance:
        p=None
    else:
        # Umax = nm/2 + abs(Ux - nm/2); clip negative corrected z.
        delta=max(0,abs(twice_u-n*m)-1)/2
        p=erfc(delta/sqrt(float(variance))/sqrt(2))
    return {"twice_u":twice_u,"variance_numerator":variance.numerator,
            "variance_denominator":variance.denominator,"pvalue":p}

def strict_json(data, max_bytes):
    if type(data) is not bytes or not 1<=len(data)<=max_bytes:
        raise ValueError("JSON size")
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    def invalid(_):
        raise ValueError("nonfinite JSON")
    return json.loads(data.decode("utf-8"),object_pairs_hook=pairs,parse_constant=invalid)


def counts(group):
    if type(group) is not list or not 1<=len(group)<=MAX_COUNT:
        raise ValueError("frequency roster")
    out={};total=0
    for row in group:
        if type(row) is not list or len(row)!=2:raise ValueError("frequency pair")
        value,count=row
        if type(value) is not int or abs(value)>MAX_ABS or type(count) is not int or not 1<=count<=MAX_COUNT:
            raise ValueError("frequency value/count")
        if value in out:raise ValueError("duplicate frequency value")
        total+=count
        if total>MAX_COUNT:raise ValueError("sample count")
        out[value]=count
    return out


def review(approved, observed, pin):
    """Bound an independent frequency plan to a saved, nonauthoritative result."""
    if hashlib.sha256(approved).hexdigest()!=pin:raise ValueError("approved digest")
    plan=strict_json(approved,4*1024*1024)
    if type(plan) is not dict or set(plan) not in ({"x","y"},{"x","y","decision"}):raise ValueError("frequency plan")
    a,b=counts(plan["x"]),counts(plan["y"])
    expected=_from_counts(a,b)
    got=strict_json(observed,4096)
    if type(got) is not dict or set(got)!={"plan_sha256","twice_u","pvalue_hex"} or got["plan_sha256"]!=pin:
        raise ValueError("result identity")
    u=got["twice_u"]
    if type(u) is not int or not 0<=u<=2*sum(a.values())*sum(b.values()):raise ValueError("doubled U")
    raw=got["pvalue_hex"]
    if raw is None:p=None
    else:
        if type(raw) is not str or not 1<=len(raw)<=64:raise ValueError("pvalue encoding")
        p=float.fromhex(raw)
        if not isfinite(p) or not 0<=p<=1 or p.hex()!=raw:raise ValueError("pvalue encoding")
    want=expected["pvalue"]
    p_match=(p is None) if want is None else (p is not None and isclose(p,want,rel_tol=1e-5,abs_tol=1e-7))
    # The absolute tolerance is for numerical agreement, not classification
    # around a scientific decision threshold. Callers must select separately.
    result={"matched":u==expected["twice_u"] and p_match,
            "u_matches":u==expected["twice_u"],"p_matches":p_match,
            "expected":expected,"approved_sha256":pin,
            "observed_sha256":hashlib.sha256(observed).hexdigest()}
    if "decision" in plan:
        d=plan["decision"]
        if type(d) is not dict or set(d)!={"threshold","guard_band"}:
            raise ValueError("approved decision policy")
        def bounded_decimal(value):
            if type(value) is not str or not re.fullmatch(r"0\.[0-9]{1,16}",value):raise ValueError("bounded decimal threshold")
            return Fraction(value)
        threshold=bounded_decimal(d["threshold"]);guard=bounded_decimal(d["guard_band"])
        if not 0<threshold<1 or not 0<guard<=min(threshold,1-threshold):
            raise ValueError("decision guard")
        reference_decision=("indeterminate" if want is None or abs(Fraction(want)-threshold)<=guard
                            else "below" if Fraction(want)<threshold else "not_below")
        observed_decision=("undefined" if p is None else "below" if Fraction(p)<threshold else "not_below")
        decision_match=reference_decision!="indeterminate" and observed_decision==reference_decision
        result.update(decision_matches=decision_match,reference_decision=reference_decision,
                      observed_decision=observed_decision,threshold=d["threshold"],guard_band=d["guard_band"])
        result["matched"] &= decision_match
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256",required=True)
    args=p.parse_args()
    try:
        with args.approved.open("rb") as f:approved=f.read(4*1024*1024+1)
        with args.observed.open("rb") as f:observed=f.read(4097)
        r=review(approved,observed,args.require_approved_sha256)
    except (OSError,ValueError,OverflowError,RecursionError):
        p.exit(2,"rank receipt evidence invalid or unavailable\n")
    print(json.dumps(r,sort_keys=True,allow_nan=False));return int(not r["matched"])


if __name__=="__main__":
    raise SystemExit(main())
