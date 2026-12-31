"""Exact-rational population moments of bounded, finite binary64 observations."""
from fractions import Fraction
import math

MAX_COUNT=4096

def reference(values):
    if (type(values) is not list or not 2<=len(values)<=MAX_COUNT
            or any(type(v) is not float or not math.isfinite(v) for v in values)):
        raise ValueError("2..4096 finite binary64 values required")
    # All binary64 denominators are powers of two. Align once to a shared
    # denominator and cancel the common centering factor in each final ratio.
    ratios=[v.as_integer_ratio() for v in values]
    denominator=max(q for _,q in ratios)
    aligned=[p*(denominator//q) for p,q in ratios]
    n=len(aligned);total=sum(aligned)
    centered=[n*v-total for v in aligned]
    # Compute integer powers; no intermediate Fraction GCD/reduction is needed.
    s2=s3=s4=0
    for v in centered:
        sq=v*v
        s2+=sq;s3+=sq*v;s4+=sq*sq
    if not s2:raise ValueError("constant sample: standardized moments undefined")
    z=[math.copysign(math.sqrt(float(Fraction(n*v*v,s2))), -1 if v<0 else 1) for v in centered]
    skew=math.copysign(math.sqrt(float(Fraction(n*s3*s3,s2**3))), -1 if s3<0 else 1)
    kurtosis=float(Fraction(n*s4-3*s2*s2,s2*s2))
    return {"zscore":z,"skew":skew,"kurtosis":kurtosis}

def classify(actual,expected,tolerance=1e-12):
    if type(tolerance) is not float or not math.isfinite(tolerance) or not 0<=tolerance<=0.001:
        raise ValueError("bounded explicit absolute tolerance required")
    aa=actual if type(actual) is list else [actual]
    ee=expected if type(expected) is list else [expected]
    if len(aa)!=len(ee) or any(type(v) is not float for v in aa):return "shape"
    if any(not math.isfinite(v) for v in aa):return "nonfinite"
    return "matched" if all(abs(a-e)<=tolerance for a,e in zip(aa,ee)) else "different"

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate key")
        result[k]=v
    return result

def refuse_constant(_):raise ValueError("non-JSON number")

def hex64(token):
    if type(token) is not str or not 1<=len(token)<=32:
        raise ValueError("canonical finite float.hex() required")
    try:v=float.fromhex(token)
    except (ValueError,OverflowError) as error:raise ValueError("invalid binary64 token") from error
    if not math.isfinite(v) or v.hex()!=token:
        raise ValueError("canonical finite float.hex() required")
    return v

def compare(plan_bytes,capture_bytes,plan_pin):
    import hashlib,json
    if (type(plan_bytes) is not bytes or type(capture_bytes) is not bytes
            or not 0<len(plan_bytes)<=512*1024 or not 0<len(capture_bytes)<=512*1024):
        raise ValueError("bounded JSON byte inputs required")
    if hashlib.sha256(plan_bytes).hexdigest()!=plan_pin:raise ValueError("approved source pin mismatch")
    plan=json.loads(plan_bytes.decode("utf8"),object_pairs_hook=unique,parse_constant=refuse_constant)
    capture=json.loads(capture_bytes.decode("utf8"),object_pairs_hook=unique,parse_constant=refuse_constant)
    if type(plan) is not dict or set(plan)!={"values_hex","absolute_tolerance_hex"}:
        raise ValueError("explicit source and tolerance required")
    if type(plan["values_hex"]) is not list or not 2<=len(plan["values_hex"])<=MAX_COUNT:
        raise ValueError("source count budget")
    values=[hex64(v) for v in plan["values_hex"]]
    tolerance=hex64(plan["absolute_tolerance_hex"])
    expected=reference(values)
    if type(capture) is not dict or set(capture)!=set(expected) or type(capture["zscore"]) is not list:
        raise ValueError("exact observed metric fields required")
    if len(capture["zscore"])>MAX_COUNT:raise ValueError("capture count budget")
    def observation(value):
        # Explicit null represents an unavailable/nonfinite observation, never success.
        return float("nan") if value is None else hex64(value)
    actual={"zscore":[observation(v) for v in capture["zscore"]],
            "skew":observation(capture["skew"]),"kurtosis":observation(capture["kurtosis"])}
    metrics={k:classify(actual[k],expected[k],tolerance) for k in expected}
    return {"plan_sha256":plan_pin,"capture_sha256":hashlib.sha256(capture_bytes).hexdigest(),
            "source_count":len(values),"metrics":metrics,"matched":all(v=="matched" for v in metrics.values())}

def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("capture",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    def read(path):
        if not path.is_file():raise ValueError("regular local input required")
        with path.open("rb") as f:return f.read(512*1024+1)
    try:result=compare(read(a.plan),read(a.capture),a.plan_sha256)
    except (ValueError,OSError,UnicodeError,RecursionError,OverflowError) as error:
        p.exit(2,"moment evidence unavailable ("+type(error).__name__+")\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])

if __name__=="__main__":raise SystemExit(main())
