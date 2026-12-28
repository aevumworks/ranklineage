"""Actual before/after heuristic and extractive span scorer on one fixed QA slice."""
import ast
import hashlib
import json
from pathlib import Path
import re
import sys
import types
from scalar_answer_receipt import review
from scalar_judge_replay import source
from squad_scalar_replay import DATA_SHA256

CANDIDATE="ee6c6ac96258b02b4d6e167e638521306de5fcc1584f7c4012f0e13067b32098"
SPAN="f5a673dbbd173e29e9ea38f1b2091d883583b77b3a4c17144b223fb0f2f9bd09"
ROSTER="4a4e0136f5b07351bff19db66ed7594ec20ee91a5b37a2919659a21bee00dac4"
def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("source pin mismatch")
    return raw

def runner(upstream,raw,name):
    mod=types.ModuleType(name);sys.modules[name]=mod;env=mod.__dict__
    exec(compile(source(upstream,"canonicalize.py"),"canonicalize.py","exec"),env)
    exec(compile(source(upstream,"schema.py"),"schema.py","exec"),env)
    fn=next(x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=="_heuristic_judge")
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"local_judge.py","exec"),env)
    return env["_heuristic_judge"]

def replay(data,upstream,pr,span):
    original=runner(upstream,source(upstream,"local_judge.py"),"matrix_baseline")
    proposed=runner(upstream,pinned(pr,CANDIDATE),"matrix_pr14")
    env={"__name__":"isolated_span_evaluator"};exec(compile(pinned(span,SPAN),"evaluate-v1.1.py","exec"),env)
    selected=[];by_id={}
    for article in json.loads(pinned(data,DATA_SHA256))["data"]:
        paragraphs=[]
        for para in article["paragraphs"]:
            context=para["context"];questions=[]
            for item in para["qas"]:
                answers=item["answers"]
                if len(answers)<2:continue
                gold=answers[0]["text"]
                if not re.fullmatch("[1-9][0-9]{0,30}",gold) or any(a["text"]!=gold or context[a["answer_start"]:a["answer_start"]+len(gold)]!=gold for a in answers):continue
                id=item["id"]
                if id in by_id:raise ValueError("duplicate question")
                by_id[id]=(gold,context);questions.append(item)
            if questions:paragraphs.append({"context":context,"qas":questions})
        if paragraphs:selected.append({"paragraphs":paragraphs})
    assert len(by_id)==648
    assert hashlib.sha256(("\n".join(sorted(by_id))+"\n").encode()).hexdigest()==ROSTER
    transforms={"exact":lambda g:g,"decimal_equivalent":lambda g:g+".0","prefix_digit":lambda g:"1"+g,
                "suffix_digit":lambda g:g+"0","empty":lambda g:""}
    rows={}
    for name,transform in transforms.items():
        predictions={id:transform(gold) for id,(gold,_) in by_id.items()}
        official=env["evaluate"](selected,predictions)
        row={"base_pass":0,"pr14_pass":0,"span_exact_pass":0,"span_f1_full":0,"typed_pass":0}
        for id,(gold,context) in by_id.items():
            prediction=predictions[id]
            row["base_pass"]+=original(prediction,gold,context).decision=="pass"
            row["pr14_pass"]+=proposed(prediction,gold,context).decision=="pass"
            row["span_exact_pass"]+=env["exact_match_score"](prediction,gold)
            row["span_f1_full"]+=env["f1_score"](prediction,gold)==1
            row["typed_pass"]+=review(gold,prediction,gold)["matched"]
            assert env["normalize_answer"](gold+".0")==env["normalize_answer"](gold+"0")
        # On this single-token slice both metrics are binary, verify full
        # evaluator aggregate against the independent per-row counters.
        assert official=={"exact_match":100*row["span_exact_pass"]/648,"f1":100*row["span_f1_full"]/648}
        rows[name]=row
    return {"rows":648,"variants":rows,"roster_sha256":ROSTER,"pr14_head":"8bca91e89be998dc2f789d4ec5a30fd630e484c5",
            "span_source_commit":"49004549e9a88b78c359b31481afa7792dbb3f4a","source_sha256":{"pr14":CANDIDATE,"span":SPAN}}
if __name__=="__main__":print(json.dumps(replay(*map(Path,sys.argv[1:5])),sort_keys=True,indent=2))
