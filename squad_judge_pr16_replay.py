"""Actual base/PR16 local judge threaded call path with fictional transport."""
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
import hashlib
import json
from pathlib import Path
import re
import sys
import threading
import time
import types
from typing import Any,Dict,List
from judge_request_receipt import bind,review
from scalar_judge_replay import source
from squad_scalar_replay import DATA_SHA256

HEAD="a2b764d86aa225e2e9b1cc6c2dbb1a9a6ff04bc5"
SHA="2b0b039bbc484261f63a50546faa085d46b22c3e11d4118576ec0758654b885c"

class Item(types.SimpleNamespace):
    def model_dump(self):return dict(vars(self))

def data_rows(data):
    raw=data.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:raise ValueError("data pin")
    selected=[]
    for a in json.loads(raw)["data"]:
        for p in a["paragraphs"]:
            context=p["context"]
            for q in p["qas"]:
                answers=q["answers"]
                if len(answers)<2:continue
                gold=answers[0]["text"]
                if not re.fullmatch("[1-9][0-9]{0,30}",gold) or any(x["text"]!=gold or context[x["answer_start"]:x["answer_start"]+len(gold)]!=gold for x in answers):continue
                selected.append(types.SimpleNamespace(item=Item(id=q["id"],question=q["question"],correct_answer=gold,citation_text=context)))
    counts=Counter(x.item.question for x in selected)
    # Retrieval stub identifies a row by its actual input question. Repeated
    # question strings would be ambiguous, so exclude all of them before replay.
    unique=[x for x in selected if counts[x.item.question]==1]
    assert len(selected)==648
    return unique,len(selected)

def run(upstream,raw,rows,name):
    module=types.ModuleType(name);sys.modules[name]=module;env=module.__dict__
    exec(compile(source(upstream,"canonicalize.py"),"canonicalize.py","exec"),env)
    exec(compile(source(upstream,"schema.py"),"schema.py","exec"),env)
    local=threading.local()
    seen=[];lock=threading.Lock();barrier=threading.Barrier(2)
    by_query={x.item.question:x.item for x in rows}
    by_id={x.item.id:x.item for x in rows}
    contract={id:bind({"question":item.question,"model_answer":item.correct_answer,
                       "correct_answer":item.correct_answer,"citation_text":item.citation_text}) for id,item in by_id.items()}
    def answer_query(store,cfg,query):
        item=by_query[query];local.id=item.id
        return {"answer_text":item.correct_answer}
    def create(**kwargs):
        user=kwargs["input"][1];assert user["role"]=="user"
        with lock:
            seen.append({"id":local.id,"payload":json.loads(user["content"])})
            ordinal=len(seen)
        if ordinal<=2:barrier.wait(timeout=5)
        return types.SimpleNamespace(output_text='{"decision":"pass","correctness":1,"grounding":1,"rationale":"fictional"}')
    # The data loader, retrieval, store and API transport are deliberately
    # mocked, with the actual upstream threadpool and request assembly intact.
    cli=types.ModuleType("cli");cli.__path__=[]
    shim=types.ModuleType("cli.env_utils");shim.build_openai_client=lambda cfg:types.SimpleNamespace(responses=types.SimpleNamespace(create=create))
    sys.modules["cli"]=cli;sys.modules["cli.env_utils"]=shim
    stores=types.ModuleType("stores");stores.__path__=[]
    base=types.ModuleType("stores.base");base.make_store_from_config=lambda cfg:object()
    sys.modules["stores"]=stores;sys.modules["stores.base"]=base
    env.update(RootConfig=types.SimpleNamespace,GraderResult=types.SimpleNamespace,
       Any=Any,Dict=Dict,List=List,Path=Path,time=time,json=json,ThreadPoolExecutor=ThreadPoolExecutor,
       as_completed=as_completed,rprint=lambda *_:None,load_and_validate_jsonl=lambda _:rows,
       answer_query=answer_query,run_config_graders=lambda *a,**k:[],summarize_graders=lambda *a:"",
       SINGLE_RUBRIC_QA_GROUNDED="fixed fictional rubric")
    names={"_heuristic_judge","_llm_judge","_normalize_score","_apply_config_graders","run_local_judge"}
    tree=ast.parse(raw)
    functions=[fn for fn in tree.body if isinstance(fn,ast.FunctionDef) and fn.name in names]
    assert {x.name for x in functions}==names
    exec(compile(ast.Module(body=functions,type_ignores=[]),"local_judge.py","exec"),env)
    cfg=types.SimpleNamespace(project="fixture",evals=types.SimpleNamespace(judge=types.SimpleNamespace(model="fixture"),
          openai_evals=types.SimpleNamespace(graders=[]),thresholds=types.SimpleNamespace(pass_rate=1)))
    report=env["run_local_judge"](cfg,"unused.jsonl")
    assert report["num_items"]==len(rows)
    returned=report["rows"]
    assert len(returned)==len(rows) and len({r["id"] for r in returned})==len(rows)
    matches=sum(r["question"]==by_id[r["id"]].question and r["answer"]==by_id[r["id"]].correct_answer for r in returned)
    return {"actual_requests":len(seen),"first_two_overlap":not barrier.broken,"returned_question_answer_matches":matches,
            "receipt":review(contract,seen)}

def replay(data,upstream,candidate):
    rows,total=data_rows(data)
    raw=candidate.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError("PR head content pin")
    ids=hashlib.sha256(("\n".join(sorted(x.item.id for x in rows))+"\n").encode()).hexdigest()
    return {"initial_rows":total,"unique_question_rows":len(rows),"excluded_duplicate_question_rows":total-len(rows),
       "roster_sha256":ids,"candidate_head":HEAD,"candidate_file_sha256":SHA,
       "base":run(upstream,source(upstream,"local_judge.py"),rows,"base_pr16"),
       "candidate":run(upstream,raw,rows,"candidate_pr16")}
if __name__=="__main__":print(json.dumps(replay(*map(Path,sys.argv[1:4])),sort_keys=True,indent=2))
