"""Pinned read-only full-path least-squares prediction acceptance."""
import argparse
import hashlib
import json
import math
from pathlib import Path

LIMIT=4*1024*1024

def _unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:
            raise ValueError("duplicate JSON field")
        out[key]=value
    return out

def _read(path,pin=None):
    with Path(path).open("rb") as f:
        raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("file budget")
    digest=hashlib.sha256(raw).hexdigest()
    if pin is not None and digest!=pin:
        raise ValueError("approved design hash mismatch")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=_unique),digest

def _number(x):
    if type(x) not in (float,int) or abs(x)>1e12 or not math.isfinite(x):
        raise ValueError("bounded numeric values required")
    return float(x)

def _prepare_exact(plan_path,pin):
    from lars_endpoint_exact import solve
    if not isinstance(pin,str) or len(pin)!=64:
        raise ValueError("approved hash required")
    plan,digest=_read(plan_path,pin)
    if type(plan) is not dict or set(plan)!={"rows","fit_intercept","tolerance"} or type(plan["fit_intercept"]) is not bool:
        raise ValueError("unsupported design")
    tol=_number(plan["tolerance"])
    rows=plan["rows"]
    if not 1e-12<=tol<=1e-4 or type(rows) is not list or not 1<=len(rows)<=64:
        raise ValueError("unsupported exact plan")
    keys=[];seen=set();design=[];target=[]
    for row in rows:
        if type(row) is not dict or set(row)!={"id","features","target"}:
            raise ValueError("invalid design row")
        key,z=row["id"],row["features"]
        if type(key) is not str or not key or key in seen or type(z) is not list or not 1<=len(z)+int(plan["fit_intercept"])<=10 or not z:
            raise ValueError("invalid row identity or dimension")
        key.encode("utf-8");seen.add(key);keys.append(key)
        vec=[_number(v) for v in z]
        if plan["fit_intercept"]:vec=[1,*vec]
        if design and len(vec)!=len(design[0]):
            raise ValueError("inconsistent dimension")
        design.append(vec);target.append(_number(row["target"]))
    return digest,tol,tuple(keys),frozenset(seen),solve(design,target)

def _review_exact_observed(prepared,observed_path):
    from lars_endpoint_exact import check
    plan_sha,tol,keys,seen,solved=prepared
    obs,obs_sha=_read(observed_path)
    if type(obs) is not list or len(obs)>10000:
        raise ValueError("observation row budget")
    observed={}
    for row in obs:
        if type(row) is not dict or set(row)!={"id","prediction"}:
            raise ValueError("invalid prediction row")
        k=row["id"]
        if type(k) is not str or not k or k in observed:
            raise ValueError("invalid prediction identity")
        k.encode("utf-8");observed[k]=_number(row["prediction"])
    missing=[i for i,k in enumerate(keys) if k not in observed]
    extra=[i for i,k in enumerate(observed) if k not in seen]
    order=[k for k in keys if k in observed]!=[k for k in observed if k in seen]
    report={"plan_sha256":plan_sha,"observed_sha256":obs_sha,"rows":len(keys),
            "missing_positions":missing,"extra_positions":extra,"order_changed":order}
    if missing or extra or order:
        return {"status":"different",**report,"numerical_review":None}
    result=check(solved,[observed[k] for k in keys],tol)
    return {"status":"match" if result["accepted"] else "different",**report,
            "numerical_review":{"engine":"exact-rational","tolerance":tol,**result}}

def review_exact_batch(plan_path,observed_paths,pin):
    """One immutable approved plan snapshot per batch; no global cache."""
    if not isinstance(observed_paths,(list,tuple)) or not 1<=len(observed_paths)<=256:
        return {"status":"unavailable","results":[]}
    try:
        prepared=_prepare_exact(plan_path,pin)
    except (OSError,ValueError,UnicodeError,RecursionError,ArithmeticError):
        return {"status":"unavailable","results":[]}
    results=[]
    for path in observed_paths:
        try:
            result=_review_exact_observed(prepared,path)
        except (OSError,ValueError,UnicodeError,RecursionError,ArithmeticError):
            result={"status":"unavailable"}
        results.append(result)
    status="unavailable" if any(x["status"]=="unavailable" for x in results) else (
            "different" if any(x["status"]=="different" for x in results) else "match")
    return {"status":status,"results":results}

