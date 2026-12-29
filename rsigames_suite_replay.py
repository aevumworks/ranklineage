"""Pinned actual RSIGames-Play scorer with fictional fixed-result suite variants."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from suite_declaration_receipt import review,sha

SOURCE_SHA = "e0bb4660d22105f775ec6fb99d493c94a251612d8e26155f29ba7c7751bb37ba"


def raw(value):
    return json.dumps(value,sort_keys=True).encode()


def replay(source):
    source=Path(source)
    code=source.read_bytes()
    if sha(code)!=SOURCE_SHA:raise ValueError("pinned upstream source differs")
    approved={"suite_id":"fictional-v1","cases":[
        {"id":"standard","game":"fixture","task":"same","split":"standard",
         "reference_actions":2,"action_budget":12,"time_budget_ms":6000,"seed":1},
        {"id":"holdout","game":"fixture","task":"same","split":"holdout",
         "reference_actions":8,"action_budget":12,"time_budget_ms":6000,"seed":2}]}
    def result(name,actions):
        return {"suite_id":"fictional-v1","configuration":name,"episodes":[
            {"case_id":row["id"],"outcome":"success","evidence":"fictional-receipt",
             "native_actions":n,"elapsed_ms":1000}
            for row,n in zip(approved["cases"],actions)]}
    results=[raw(result("A",[2,8])),raw(result("B",[8,2]))]
    reference=copy.deepcopy(approved)
    reference["cases"][0]["reference_actions"]=8
    reference["cases"][1]["reference_actions"]=2
    reverse={**approved,"cases":list(reversed(approved["cases"]))}
    seed=copy.deepcopy(approved);seed["cases"][0]["seed"]=99
    rows=[]
    with TemporaryDirectory(prefix="rsigames-suite-") as tmp:
        root=Path(tmp);script=root/"score.py";script.write_bytes(code)
        suite=root/"suite.json";a=root/"a.json";b=root/"b.json"
        a.write_bytes(results[0]);b.write_bytes(results[1])
        for name,document,want,winning in (
            ("approved",approved,True,"A"),("case_order",reverse,True,"A"),
            ("reference_swap",reference,False,"B"),("reset_seed_change",seed,False,"A")):
            suite.write_bytes(raw(document))
            p=subprocess.run([sys.executable,"-S","-B",str(script),str(suite),str(a),
                              "--baseline",str(b)],capture_output=True,text=True,timeout=15)
            if p.returncode:raise ValueError(p.stderr)
            scores=json.loads(p.stdout)
            score_a=scores["candidate"]["score"];score_b=scores["baseline"]["score"]
            receipt=review(raw(approved),suite.read_bytes(),sha(raw(approved)))
            if (score_a==score_b or ("A" if score_a>score_b else "B")!=winning
                    or receipt["matched"]!=want or scores["comparison"]["matched_cases"]!=2
                    or a.read_bytes()!=results[0] or b.read_bytes()!=results[1]):
                raise ValueError("native suite declaration control differs")
            rows.append({"case":name,"native_exit":p.returncode,"score_A":score_a,"score_B":score_b,
                         "winner":winning,"complete_pairs":scores["comparison"]["matched_cases"],
                         "receipt":receipt})
    return {"upstream_source_sha256":SOURCE_SHA,"results_sha256":[sha(r) for r in results],"rows":rows}


if __name__=="__main__":print(json.dumps(replay(sys.argv[1]),sort_keys=True,indent=2))
