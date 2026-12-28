"""Evaluate exact chunk-slot and distinct-document-slot retrieval separately."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

MAX_BYTES=4*1024*1024

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate member")
        out[k]=v
    return out

def ident(value):
    if not isinstance(value,str) or not 1<=len(value.encode("utf8"))<=256:raise ValueError("literal ID")
    return value

def roster(doc,field,keys,id_field,limit):
    if type(doc) is not dict or not isinstance(doc.get(field),list) or not 1<=len(doc[field])<=limit:
        raise ValueError("roster budget")
    out={}
    for row in doc[field]:
        if type(row) is not dict or set(row)!=keys:raise ValueError("roster shape")
        key=ident(row[id_field])
        if key in out:raise ValueError("duplicate roster ID")
        out[key]=row
    return out

def score(approved,observed):
    if type(approved) is not dict or set(approved)!={"k","chunks","queries"} or type(approved["k"]) is not int or not 1<=approved["k"]<=1000:
        raise ValueError("approved scope")
    k=approved["k"]
    chunks=roster(approved,"chunks",{"id","source_id"},"id",10000)
    owners={key:ident(r["source_id"]) for key,r in chunks.items()}
    sources=set(owners.values())
    if k>len(sources):raise ValueError("budget exceeds source roster")
    queries=roster(approved,"queries",{"id","relevant_source_ids"},"id",1000)
    if type(observed) is not dict or set(observed)!={"queries"}:raise ValueError("observed shape")
    results=roster(observed,"queries",{"id","ranked_chunk_ids"},"id",1000)
    if queries.keys()!=results.keys():raise ValueError("query roster mismatch")
    report=[]
    for i,(qid,row) in enumerate(queries.items()):
        rel=row["relevant_source_ids"];ranking=results[qid]["ranked_chunk_ids"]
        if type(rel) is not list or not 1<=len(rel)<=len(sources) or type(ranking) is not list or not 1<=len(ranking)<=len(chunks):
            raise ValueError("ranking/relevance shape")
        rels=set(map(ident,rel));rank=list(map(ident,ranking))
        if len(rels)!=len(rel) or rels-sources or len(set(rank))!=len(rank) or set(rank)-owners.keys():
            raise ValueError("unknown or repeated identity")
        first=[owners[x] for x in rank[:k]]
        collapsed=list(dict.fromkeys(owners[x] for x in rank))
        unique_top=collapsed[:k]
        chunk_complete=len(first)==k;doc_complete=len(unique_top)==k
        def recall(values):return str(Fraction(len(set(values)&rels),len(rels)))
        report.append({"query_ordinal":i,"relevant_documents":len(rels),"chunk_budget_complete":chunk_complete,
            "document_budget_complete":doc_complete,
            "distinct_documents_in_chunk_slots":len(set(first)),
            "relevant_chunk_slots":sum(x in rels for x in first) if chunk_complete else None,
            "chunk_slot_document_recall":recall(first) if chunk_complete else None,
            "unique_document_recall":recall(unique_top) if doc_complete else None,
            "unique_documents_examined":len(unique_top)})
    return {"k":k,"queries":report,"complete":all(r["chunk_budget_complete"] and r["document_budget_complete"] for r in report)}

def read(path,pin=None):
    with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES or (pin is not None and hashlib.sha256(raw).hexdigest()!=pin):raise ValueError("budget/pin")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:
        if not re.fullmatch("[0-9a-f]{64}",a.require_approved_sha256):raise ValueError("pin")
        r=score(read(a.approved,a.require_approved_sha256),read(a.observed))
    except (OSError,ValueError,TypeError,KeyError,RecursionError):p.exit(2,"retrieval evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["complete"])

if __name__=="__main__":raise SystemExit(main())
