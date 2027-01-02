"""Pin an exact CSV/row/column contract and publish a checked Spearman matrix."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
from spearman_rank_receipt import check_number,coefficient
from spearman_matrix_receipt import verify,columns,MAX_BYTES

def read(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file():raise ValueError("regular file required")
    with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("file budget")
    return raw

def sha(raw):return hashlib.sha256(raw).hexdigest()

def parse_json(raw):
    def unique(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    return json.loads(raw,parse_float=Decimal,object_pairs_hook=unique)

def load(csv_raw,plan_raw,plan_pin):
    if sha(plan_raw)!=plan_pin:raise ValueError("approval pin")
    plan=parse_json(plan_raw)
    if type(plan) is not dict or set(plan)!={"source_sha256","row_id","rows","columns"}:raise ValueError("plan shape")
    if plan["source_sha256"]!=sha(csv_raw):raise ValueError("source pin")
    row_id=plan["row_id"];labels=plan["columns"];ids=plan["rows"]
    if type(row_id) is not str or type(labels) is not list or not 2<=len(labels)<=64 or any(type(x) is not str or not x for x in labels) or len(set(labels))!=len(labels) or row_id in labels:raise ValueError("column plan")
    if type(ids) is not list or not 2<=len(ids)<=100000 or any(type(x) is not str or not x for x in ids) or len(set(ids))!=len(ids) or len(labels)*len(ids)>2_000_000:raise ValueError("row plan")
    reader=csv.reader(io.StringIO(csv_raw.decode("utf-8-sig"),newline=""),strict=True)
    header=next(reader,None)
    if not header or any(not h for h in header) or len(set(header))!=len(header) or any(h not in header for h in [row_id,*labels]):raise ValueError("unique required columns")
    index=header.index(row_id);indices=[header.index(label) for label in labels]
    vectors=[[] for _ in labels];count=0
    for record in reader:
        if len(record)!=len(header) or count>=len(ids) or record[index]!=ids[count]:raise ValueError("ordered row identity differs")
        for i,j in enumerate(indices):
            token=record[j]
            if len(token)>64 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?",token):
                raise ValueError("finite literal numeric cell")
            v=Decimal(token) if any(c in token for c in ".eE") else int(token)
            vectors[i].append(check_number(v))
        count+=1
    if count!=len(ids):raise ValueError("row roster incomplete")
    return [{"name":n,"values":v} for n,v in zip(labels,vectors)],dict(source_sha256=sha(csv_raw),plan_sha256=plan_pin,row_count=count)

def produce(value):
    # Independent frequency-table midrank implementation; verifier uses
    # sorted positional indices and independent centered dot products.
    labels,vectors=columns(value);n=len(vectors[0]);ranks=[]
    for vector in vectors:
        frequency=Counter(vector);before=0;by_value={}
        for k in sorted(frequency):
            size=frequency[k];by_value[k]=2*before+size+1-(n+1);before+=size
        ranks.append([by_value[v] for v in vector])
    squares=[sum(v*v for v in r) for r in ranks]
    result=[]
    for i,a in enumerate(ranks):
        row=[]
        for j,b in enumerate(ranks):
            v=coefficient((sum(x*y for x,y in zip(a,b)),squares[i],squares[j]))
            row.append(None if v is None else float(v))
        result.append(row)
    return dict(labels=labels,observed=result)

def check(value,identity,artifact):
    if type(artifact) is not dict or set(artifact)!=set(identity)|{"labels","observed"} or type(artifact.get("row_count")) is not int or any(artifact.get(k)!=v for k,v in identity.items()):
        raise ValueError("delivery identity differs")
    return verify(value,artifact["labels"],artifact["observed"])

def stage(source,plan,pin,output):
    source=Path(source);plan=Path(plan);output=Path(output)
    if output.exists() or output.is_symlink():raise ValueError("output exists")
    raw=read(source);approved=read(plan);value,identity=load(raw,approved,pin)
    result=dict(**identity,**produce(value))
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        candidate=Path(d)/"matrix.json"
        candidate.write_text(json.dumps(result,allow_nan=False,indent=2)+"\n",encoding="utf-8")
        receipt=check(value,identity,parse_json(read(candidate)))
        if not receipt["accepted"]:raise ValueError("candidate matrix differs")
        if read(source)!=raw or read(plan)!=approved:raise ValueError("source or plan changed")
        os.link(candidate,output)
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("stage","review"))
    p.add_argument("source",type=Path);p.add_argument("approval",type=Path);p.add_argument("artifact",type=Path)
    p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        if a.mode=="stage":r=stage(a.source,a.approval,a.plan_sha256,a.artifact)
        else:
            raw=read(a.source);approved=read(a.approval);artifact=read(a.artifact)
            value,identity=load(raw,approved,a.plan_sha256)
            r=check(value,identity,parse_json(artifact))
            if read(a.source)!=raw or read(a.approval)!=approved or read(a.artifact)!=artifact:
                raise ValueError("input or delivered artifact changed")
        print(json.dumps(r));return 0 if r["accepted"] else 1
    except (OSError,ValueError,TypeError,ArithmeticError,csv.Error) as e:
        print(json.dumps({"accepted":False,"error":str(e)}));return 2
if __name__=="__main__":raise SystemExit(main())
