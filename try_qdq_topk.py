"""Dependency-free four-result QDQ selection receipt trial (fictional inputs)."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent

# The plan and observed controls are literal independent fixture data;
# no oracle function is used to manufacture an expected successful output.
CASES=[
    ("one_step_membership_change",[2,4,6,10],1,[0,1,2,2],["D"],["C"],[0,1,1]),
    ("same_membership_reordered",[2,4,6,10],2,[0,1,2,2],["D","C"],["C","D"],[0,0,1]),
    ("strict_gap_control",[2,4,6,11],1,[0,1,2,3],["D"],["D"],[0,0,0]),
    ("incorrect_engine_output",[2,4,6,10],1,[0,1,2,2],["D"],["D"],[1,1,1]),
]


def run():
    rows=[]
    with tempfile.TemporaryDirectory(prefix="qdq-rank-trial-") as d:
        plan,observed=Path(d)/"approved.json",Path(d)/"received.json"
        for name,scores,k,codes,float_ids,qdq_ids,wanted in CASES:
            plan.write_text(json.dumps({"step_units":4,"cases":[{"scores":scores,"k":k,"ids":["A","B","C","D"]}]}),encoding="utf8")
            observed.write_text(json.dumps([{"codes":codes,"float_ids":float_ids,"qdq_ids":qdq_ids}]),encoding="utf8")
            raw=plan.read_bytes()
            delivered=observed.read_bytes()
            pin=hashlib.sha256(raw).hexdigest()
            row={"case":name,"verdicts":{}}
            for policy,status in zip(("none","membership","order"),wanted):
                p=subprocess.run([sys.executable,"-S","-B",str(ROOT/"qdq_topk_receipt.py"),str(plan),str(observed),
                                  "--require-plan-sha256",pin,"--require-preservation",policy],capture_output=True,timeout=10)
                if p.returncode!=status:
                    raise RuntimeError("unexpected receipt exit")
                r=json.loads(p.stdout)
                if r["matched"]!=(status==0) or plan.read_bytes()!=raw or observed.read_bytes()!=delivered:
                    raise RuntimeError("verdict or read-only boundary mismatch")
                row["verdicts"][policy]="pass" if r["matched"] else "reject"
                row["conformant"]=r["conformant"]
            rows.append(row)
    return {"cases":rows,"cli_invocations":12,"scope":"fictional_no_install_acceptance_trial"}


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
