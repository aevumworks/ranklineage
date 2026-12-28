"""Two-stage offline judge input and independently annotated numeric audit."""
import argparse
import hashlib
import json
from pathlib import Path
from judge_request_receipt import review as request_review, text_hash
from scalar_answer_receipt import review as scalar_review, scalar

def audit(contract,observations):
    if not isinstance(contract,dict) or not contract or len(contract)>10000:
        raise ValueError("invalid contract roster")
    bindings={}
    for id,row in contract.items():
        if not isinstance(row,dict) or set(row)!={"gold","evidence_value","request_fields"} or scalar(row["gold"]) is None:
            raise ValueError("invalid independent annotation")
        fields=row["request_fields"]
        if not isinstance(fields,dict) or fields.get("correct_answer")!=text_hash(row["gold"]):
            raise ValueError("gold annotation disagrees with approved request")
        # Evidence value is an independent annotation of the pinned citation text;
        # no automatic extraction is attempted.
        bindings[id]=fields
    bound=request_review(bindings,observations)
    if not bound["matched"]:
        return {"matched":False,"request":bound,"numeric":None}
    checks=[scalar_review(contract[row["id"]]["gold"],row["payload"]["model_answer"],
                          contract[row["id"]]["evidence_value"]) for row in observations]
    supported=[r for r in checks if r["answer_supported"] and r["evidence_supported"]]
    numeric={"rows":len(checks),"pass":sum(r["matched"] for r in supported),
             "fail":sum(not r["matched"] for r in supported),"unsupported":len(checks)-len(supported)}
    return {"matched":numeric["pass"]==len(checks),"request":bound,"numeric":numeric}

def load(raw):
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate member")
            result[k]=v
        return result
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("contract",type=Path);p.add_argument("captured",type=Path)
    p.add_argument("--require-contract-sha256",required=True);a=p.parse_args()
    try:
        if a.contract.stat().st_size>8*1024*1024 or a.captured.stat().st_size>64*1024*1024:
            raise ValueError("budget")
        raw=a.contract.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.require_contract_sha256:raise ValueError("contract pin mismatch")
        result=audit(load(raw),load(a.captured.read_bytes()))
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        p.exit(2,"Judge audit unavailable.\n")
    print(json.dumps(result,sort_keys=True));return 0 if result["matched"] else 1
if __name__=="__main__":raise SystemExit(main())
