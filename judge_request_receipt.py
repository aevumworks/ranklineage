"""Match independently approved row digests to captured judge user payloads."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

FIELDS=("question","model_answer","correct_answer","citation_text")
def text_hash(value):
    if not isinstance(value,str) or len(value)>2_000_000:
        raise ValueError("unsupported field")
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def bind(payload):
    if not isinstance(payload,dict) or set(payload)!=set(FIELDS):
        raise ValueError("invalid payload fields")
    return {field:text_hash(payload[field]) for field in FIELDS}

def review(contract,observations):
    if not isinstance(contract,dict) or not 1<=len(contract)<=10000 or not isinstance(observations,list) or len(observations)>20000:
        raise ValueError("invalid row roster")
    for id,fields in contract.items():
        if not isinstance(id,str) or not id or not isinstance(fields,dict) or set(fields)!=set(FIELDS) or any(
            not isinstance(v,str) or not re.fullmatch("[0-9a-f]{64}",v) for v in fields.values()):
            raise ValueError("invalid approved row")
        if fields["question"]==text_hash(""):raise ValueError("empty approved question")
    seen=set();problems=Counter();matching=0
    for row in observations:
        if not isinstance(row,dict) or set(row)!={"id","payload"} or not isinstance(row["id"],str):
            raise ValueError("invalid observed row")
        id=row["id"]
        if id in seen:
            problems["duplicate"]+=1;continue
        seen.add(id)
        if id not in contract:
            problems["unexpected"]+=1;continue
        observed=bind(row["payload"])
        differences=[field for field in FIELDS if observed[field]!=contract[id][field]]
        if not differences: matching+=1
        for field in differences:problems[field]+=1
    missing=len(set(contract)-seen)
    if missing:problems["missing"]+=missing
    return {"matched":not problems,"expected_rows":len(contract),"matching_rows":matching,"findings":dict(sorted(problems.items()))}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("contract",type=Path);p.add_argument("captured",type=Path);a=p.parse_args()
    def load(path):
        if path.stat().st_size>64*1024*1024:raise ValueError("budget")
        def unique(values):
            out={}
            for k,v in values:
                if k in out:raise ValueError("duplicate JSON member")
                out[k]=v
            return out
        return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique)
    try:r=review(load(a.contract),load(a.captured))
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"Judge request receipt unavailable.\n")
    print(json.dumps(r,sort_keys=True));return 0 if r["matched"] else 1
if __name__=="__main__":raise SystemExit(main())
