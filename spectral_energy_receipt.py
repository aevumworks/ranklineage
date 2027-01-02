"""Orthonormal 2-D Fourier energy with an explicit original shape and layout."""
import argparse,hashlib,json,math
from pathlib import Path

def shape_info(shape,kind):
    if type(shape) not in (list,tuple) or len(shape)!=2 or any(type(n) is not int or not 1<=n<=4096 for n in shape) or shape[0]*shape[1]>1_000_000:
        raise ValueError("bounded original 2D shape")
    if kind not in ("full","real_half"):raise ValueError("explicit layout")
    r,c=shape
    return r,c,c if kind=="full" else c//2+1

def energy(spectrum,shape,kind):
    r,c,w=shape_info(shape,kind)
    if len(spectrum)!=r or any(len(row)!=w for row in spectrum):raise ValueError("spectrum shape mismatch")
    def terms():
        for row in spectrum:
            for j,z in enumerate(row):
                z=complex(z)
                power=z.real*z.real+z.imag*z.imag
                factor=1 if kind=="full" or j==0 or (c%2==0 and j==c//2) else 2
                v=power*factor
                if not math.isfinite(v):raise ValueError("nonfinite energy")
                yield v
    result=math.fsum(terms())
    if not math.isfinite(result):raise ValueError("nonfinite energy")
    return result

def review(plan,delivered):
    if type(plan) is not dict or set(plan)!={"shape","kind","pixels"} or type(delivered) is not dict or set(delivered)!={"coefficients"}:
        raise ValueError("explicit source and spectrum")
    r,c,w=shape_info(plan["shape"],plan["kind"])
    pixels=plan["pixels"]
    if type(pixels) is not list or len(pixels)!=r or any(type(row) is not list or len(row)!=c or any(type(p) is not int or not -65535<=p<=65535 for p in row) for row in pixels):
        raise ValueError("bounded integer pixel source")
    raw=delivered["coefficients"]
    if type(raw) is not list or len(raw)!=r or any(type(row) is not list or len(row)!=w for row in raw):
        raise ValueError("coefficient shape")
    def coefficient(pair):
        if type(pair) is not list or len(pair)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in pair):raise ValueError("finite real/imaginary pair")
        return complex(*pair)
    actual=energy([[coefficient(p) for p in row] for row in raw],plan["shape"],plan["kind"])
    wanted=sum(p*p for row in pixels for p in row)
    return {"matched":math.isclose(actual,wanted,rel_tol=1e-12,abs_tol=1e-10),"expected_energy":wanted,"observed_energy":actual}

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate key")
        result[k]=v
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("spectrum",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        if any(x.stat().st_size>64*1024*1024 for x in (a.plan,a.spectrum)):raise ValueError("file budget")
        raw=a.plan.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        result=review(json.loads(raw,object_pairs_hook=unique),json.loads(a.spectrum.read_bytes(),object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,OverflowError,RecursionError):
        print('{"status":"unavailable"}');return 2
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])

if __name__=="__main__":raise SystemExit(main())
