"""Small-fixture coefficient identity: independent separable orthonormal DFT."""
import argparse,hashlib,json,math
from pathlib import Path
from spectral_energy_receipt import review as energy_review,shape_info,unique

def reference(pixels,kind):
    """Direct separable DFT in original unshifted frequency order, no FFT dependency."""
    r,c=len(pixels),len(pixels[0])
    _,_,w=shape_info((r,c),kind)
    if r>64 or c>64:raise ValueError("reference supports up to 64x64")
    def table(n,m):
        return [[complex(math.cos(-math.tau*((k*j)%n)/n),
                         math.sin(-math.tau*((k*j)%n)/n)) for j in range(n)] for k in range(m)]
    def total(v):
        vals=list(v)
        return complex(math.fsum(z.real for z in vals),math.fsum(z.imag for z in vals))
    horizontal=table(c,w);vertical=table(r,r)
    inter=[[total(p*z for p,z in zip(row,weights)) for weights in horizontal] for row in pixels]
    scale=math.sqrt(r*c)
    return [[total(inter[y][x]*weight[y] for y in range(r))/scale for x in range(w)] for weight in vertical]

def review(plan,delivered):
    r,c,w=shape_info(plan["shape"],plan["kind"])
    if r>64 or c>64:raise ValueError("small reference fixture only")
    e=energy_review(plan,delivered)  # validates shape, pixels and finite coefficients
    expected=reference(plan["pixels"],plan["kind"])
    actual=delivered["coefficients"]
    tolerance=1e-10*max(1,math.sqrt(e["expected_energy"]))
    errors=[]
    max_error=0.0
    for y in range(r):
        for x in range(w):
            err=abs(complex(*actual[y][x])-expected[y][x])
            max_error=max(max_error,err)
            if err>tolerance:errors.append([y,x])
    return {"matched":e["matched"] and not errors,"energy_matched":e["matched"],
            "coefficient_count":r*w,"different_indices":errors,"max_error":max_error,"tolerance":tolerance}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("spectrum",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        if any(x.stat().st_size>1024*1024 for x in (a.plan,a.spectrum)):raise ValueError("file budget")
        raw=a.plan.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        result=review(json.loads(raw,object_pairs_hook=unique),json.loads(a.spectrum.read_bytes(),object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError,IndexError):
        print('{"status":"unavailable"}');return 2
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
