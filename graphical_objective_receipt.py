"""Review a graphical-lasso objective against an explicitly selected convention."""
import math

CONVENTIONS=("penalized","gaussian_nll2","legacy_shifted")
MAX_DIM=128


def finite(x):
    if type(x) not in (float,int) or not math.isfinite(x):
        raise ValueError("finite real number required")
    return float(x)


def symmetric(a):
    if type(a) is not list or not 1<=len(a)<=MAX_DIM:
        raise ValueError("bounded square matrix")
    n=len(a)
    if any(type(r) is not list or len(r)!=n for r in a):
        raise ValueError("square matrix")
    m=[[finite(x) for x in row] for row in a]
    if any(not math.isclose(m[i][j],m[j][i],rel_tol=1e-12,abs_tol=1e-12)
           for i in range(n) for j in range(i)):
        raise ValueError("symmetric matrix required")
    return m


def logdet_spd(m):
    n=len(m)
    l=[[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            z=m[i][j]-math.fsum(l[i][k]*l[j][k] for k in range(j))
            if i==j:
                if z<=0 or not math.isfinite(z):
                    raise ValueError("positive definite matrix required")
                l[i][j]=math.sqrt(z)
            else:
                l[i][j]=z/l[j][j]
    return 2*math.fsum(math.log(l[i][i]) for i in range(n))


def objectives(empirical,precision,alpha):
    s=symmetric(empirical);p=symmetric(precision);a=finite(alpha);n=len(s)
    if len(p)!=n or a<0:
        raise ValueError("dimension or penalty mismatch")
    # Narrow scope: empirical covariance must also be positive definite.
    logdet_spd(s)
    logdet=logdet_spd(p)
    trace=math.fsum(s[i][j]*p[j][i] for i in range(n) for j in range(n))
    penalty=a*math.fsum(abs(p[i][j]) for i in range(n) for j in range(n) if i!=j)
    core=math.fsum((trace,-logdet,penalty))
    constant=n*math.log(2*math.pi)
    vals=dict(penalized=core,gaussian_nll2=core+constant,legacy_shifted=core+2*constant)
    if not all(math.isfinite(x) for x in vals.values()):
        raise ValueError("nonfinite objective")
    return vals


def review(empirical,precision,alpha,observed,convention,atol=1e-8):
    if convention not in CONVENTIONS:
        raise ValueError("explicit objective convention")
    tol=finite(atol);v=finite(observed)
    if tol<0:
        raise ValueError("nonnegative tolerance")
    vals=objectives(empirical,precision,alpha)
    want=vals[convention]
    return dict(matched=abs(v-want)<=tol,expected=want,observed=v,
                matching_conventions=[k for k in CONVENTIONS if abs(v-vals[k])<=tol],
                dimension=len(empirical),absolute_difference=abs(v-want))


def main():
    import argparse,hashlib,json
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("observed",type=Path)
    parser.add_argument("--plan-sha256",required=True)
    args=parser.parse_args()
    def read(path):
        with path.open("rb") as f:
            raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:
            raise ValueError("bounded receipt")
        def unique(items):
            out={}
            for k,v in items:
                if k in out:raise ValueError("duplicate field")
                out[k]=v
            return out
        return raw,json.loads(raw,object_pairs_hook=unique)
    try:
        raw,p=read(args.plan)
        _,o=read(args.observed)
        if hashlib.sha256(raw).hexdigest()!=args.plan_sha256:
            raise ValueError("approved plan pin")
        if (type(p) is not dict or set(p)!={"empirical","alpha","convention","atol"}
                or type(o) is not dict or set(o)!={"precision","cost"}):
            raise ValueError("explicit plan and observation")
        result=review(p["empirical"],o["precision"],p["alpha"],o["cost"],p["convention"],p["atol"])
    except (ValueError,TypeError,OSError,OverflowError,RecursionError):
        parser.exit(2,"objective evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
