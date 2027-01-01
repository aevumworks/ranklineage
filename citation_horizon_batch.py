"""Review category counts and rounded CD scores across one focal paper's horizons."""
import argparse
from bisect import bisect_left, bisect_right
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
from citation_window_receipt import reference
from scale_moments_receipt import unique, refuse_constant

KEYS = ("focal_only", "both", "prior_only")


def expected(plan):
    if type(plan) is not dict or set(plan) != {"times","edges","focal","queries"}:
        raise ValueError("explicit batch plan required")
    times, edges, focal, queries = (plan[k] for k in ("times","edges","focal","queries"))
    if type(times) is not dict or type(focal) is not str or focal not in times or type(times[focal]) is not int:
        raise ValueError("focal timestamp")
    if type(queries) is not list or not 1 <= len(queries) <= 1024:
        raise ValueError("bounded query roster")
    ids=set()
    for query in queries:
        if (type(query) is not dict or set(query) != {"id","cutoff","include_same_time"}
            or type(query["id"]) is not str or not query["id"] or len(query["id"])>256
            or query["id"] in ids or type(query["cutoff"]) is not int
            or not times[focal]<=query["cutoff"]<=10**12 or type(query["include_same_time"]) is not bool):
            raise ValueError("unique explicit query")
        ids.add(query["id"])
    # Reuse the existing single-horizon validated graph/category oracle once.
    full,_ = reference({"times":times,"edges":edges,"focal":focal,
                        "cutoff":max(q["cutoff"] for q in queries),"include_same_time":True})
    ordered = {k:sorted(times[node] for node in full["categories"][k]) for k in KEYS}
    base = {k:bisect_right(values,times[focal]) for k,values in ordered.items()}
    rows=[]
    for q in queries:
        counts = {k:bisect_right(values,q["cutoff"])-(0 if q["include_same_time"] else base[k])
                  for k,values in ordered.items()}
        n=sum(counts.values())
        exact=Fraction(counts["focal_only"]-counts["both"],n) if n else None
        rows.append({"id":q["id"],**counts,"exact":str(exact) if exact is not None else None})
    return rows


def review(plan, actual):
    rows=expected(plan)
    if type(actual) is not dict or set(actual)!={"rows"} or type(actual["rows"]) is not list or len(actual["rows"])>2048:
        raise ValueError("bounded observed rows")
    indexed={}
    for row in actual["rows"]:
        if (type(row) is not dict or set(row)!={"id","score",*KEYS}
            or type(row["id"]) is not str or not row["id"] or len(row["id"])>256
            or row["id"] in indexed or any(type(row[k]) is not int or not 0<=row[k]<=10000 for k in KEYS)
            or (row["score"] is not None and (type(row["score"]) is not str or not re.fullmatch(r"-?[0-9]{1,3}\.[0-9]{2}",row["score"])))):
            raise ValueError("invalid observed row")
        indexed[row["id"]]=row
    results=[]
    for row in rows:
        observed=indexed.pop(row["id"],None)
        if observed is None:
            match=False;status="missing"
        else:
            value=observed["score"];exact=row["exact"]
            score_match=(value is None if exact is None else value is not None and
                         abs(Fraction(value)-Fraction(exact))<=Fraction(1,200))
            match=score_match and all(observed[k]==row[k] for k in KEYS)
            status="match" if match else "different"
        results.append({**row,"observed":observed,"status":status})
    return {"matched":not indexed and all(r["status"]=="match" for r in results),
            "extra_ids":sorted(indexed),"rows":results}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("actual",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f: raw=f.read(2*1024*1024+1)
        if len(raw)>2*1024*1024:raise ValueError("byte budget")
        return raw
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        decode=lambda b:json.loads(b,object_pairs_hook=unique,parse_constant=refuse_constant)
        result=review(decode(raw),decode(read(a.actual)))
    except (ValueError,TypeError,OSError,RecursionError):
        p.exit(2,"citation batch unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
