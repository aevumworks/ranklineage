"""Audit exact evaluation task-ID membership independently of row count or order."""
import argparse
from collections import Counter
import json
from pathlib import Path


def audit(expected, observed):
    for values in (expected, observed):
        if (not isinstance(values, list) or len(values)>10000
                or any(not isinstance(x,str) or not x or len(x)>256
                       or any(0xD800<=ord(c)<=0xDFFF for c in x) for x in values)):
            raise ValueError("expected bounded arrays of literal task ID strings")
    if not expected or len(set(expected))!=len(expected):
        raise ValueError("approved roster must be nonempty and unique")
    wanted=set(expected)
    counts=Counter(observed)
    missing=sorted(wanted-counts.keys())
    extra=sorted(counts.keys()-wanted)
    duplicates={key:counts[key] for key in sorted(counts) if counts[key]>1}
    return {"expected_rows":len(expected),"observed_rows":len(observed),
            "equal_row_count":len(expected)==len(observed),"observed_unique":len(counts),
            "missing_ids":missing,"unexpected_ids":extra,"duplicate_counts":duplicates,
            "matches":not(missing or extra or duplicates)}


def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key]=value
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path,help="JSON containing expected and observed task-ID arrays")
    a=p.parse_args()
    try:
        if a.file.stat().st_size>8*1024*1024:
            raise ValueError("input exceeds 8 MiB budget")
        data=json.loads(a.file.read_text(encoding="utf-8"),object_pairs_hook=unique_object)
        if not isinstance(data,dict) or set(data)!={"expected","observed"}:
            raise ValueError("expected exactly expected and observed arrays")
        result=audit(data["expected"],data["observed"])
    except (OSError,ValueError,TypeError,RecursionError) as exc:
        p.exit(2,f"Cannot audit roster: {exc}\n")
    print(json.dumps(result))
    return int(not result["matches"])


if __name__=="__main__":
    raise SystemExit(main())
