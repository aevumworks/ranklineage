"""No-install actual CLI trial on fictional two-row assessment batches."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from judge_request_receipt import bind

ROOT=Path(__file__).resolve().parent
def main():
    p={"question":"How many lamps?","model_answer":"24.0","correct_answer":"24","citation_text":"Recorded lamps: 24."}
    q={"question":"How many years?","model_answer":"3 years","correct_answer":"3 yr","citation_text":"Recorded term: 3 years."}
    good={"lamps":{"gold":"24","evidence_value":"24","request_fields":bind(p)},
          "term":{"gold":"3 yr","evidence_value":"3 years","request_fields":bind(q)}}
    rows=[{"id":"lamps","payload":p},{"id":"term","payload":q}]
    bad_answer=copy.deepcopy(rows);bad_answer[0]["payload"]["model_answer"]="124"
    bad_approved=copy.deepcopy(good);bad_approved["lamps"]["request_fields"]=bind(bad_answer[0]["payload"])
    lost_question=copy.deepcopy(rows);lost_question[0]["payload"]["question"]=""
    bad_evidence=copy.deepcopy(good);bad_evidence["term"]["evidence_value"]="4 years"
    unsupported=copy.deepcopy(good);unsupported["term"]["evidence_value"]="not annotated"
    changed_gold=copy.deepcopy(good);changed_gold["lamps"]["gold"]="25"
    cases=[("exact",good,rows,0),("wrong_numeric_answer",bad_approved,bad_answer,1),
           ("lost_question",good,lost_question,1),("missing_row",good,rows[:1],1),
           ("duplicate_row",good,rows+rows[:1],1),("wrong_evidence_annotation",bad_evidence,rows,1),
           ("unsupported_annotation",unsupported,rows,1),("inconsistent_gold_contract",changed_gold,rows,2),
           ("wrong_contract_pin",good,rows,2)]
    result={}
    with tempfile.TemporaryDirectory(prefix="ranklineage-judge-audit-") as tmp:
        root=Path(tmp);c=root/"contract.json";o=root/"captured.json"
        for name,contract,obs,code in cases:
            raw=json.dumps(contract,sort_keys=True).encode();c.write_bytes(raw);o.write_text(json.dumps(obs),encoding="utf-8")
            pin="0"*64 if name=="wrong_contract_pin" else hashlib.sha256(raw).hexdigest()
            p=subprocess.run([sys.executable,"-S","-B",str(ROOT/"judge_audit.py"),str(c),str(o),"--require-contract-sha256",pin],cwd=root,capture_output=True,timeout=10)
            assert p.returncode==code,(name,p.returncode,p.stderr)
            result[name]={"exit":code,"output":json.loads(p.stdout) if code!=2 else None}
            assert c.read_bytes()==raw
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":main()
