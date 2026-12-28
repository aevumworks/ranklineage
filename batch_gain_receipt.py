"""Exact aggregate throughput comparison for caller-admitted integer batch metrics."""
import argparse
import json
import re
from fractions import Fraction
from pathlib import Path


def evaluate(baseline,trial,minimum_gain="1.1"):
    if type(minimum_gain) is not str or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,9})?",minimum_gain):
        raise ValueError("exact nonnegative decimal gain required")
    gain=Fraction(minimum_gain)
    metrics=[]
    for batch in (baseline,trial):
        if type(batch) is not dict or set(batch)!={"samples","input_tokens","output_tokens","wall_ms"}:
            raise ValueError("batch metrics required")
        if any(type(v) is not int or not 0<=v<=10**12 for v in batch.values()):
            raise ValueError("bounded integer metrics required")
        n,i,o,w=(batch[k] for k in ("samples","input_tokens","output_tokens","wall_ms"))
        if n==0 or w==0 or o<32*n:raise ValueError("insufficient positive work")
        metrics.append((n,i,o,w))
    n,i,o,w=metrics[0];m,j,p,t=metrics[1]
    def comparable(a,b):
        return (a==0 and b==0) or (a>0 and b>0 and Fraction(1,2)<=Fraction(b,a)<=2)
    if not comparable(i*m,j*n) or not comparable(o*m,p*n):
        raise ValueError("incomparable average token counts")
    ratio=Fraction(p*w,o*t)
    return {"ratio":str(ratio),"minimum_gain":str(gain),"reaches_gain":ratio>=gain,
            "scope":"aggregate_throughput_comparison_not_scheduler_decision"}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("metrics",type=Path);a=p.parse_args()
    try:
        with a.metrics.open("rb") as f: data=f.read(65537)
        if len(data)>65536:raise ValueError("input budget")
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise ValueError("duplicate key")
                d[k]=v
            return d
        r=json.loads(data.decode("utf8"),object_pairs_hook=unique)
        if type(r) is not dict or set(r)!={"baseline","trial","minimum_gain"}:raise ValueError("schema")
        result=evaluate(**r)
    except (ValueError,OSError,TypeError):p.exit(2,"incomparable or invalid metrics\n")
    print(json.dumps(result,sort_keys=True))
    return 0 if result["reaches_gain"] else 1


if __name__=="__main__":raise SystemExit(main())
