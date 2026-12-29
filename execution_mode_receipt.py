"""Compare admitted grader outcomes across interpreter modes and a pinned fixture contract."""
import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_BYTES=1024*1024
MODES=("normal","optimized")
CASE=re.compile(r"[a-z0-9_][a-z0-9_-]{0,127}\Z")
HEX=re.compile(r"[a-f0-9]{64}\Z")


def decode(raw):
    if len(raw)>MAX_BYTES:raise ValueError("evidence budget")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON member")
            d[k]=v
        return d
    def invalid(_):raise ValueError("non-JSON number")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_constant=invalid)


def outcome(value):
    if not isinstance(value,dict) or type(value.get("accepted")) is not bool:
        raise ValueError("explicit acceptance required")
    key="result_sha256" if value["accepted"] else "exception"
    if set(value)!={"accepted",key} or not isinstance(value[key],str):
        raise ValueError("outcome shape")
    if key=="result_sha256" and not HEX.fullmatch(value[key]):
        raise ValueError("result digest required")
    if key=="exception" and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",value[key]):
        raise ValueError("explicit exception class required")
    return value


def review(contract_raw,observation_raw,pin):
    if hashlib.sha256(contract_raw).hexdigest()!=pin:raise ValueError("approved contract pin differs")
    contract=decode(contract_raw)
    if (not isinstance(contract,dict) or set(contract)!={"version","cases"} or type(contract["version"]) is not int
            or contract["version"]!=1 or not isinstance(contract["cases"],dict) or not 1<=len(contract["cases"])<=4096):
        raise ValueError("explicit bounded fixture contract required")
    expected={case:outcome(v) for case,v in contract["cases"].items() if CASE.fullmatch(case)}
    if len(expected)!=len(contract["cases"]):raise ValueError("invalid fixture identity")
    rows=decode(observation_raw)
    if not isinstance(rows,list) or len(rows)!=len(expected)*len(MODES):
        raise ValueError("complete mode observations required")
    seen={}
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"case","mode","outcome"} or
                not isinstance(row["case"],str) or row["case"] not in expected or row["mode"] not in MODES):
            raise ValueError("unexpected observation")
        key=(row["case"],row["mode"])
        if key in seen:raise ValueError("duplicate observation")
        seen[key]=outcome(row["outcome"])
    divergent=[];failures=[];counts={mode:0 for mode in MODES}
    for case,want in sorted(expected.items()):
        if seen[case,"normal"]!=seen[case,"optimized"]:divergent.append(case)
        for mode in MODES:
            if seen[case,mode]!=want:failures.append({"case":case,"mode":mode})
            else:counts[mode]+=1
    return {"matched":not failures,"cases":len(expected),"matched_by_mode":counts,
            "mode_divergent_cases":divergent,"failed_observations":failures,
            "contract_sha256":pin,"scope":"admitted outcomes only; not proof of execution or evaluation validity"}


def bounded(path):
    with path.open("rb") as f:return f.read(MAX_BYTES+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("contract",type=Path);p.add_argument("observations",type=Path)
    p.add_argument("--require-contract-sha256",required=True)
    a=p.parse_args()
    try:r=review(bounded(a.contract),bounded(a.observations),a.require_contract_sha256)
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,RecursionError):p.exit(2,"Execution-mode evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
