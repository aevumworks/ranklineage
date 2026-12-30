"""Exact rank-based average precision bounds over equal integer score ties."""
import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path

from precision_ties import unique

MAX_ROWS=4096


def assess(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_ROWS:
        raise ValueError("expected 1 to 4096 complete roster rows")
    blocks=defaultdict(lambda:[0,0])
    ids=set()
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"id","score","relevant"}
                or not isinstance(row["id"],str) or not row["id"].strip()
                or row["id"] in ids or type(row["score"]) is not int
                or type(row["relevant"]) is not bool):
            raise ValueError("expected unique IDs, integer scores and Boolean relevance")
        ids.add(row["id"])
        block=blocks[row["score"]]
        block[0]+=1
        block[1]+=row["relevant"]
    positive=sum(p for _,p in blocks.values())
    if not positive:
        raise ValueError("rank AP is unspecified here for an all-negative roster")
    before=hits=0
    common=low=high=Fraction(0)
    for _,(size,p) in sorted(blocks.items(),reverse=True):
        # A block containing only positives has the same rank precision
        # in both tie orders, even after previous negatives. Retain its
        # contribution once; a perfect prefix contributes exactly p.
        if p==size:
            if hits==before:
                common+=p
            else:
                for j in range(1,p+1):
                    common+=Fraction(hits+j,before+j)
        elif p:
            if hits==before:
                high+=p
                for j in range(1,p+1):
                    low+=Fraction(hits+j,before+size-p+j)
            else:
                for j in range(1,p+1):
                    high+=Fraction(hits+j,before+j)
                    low+=Fraction(hits+j,before+size-p+j)
        before+=size
        hits+=p
    low=(common+low)/positive
    high=(common+high)/positive
    return {"rows":len(rows),"relevant_rows":positive,"score_blocks":len(blocks),
            "rank_average_precision_bounds":[str(low),str(high)],
            "tie_order_changes_rank_ap":low!=high}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rows",type=Path)
    a=p.parse_args()
    try:
        if a.rows.stat().st_size>8*1024*1024:
            raise ValueError("input exceeds 8 MiB")
        result=assess(json.loads(a.rows.read_text(encoding="utf-8"),object_pairs_hook=unique))
    except (OSError,ValueError,RecursionError) as exc:
        p.error(str(exc))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
