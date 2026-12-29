"""Reconcile actual Vitest assertions with a pinned independent expected roster."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath,PureWindowsPath
from vitest_eval_receipt import review,MAX_BYTES,MAX_ASSERTIONS


def _relative(value):
    if type(value) is not str or not value or "\\" in value or ":" in value or "\x00" in value:
        raise ValueError("literal relative POSIX file required")
    parts=value.split("/")
    if any(p in ("",".","..") for p in parts):raise ValueError("invalid file component")
    return value


def _identity(file,ancestors,title):
    if not isinstance(ancestors,list) or any(type(a) is not str for a in ancestors) or type(title) is not str:
        raise ValueError("explicit structured test identity required")
    return (_relative(file),tuple(ancestors),title)


def reconcile(plan,report,report_root):
    if not isinstance(plan,dict) or set(plan)!={"tests"} or not isinstance(plan["tests"],list) or not 1<=len(plan["tests"])<=MAX_ASSERTIONS:
        raise ValueError("bounded independent test inventory required")
    if type(report_root) is not str or not report_root:raise ValueError("explicit file root required")
    cls=PureWindowsPath if PureWindowsPath(report_root).drive else PurePosixPath
    root=cls(report_root)
    if not root.is_absolute() or ".." in root.parts:raise ValueError("absolute literal report root required")
    expected={}
    for row in plan["tests"]:
        if not isinstance(row,dict) or set(row)!={"file","ancestorTitles","title","policy"} or row["policy"] not in ("execute","skip","todo"):
            raise ValueError("explicit test identity and policy required")
        ident=_identity(row["file"],row["ancestorTitles"],row["title"])
        if ident in expected:raise ValueError("duplicate planned identity")
        expected[ident]=row["policy"]
    counts=review(report)
    observed={}
    for f in report["testResults"]:
        file=cls(f["name"])
        if not file.is_absolute() or ".." in file.parts:raise ValueError("invalid report file")
        try:relative=file.relative_to(root).as_posix()
        except ValueError as e:raise ValueError("report file outside declared root") from e
        for a in f["assertionResults"]:
            ident=_identity(relative,a["ancestorTitles"],a["title"])
            if ident in observed:raise ValueError("ambiguous normalized identity")
            observed[ident]=a["status"]
    required=sum(v=="execute" for v in expected.values())
    passed=sum(v=="execute" and observed.get(k)=="passed" for k,v in expected.items())
    missed=sum(k not in observed for k in expected)
    unexpected=sum(k not in expected for k in observed)
    mismatches=0;not_executed=0
    statuses={"execute":{"passed","failed"},"skip":{"skipped","pending"},"todo":{"todo"}}
    for k,policy in expected.items():
        actual=observed.get(k)
        if policy=="execute" and actual not in statuses["execute"]:not_executed+=1
        if k in observed and actual not in statuses[policy]:mismatches+=1
    matched=not(missed or unexpected or mismatches)
    return {"inventory_matches":matched,"accepted":bool(matched and required and passed==required and counts["reported_success"] and not counts["failed_files"]),
            "expected_tests":len(expected),"observed_tests":len(observed),"missing_tests":missed,
            "unexpected_tests":unexpected,"policy_mismatches":mismatches,"required_tests":required,
            "required_passed":passed,"required_not_executed":not_executed,"report":counts}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("report",type=Path)
    p.add_argument("--plan-sha256",required=True);p.add_argument("--report-sha256",required=True);p.add_argument("--report-root",required=True)
    a=p.parse_args()
    def read(path,pin):
        with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES or hashlib.sha256(raw).hexdigest()!=pin:raise ValueError("bounded approved JSON required")
        def unique(pairs):
            result={}
            for k,v in pairs:
                if k in result:raise ValueError("duplicate JSON key")
                result[k]=v
            return result
        return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    try:r=reconcile(read(a.plan,a.plan_sha256),read(a.report,a.report_sha256),a.report_root)
    except (OSError,ValueError,RecursionError) as exc:p.exit(2,f"Cannot verify: {type(exc).__name__}\n")
    print(json.dumps(r,sort_keys=True,indent=2))
    return 0 if r["accepted"] else 1
if __name__=="__main__":raise SystemExit(main())
