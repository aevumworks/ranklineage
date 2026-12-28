"""Exact scalar answer review with separately annotated evidence value.

Only a bounded decimal plus a declared units vocabulary is supported.
This is not an automatic evidence extractor or a general language judge.
"""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re

UNIT={"":"", "yr":"yr","years":"yr","year":"yr","v":"v","volts":"v","volt":"v",
      "a":"a","amp":"a","amps":"a","ampere":"a","amperes":"a"}
def scalar(value):
    if not isinstance(value,str) or len(value)>128:
        return None
    match=re.fullmatch(r"([+-]?[0-9]{1,48}(?:\.[0-9]{1,48})?)\s*([a-z]*)",value.strip().lower(),re.ASCII)
    if not match or match[2] not in UNIT:
        return None
    return Decimal(match[1]),UNIT[match[2]]

def review(approved,prediction,evidence_value):
    gold=scalar(approved)
    if gold is None:
        raise ValueError("unsupported approved scalar")
    answer=scalar(prediction);evidence=scalar(evidence_value)
    return {"answer_matches":answer==gold,"evidence_matches":evidence==gold,
            "answer_supported":answer is not None,"evidence_supported":evidence is not None,
            "matched":answer==gold and evidence==gold}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("contract",type=Path);p.add_argument("observed",type=Path);a=p.parse_args()
    def load(path):
        if path.stat().st_size>1<<20:raise ValueError("budget")
        def unique(pairs):
            out={}
            for k,v in pairs:
                if k in out:raise ValueError("duplicate")
                out[k]=v
            return out
        return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique)
    try:
        contract=load(a.contract);observed=load(a.observed)
        if not isinstance(contract,dict) or not contract or len(contract)>4096 or not isinstance(observed,dict):
            raise ValueError("invalid roster")
        if set(contract)!=set(observed):raise ValueError("roster mismatch")
        rows={k:review(gold,observed[k]["prediction"],observed[k]["evidence_value"]) for k,gold in contract.items()}
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        p.exit(2,"Scalar evidence unavailable.\n")
    print(json.dumps(rows,sort_keys=True))
    return 0 if all(x["matched"] for x in rows.values()) else 1
if __name__=="__main__":raise SystemExit(main())
