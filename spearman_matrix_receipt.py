"""Reuse exact ranks for a labeled, aligned finite Spearman matrix."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import sys
from spearman_rank_receipt import check_number, midrank2, coefficient

MAX_BYTES=16*1024*1024

def columns(value):
    if type(value) is not list or not 2<=len(value)<=64:raise ValueError("column count")
    names=[]; vectors=[]; n=None
    for col in value:
        if type(col) is not dict or set(col)!={"name","values"}:raise ValueError("column shape")
        name=col["name"];xs=col["values"]
        if type(name) is not str or not name or len(name)>256 or name in names:raise ValueError("unique labels")
        if type(xs) is not list or not 2<=len(xs)<=100000 or (n is not None and len(xs)!=n):raise ValueError("aligned finite rows only")
        n=len(xs)
        if n*len(value)>2_000_000:raise ValueError("cell budget")
        names.append(name);vectors.append([check_number(v) for v in xs])
    return names,vectors

def exact_matrix(value):
    names,vectors=columns(value); n=len(vectors[0]); shift=n+1
    ranks=[[v-shift for v in midrank2(xs)] for xs in vectors]
    size=len(names); gram=[[0]*size for _ in names]
    for i in range(size):
        for j in range(i,size):
            gram[i][j]=gram[j][i]=sum(a*b for a,b in zip(ranks[i],ranks[j]))
    return names,gram

def from_gram(gram,i,j):
    return coefficient((gram[i][j],gram[i][i],gram[j][j]))

def verify(value,names,observed):
    labels,gram=exact_matrix(value)
    if names!=labels or type(observed) is not list or len(observed)!=len(labels):
        raise ValueError("ordered column roster differs")
    wrong=[];result=[]
    for i,row in enumerate(observed):
        if type(row) is not list or len(row)!=len(labels):raise ValueError("matrix shape")
        expected=[]
        for j,raw in enumerate(row):
            want=from_gram(gram,i,j)
            actual=None if raw is None else Decimal(check_number(raw))
            if want is None or actual is None:ok=want is None and actual is None
            else:ok=abs(want-actual)<=Decimal("1e-12")
            if not ok:wrong.append([labels[i],labels[j]])
            expected.append(None if want is None else str(want))
        result.append(expected)
    return dict(accepted=not wrong,labels=labels,expected=result,mismatched=wrong,gram=gram)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("contract",type=Path)
    p.add_argument("--compute",action="store_true",help="produce labels and numeric coefficients from columns only")
    a=p.parse_args()
    def unique(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    try:
        if a.contract.stat().st_size>MAX_BYTES:raise ValueError("file budget")
        d=json.loads(a.contract.read_bytes(),parse_float=Decimal,object_pairs_hook=unique)
        if a.compute:
            if type(d) is not dict or set(d)!={"columns"}:raise ValueError("compute contract shape")
            labels,gram=exact_matrix(d["columns"])
            observed=[]
            for i in range(len(labels)):
                row=[]
                for j in range(len(labels)):
                    v=from_gram(gram,i,j)
                    row.append(None if v is None else float(v))
                observed.append(row)
            print(json.dumps({"labels":labels,"observed":observed},allow_nan=False))
            return 0
        if type(d) is not dict or set(d)!={"columns","labels","observed"}:raise ValueError("contract shape")
        out=verify(d["columns"],d["labels"],d["observed"]);print(json.dumps(out))
        return 0 if out["accepted"] else 1
    except (ValueError,TypeError,OSError,ArithmeticError) as e:
        print(json.dumps({"accepted":False,"error":str(e)}));return 2
if __name__=="__main__":sys.exit(main())
