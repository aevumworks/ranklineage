"""Produce the combined RankLineage ClickBench audit."""
import argparse
import json

from clickbench import OFFSET, PINS, QUERIES, addition, load, report, scores, winners
from interaction import pair_signatures, summarize

def omissions(rows, add_startup):
    keys=scores(rows,add_startup)
    original=winners(keys)
    changed={}
    counts={}
    for q in range(QUERIES):
        cut={name:key / (OFFSET+rows[name]["result"][q][0]+(addition(rows[name]) if add_startup else 0))
             for name,key in keys.items()}
        win=winners(cut)
        if win!=original:
            changed[f"Q{q}"]=win
        for winner in win:
            counts[winner]=1+counts.get(winner,0)
    return dict(full_query_winners=original, omitted_queries=QUERIES,
                winner_changes=changed, winner_counts=counts)

def audit(old,new):
    result=report(old,new)
    roster=sorted(set(old)&set(new))
    a={name:old[name] for name in roster}
    b={name:new[name] for name in roster}
    signatures=pair_signatures(scores(a,False),scores(a,True),scores(b,False),scores(b,True))
    result["disjoint_shared_pair_signatures"]={
        "cells":["old_data_old_formula","old_data_new_formula",
                 "new_data_old_formula","new_data_new_formula"],
        "orientation":"compare exact products (lower is better); pair names are lexically oriented",
        "total_pairs":sum(signatures.values()),
        "signatures":signatures,
        "class_totals":summarize(signatures),
    }
    positive=[name for name in roster if addition(a[name])>0 and addition(b[name])>0]
    if len(positive)>=2:
        result["measured_applied_startup_control"]=report({name:a[name] for name in positive},
                                                         {name:b[name] for name in positive})
    result["leave_one_query"]={
        "shared_old_snapshot_old_rule":omissions(a,False),
        "shared_old_snapshot_new_rule":omissions(a,True),
        "shared_new_snapshot_old_rule":omissions(b,False),
        "shared_new_snapshot_new_rule":omissions(b,True),
        "full_new_snapshot_new_rule":omissions(new,True),
    }
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old")
    p.add_argument("new")
    args=p.parse_args()
    try:
        old,new=(load(path,rev) for path,rev in zip((args.old,args.new),PINS))
        result=audit(old,new)
        result["data_sha256_by_revision"]=PINS
    except (OSError,ValueError) as error:
        p.error(str(error))
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
