"""Exact inverse-CDF quantile of bounded integer weights and ordered finite/infinite values."""
from bisect import bisect_left

MAX_COUNT=4096
MAX_WEIGHT=2**31-1

def key(v):
    if type(v) is int and -(2**53)<=v<=2**53:return (0,v)
    if type(v) is str and v=="-inf":return (-1,0)
    if type(v) is str and v=="+inf":return (1,0)
    raise ValueError("exact bounded integer or explicit infinity required")

def _prepare(values,weights):
    if (type(values) is not list or type(weights) is not list
            or not 1<=len(values)==len(weights)<=MAX_COUNT):
        raise ValueError("bounded source required")
    items=[]
    for value,weight in zip(values,weights):
        order=key(value)
        if type(weight) is not int or not 0<=weight<=MAX_WEIGHT:raise ValueError("integer weight required")
        if weight:items.append((order,value,weight))
    if not items:raise ValueError("positive total weight required")
    cumulative=[]
    ordered=[]
    total=0
    for _,value,weight in sorted(items,key=lambda row:row[0]):
        total+=weight
        cumulative.append(total)
        ordered.append(value)
    return ordered,cumulative


def _quantile(prepared,numerator,denominator):
    if (type(numerator) is not int or type(denominator) is not int
            or not 0<=numerator<=denominator<=10**9 or denominator==0):
        raise ValueError("rational quantile required")
    ordered,cumulative=prepared
    rank=max(1,(numerator*cumulative[-1]+denominator-1)//denominator)
    return ordered[bisect_left(cumulative,rank)]


def reference(values,weights,numerator,denominator):
    return _quantile(_prepare(values,weights),numerator,denominator)


def qualify(observed,expected):
    try:key(observed)
    except ValueError:return False
    return type(observed) is type(expected) and observed==expected

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out

def refuse(_):raise ValueError("only explicit integer and infinity tokens")

def compare(plan_bytes,capture_bytes,pin):
    import hashlib,json
    if (type(plan_bytes) is not bytes or type(capture_bytes) is not bytes
            or not 0<len(plan_bytes)<=512*1024 or not 0<len(capture_bytes)<=512*1024):
        raise ValueError("bounded byte inputs required")
    if hashlib.sha256(plan_bytes).hexdigest()!=pin:raise ValueError("approved plan digest differs")
    def load(raw):return json.loads(raw.decode("utf8"),object_pairs_hook=unique,
                                    parse_constant=refuse,parse_float=refuse)
    plan,capture=load(plan_bytes),load(capture_bytes)
    if type(plan) is not dict or set(plan)!={"values","weights","probabilities"}:
        raise ValueError("literal weighted source plan required")
    q=plan["probabilities"]
    if type(q) is not list or not 1<=len(q)<=128:raise ValueError("probability budget")
    prepared=_prepare(plan["values"],plan["weights"])
    expected=[]
    for fraction in q:
        if type(fraction) is not list or len(fraction)!=2:raise ValueError("rational pair required")
        expected.append(_quantile(prepared,*fraction))
    if type(capture) is not list or len(capture)>128:raise ValueError("bounded observed list required")
    for value in capture:
        # Explicit null is a failed or unavailable observation; infinity must
        # retain its explicit sign. No floating-point value is coerced.
        if value is not None:key(value)
    mismatches=[i for i,v in enumerate(expected) if i>=len(capture) or not qualify(capture[i],v)]
    return {"matched":not mismatches and len(capture)==len(expected),"mismatch_indices":mismatches,
            "expected_count":len(expected),"observed_count":len(capture),
            "plan_sha256":pin,"capture_sha256":hashlib.sha256(capture_bytes).hexdigest()}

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
    except (ValueError,OSError,UnicodeError,RecursionError) as error:
        p.exit(2,"weighted quantile evidence unavailable ("+type(error).__name__+")\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
