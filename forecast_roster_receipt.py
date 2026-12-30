"""Check a pinned forecast roster and ordered decimal quantile columns offline."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import hashlib
from io import StringIO
import json
from pathlib import Path
import re

from roster_audit import unique_object

LIMIT = 32 * 1024 * 1024
ROWS = 100000
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,4})?\Z")


def literal(s):
    return isinstance(s, str) and 0 < len(s) <= 256 and not any(ord(x)<32 or 0xD800<=ord(x)<=0xDFFF for x in s)


def strict_plan(raw):
    data = json.loads(raw.decode("utf8"), object_pairs_hook=unique_object)
    if type(data) is not dict or set(data) != {"id_column","quantile_columns","questions"}:
        raise ValueError("explicit forecast contract required")
    cols = data["quantile_columns"]
    if not isinstance(cols,list) or not 2 <= len(cols) <= 64 or not all(literal(c) for c in [data["id_column"],*cols]):
        raise ValueError("bounded literal columns")
    header = [data["id_column"],*cols]
    if len(set(header))!=len(header):
        raise ValueError("duplicate column")
    questions = data["questions"]
    if not isinstance(questions,dict) or not 1<=len(questions)<=ROWS or not all(literal(q) and literal(g) for q,g in questions.items()):
        raise ValueError("bounded question/study roster")
    return header, questions


def decimal(s):
    if len(s)>512 or NUMBER.fullmatch(s) is None:
        raise ValueError("bounded decimal literal required")
    d=Decimal(s)
    if not d.is_finite() or abs(d.adjusted())>9999:
        raise ValueError("decimal magnitude outside profile")
    return d


def review(plan_raw, observed_raw, pin):
    if len(plan_raw)>LIMIT or len(observed_raw)>LIMIT or hashlib.sha256(plan_raw).hexdigest()!=pin:
        raise ValueError("input exceeds budget or unapproved plan")
    header, plan = strict_plan(plan_raw)
    rows = csv.reader(StringIO(observed_raw.decode("utf8"), newline=""), strict=True)
    if next(rows, None)!=header:
        raise ValueError("header mismatch")
    seen=Counter(); bad_count=0; errors=[]
    for i,row in enumerate(rows, 1):
        if i>ROWS or len(row)!=len(header) or not literal(row[0]):
            raise ValueError("row budget/width/ID")
        q,*nums=row
        seen[q]+=1
        try:
            v=[decimal(x) for x in nums]
            reason="descending_quantiles" if any(a>b for a,b in zip(v,v[1:])) else None
        except ValueError:
            reason="invalid_decimal"
        if reason:
            bad_count+=1
            if len(errors)<32:
                errors.append({"row":i,"id":q,"reason":reason})
    missing=sorted(plan.keys()-seen.keys())
    extra=sorted(seen.keys()-plan.keys())
    dup=sorted(k for k,v in seen.items() if v>1)
    return {
        "matched":not (missing or extra or dup or bad_count),
        "scope":"exact_csv_decimal_order_and_pinned_question_roster_not_forecast_quality",
        "plan_sha256":pin,"observed_sha256":hashlib.sha256(observed_raw).hexdigest(),
        "question_count":len(plan),"observed_rows":sum(seen.values()),
        "study_counts":dict(sorted(Counter(plan.values()).items())),
        "missing_count":len(missing),"unexpected_count":len(extra),"duplicate_count":len(dup),
        "missing_ids":missing[:32],"unexpected_ids":extra[:32],"duplicate_ids":dup[:32],
        "invalid_row_count":bad_count,"invalid_rows":errors,
    }


def read(path):
    with path.open("rb") as f: return f.read(LIMIT+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try: result=review(read(a.plan),read(a.observed),a.require_plan_sha256)
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError,csv.Error,ArithmeticError):
        p.exit(2,"forecast receipt unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":raise SystemExit(main())
