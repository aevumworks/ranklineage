"""Read one Vitest 3 JSON report without treating skipped/todo as attempted."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from collections import Counter
MAX_BYTES=8*1024*1024
MAX_ASSERTIONS=50_000


def review(report):
    if not isinstance(report,dict) or type(report.get("success")) is not bool or not isinstance(report.get("testResults"),list):
        raise ValueError("Vitest JSON report required")
    counts=Counter();files=set();identities=set();unattributed=0;failed_files=0
    for f in report["testResults"]:
        if not isinstance(f,dict) or type(f.get("name")) is not str or not f["name"] or f["name"] in files or f.get("status") not in ("passed","failed"):
            raise ValueError("unique settled file report required")
        files.add(f["name"])
        assertions=f.get("assertionResults")
        if not isinstance(assertions,list):raise ValueError("assertions required")
        failures=0
        for a in assertions:
            if not isinstance(a,dict) or a.get("status") not in ("passed","failed","skipped","pending","todo") or type(a.get("title")) is not str:
                raise ValueError("unsupported assertion status or title")
            ancestors=a.get("ancestorTitles")
            if not isinstance(ancestors,list) or any(type(x) is not str for x in ancestors):
                raise ValueError("explicit ancestor roster required")
            identity=(f["name"],tuple(ancestors),a["title"])
            if identity in identities or len(identities)>=MAX_ASSERTIONS:
                raise ValueError("ambiguous identity or assertion budget")
            identities.add(identity)
            status=a["status"];counts[status]+=1
            failures+=status=="failed"
        if f["status"]=="failed":
            failed_files+=1
            unattributed+=not failures
        elif failures:
            raise ValueError("passed file contradicts failed assertion")
    passed,failed=counts["passed"],counts["failed"]
    skipped=counts["skipped"]+counts["pending"];todo=counts["todo"];total=len(identities)
    for name,want in (("numPassedTests",passed),("numFailedTests",failed),("numPendingTests",skipped),("numTodoTests",todo),("numTotalTests",total)):
        if type(report.get(name)) is not int or report[name]!=want:
            raise ValueError("assertion totals disagree with report")
    if report["success"] and (failed or failed_files):
        raise ValueError("success flag contradicts file/assertion outcome")
    attempted=passed+failed
    return {"assertions":total,"unique_assertions":total,"attempted":attempted,
            "passed":passed,"failed":failed,"skipped":skipped,"todo":todo,
            "executed_pass_rate":str(Fraction(passed,attempted)) if attempted else None,
            "failed_files":failed_files,"failed_files_without_failed_assertion":unattributed,
            "reported_success":report["success"],
            "all_attempted_passed":bool(attempted and not failed and not failed_files and report["success"]),
            "all_assertions_executed_and_passed":bool(total and passed==total and not failed_files and report["success"])}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path);p.add_argument("--report-sha256",required=True)
    a=p.parse_args()
    try:
        with a.report.open("rb") as f:raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES or hashlib.sha256(raw).hexdigest()!=a.report_sha256:
            raise ValueError("bounded approved report required")
        result=review(json.loads(raw.decode("utf-8")))
    except (ValueError,OSError,RecursionError) as exc:p.exit(2,f"Cannot verify: {type(exc).__name__}\n")
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())
