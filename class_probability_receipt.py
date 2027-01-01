"""Compare multiclass probability tables by explicit row and class identity."""
import argparse
from fractions import Fraction
from functools import lru_cache
import json
from pathlib import Path

from probability_brier_receipt import probability


def _row_parser():
    # Both caches are local to one comparison; values are immutable Fractions.
    # Reuse exact repeated tokens and complete rows, never a row's mutable map.
    token=lru_cache(maxsize=512)(probability)
    @lru_cache(maxsize=512)
    def cached(values):
        parsed=tuple(token(x) for x in values)
        if sum(parsed,Fraction(0))!=1:
            raise ValueError("exact probability row sum must equal one")
        return parsed
    def parse(values):
        if all(type(x) is str for x in values):
            return cached(tuple(values))
        # Keep the existing validation for unsupported or unusual inputs.
        parsed=tuple(probability(x) for x in values)
        if sum(parsed,Fraction(0))!=1:
            raise ValueError("exact probability row sum must equal one")
        return parsed
    return parse

def table(doc):
    return _table(doc,_row_parser())

def _table(doc,parse):
    if not isinstance(doc,dict) or set(doc)!={"classes","rows"}:
        raise ValueError("explicit classes and rows required")
    classes=doc["classes"]
    if (not isinstance(classes,list) or not 2<=len(classes)<=64
            or any(not isinstance(c,str) or not c or len(c)>256 for c in classes)
            or len(set(classes))!=len(classes)):
        raise ValueError("unique nonempty literal class labels required")
    rows=doc["rows"]
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:
        raise ValueError("expected 1..10000 probability rows")
    keyed={}
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"id","probabilities"}
                or not isinstance(row["id"],str) or not row["id"] or len(row["id"])>256
                or row["id"] in keyed or not isinstance(row["probabilities"],list)
                or len(row["probabilities"])!=len(classes)):
            raise ValueError("unique ID and exact declared column width required")
        values=parse(row["probabilities"])
        keyed[row["id"]]=dict(zip(classes,values))
    return classes,keyed


def compare(approved,delivered):
    parse=_row_parser()
    ac,a=_table(approved,parse);bc,b=_table(delivered,parse)
    missing_classes=set(ac)-set(bc);extra_classes=set(bc)-set(ac)
    missing_rows=a.keys()-b.keys();extra_rows=b.keys()-a.keys()
    different=0;changed_cells=0
    common=set(ac)&set(bc)
    for k in a.keys()&b.keys():
        differences=sum(a[k][label]!=b[k][label] for label in common)
        different+=bool(differences);changed_cells+=differences
    return {"matches":not (missing_classes or extra_classes or missing_rows or extra_rows or different),
            "reference_rows":len(a),"delivery_rows":len(b),"same_class_order":ac==bc,
            "same_row_order":list(a)==list(b),"missing_classes_count":len(missing_classes),
            "extra_classes_count":len(extra_classes),"missing_rows_count":len(missing_rows),
            "extra_rows_count":len(extra_rows),"changed_shared_rows_count":different,
            "changed_shared_cells_count":changed_cells}


def read(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:raise ValueError("input exceeds byte budget")
    def unique(pairs):
        obj={}
        for key,value in pairs:
            if key in obj:raise ValueError("duplicate JSON member")
            obj[key]=value
        return obj
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("delivered",type=Path)
    a=p.parse_args()
    try:result=compare(read(a.approved),read(a.delivered))
    except (OSError,ValueError,TypeError,RecursionError):
        p.exit(2,"review unavailable: unsupported probability table\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matches"])


if __name__=="__main__":raise SystemExit(main())