def review(plan_path,observed_path,pin,*,engine="numpy"):
    if engine not in ("numpy","exact"):
        return {"status":"unavailable"}
    if engine=="exact":
        try:
            return _review_exact_observed(_prepare_exact(plan_path,pin),observed_path)
        except (OSError,ValueError,UnicodeError,RecursionError,ArithmeticError):
            return {"status":"unavailable"}
    try:
        import numpy as np
    except ImportError:
        return {"status":"unavailable"}
    try:
        if not isinstance(pin,str) or len(pin)!=64:
            raise ValueError("approved hash required")
        plan,plan_sha=_read(plan_path,pin)
        obs,obs_sha=_read(observed_path)
        if not isinstance(plan,dict) or set(plan)!={"rows","fit_intercept","tolerance"} or type(plan["fit_intercept"]) is not bool:
            raise ValueError("unsupported design")
        tol=_number(plan["tolerance"])
        if not 1e-12<=tol<=1e-4:
            raise ValueError("unsupported relative tolerance")
        rows=plan["rows"]
        if type(rows) is not list or not 1<=len(rows)<=10000 or type(obs) is not list or len(obs)>10000:
            raise ValueError("row budget")
        keys=[];seen=set();X=[];y=[]
        for r in rows:
            if type(r) is not dict or set(r)!={"id","features","target"}:
                raise ValueError("invalid design row")
            k,z=r["id"],r["features"]
            if type(k) is not str or not k or k in seen or type(z) is not list or not 1<=len(z)<=128 or (X and len(z)!=len(X[0])):
                raise ValueError("invalid design identity or dimension")
            k.encode("utf-8");seen.add(k);keys.append(k);X.append([_number(v) for v in z]);y.append(_number(r["target"]))
        observed={}
        for row in obs:
            if type(row) is not dict or set(row)!={"id","prediction"}:
                raise ValueError("invalid prediction row")
            k=row["id"]
            if type(k) is not str or not k or k in observed:
                raise ValueError("invalid prediction identity")
            k.encode("utf-8");observed[k]=_number(row["prediction"])
        missing=[i for i,k in enumerate(keys) if k not in observed]
        extra=[i for i,k in enumerate(observed) if k not in seen]
        order=[k for k in keys if k in observed]!=[k for k in observed if k in seen]
        report={"plan_sha256":plan_sha,"observed_sha256":obs_sha,"rows":len(keys),
                "missing_positions":missing,"extra_positions":extra,"order_changed":order}
        A=np.asarray(X,dtype=np.float64);target=np.asarray(y,dtype=np.float64)
        if plan["fit_intercept"]:
            A=np.column_stack((np.ones(len(A)),A))
        if A.shape[0]<A.shape[1]:
            raise ValueError("full column rank required")
        beta,_,rank,singular=np.linalg.lstsq(A,target,rcond=None)
        if rank!=A.shape[1] or singular[-1]<=0 or singular[0]/singular[-1]>1e8:
            raise ValueError("rank or conditioning outside scope")
        if missing or extra or order:
            return {"status":"different",**report,"numerical_review":None}
        pred=np.asarray([observed[k] for k in keys])
        reference=A@beta
        relative=float(np.linalg.norm(pred-reference)/max(1,np.linalg.norm(reference)))
        normal=float(np.linalg.norm(A.T@(target-pred))/max(1,np.linalg.norm(A)*np.linalg.norm(target)))
        if not math.isfinite(relative) or not math.isfinite(normal):
            raise ValueError("nonfinite result")
        return {"status":"match" if relative<=tol and normal<=tol else "different",**report,
                "numerical_review":{"prediction_relative_error":relative,"normal_equation_error":normal,"tolerance":tol}}
    except (OSError,ValueError,UnicodeError,RecursionError,ImportError,OverflowError):
        return {"status":"unavailable"}
    except ArithmeticError:
        return {"status":"unavailable"}
    except Exception as e:
        if isinstance(e,np.linalg.LinAlgError):
            return {"status":"unavailable"}
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan")
    p.add_argument("observed",nargs="+")
    p.add_argument("--plan-sha256",required=True)
    p.add_argument("--engine",choices=("numpy","exact"),default="numpy")
    a=p.parse_args()
    if len(a.observed)>1:
        if a.engine!="exact":
            p.error("multiple candidates require --engine exact")
        r=review_exact_batch(a.plan,a.observed,a.plan_sha256)
    else:
        r=review(a.plan,a.observed[0],a.plan_sha256,engine=a.engine)
    print(json.dumps(r,sort_keys=True))
    return {"match":0,"different":1,"unavailable":2}[r["status"]]

if __name__=="__main__":
    raise SystemExit(main())
