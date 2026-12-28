"""Capture actual upstream local-judge request assembly on fixed annotated rows."""
import ast
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import types
from types import SimpleNamespace
from judge_request_receipt import bind,review
from scalar_judge_replay import source
from squad_scalar_replay import DATA_SHA256

def replay(data,upstream,combined=False):
    raw=data.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:raise ValueError("dataset pin")
    mod=types.ModuleType("pinned_request_fixture");sys.modules[mod.__name__]=mod;env=mod.__dict__
    exec(compile(source(upstream,"canonicalize.py"),"canonicalize.py","exec"),env)
    exec(compile(source(upstream,"schema.py"),"schema.py","exec"),env)
    calls=[]
    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(output_text='{"decision":"pass","correctness":1,"grounding":1,"rationale":"mock"}')
    # Only the transport and constant system rubric are synthetic; actual function
    # source is pinned. No provider client or retrieval pipeline is imported.
    cli=types.ModuleType("cli");cli.__path__=[]
    shim=types.ModuleType("cli.env_utils");shim.build_openai_client=lambda cfg:SimpleNamespace(responses=SimpleNamespace(create=create))
    sys.modules["cli"]=cli;sys.modules["cli.env_utils"]=shim
    env.update(RootConfig=SimpleNamespace,SINGLE_RUBRIC_QA_GROUNDED="fixed fictional rubric",json=json)
    fn=next(x for x in ast.parse(source(upstream,"local_judge.py")).body if isinstance(x,ast.FunctionDef) and x.name=="_llm_judge")
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"local_judge.py","exec"),env)
    cfg=SimpleNamespace(evals=SimpleNamespace(judge=SimpleNamespace(model="fixture")))
    contract={};observed=[];projected=[];groups=defaultdict(set);full_groups=defaultdict(set)
    audit_contract={};corrupted_contract={};corrupted=[]
    for article in json.loads(raw)["data"]:
        for para in article["paragraphs"]:
            context=para["context"]
            for item in para["qas"]:
                answers=item["answers"]
                if len(answers)<2:continue
                gold=answers[0]["text"]
                if not re.fullmatch("[1-9][0-9]{0,30}",gold) or any(a["text"]!=gold or context[a["answer_start"]:a["answer_start"]+len(gold)]!=gold for a in answers):continue
                q=item["question"];id=item["id"]
                expected={"question":q,"model_answer":gold,"correct_answer":gold,"citation_text":context}
                before=len(calls)
                decision=env["_llm_judge"](cfg,gold,gold,context)
                assert decision.decision=="pass" and len(calls)==before+1
                user=calls[-1]["input"][1];assert user["role"]=="user"
                actual=json.loads(user["content"])
                contract[id]=bind(expected)
                audit_contract[id]={"gold":gold,"evidence_value":gold,"request_fields":contract[id]}
                altered_expected={**expected,"model_answer":"1"+gold}
                corrupted_contract[id]={"gold":gold,"evidence_value":gold,"request_fields":bind(altered_expected)}
                observed.append({"id":id,"payload":actual})
                # Deliberately idealized corrected projection (not a second SDK run).
                corrected={**actual,"question":q}
                projected.append({"id":id,"payload":corrected})
                corrupted.append({"id":id,"payload":{**corrected,"model_answer":"1"+gold}})
                key=lambda p:hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()
                groups[key(actual)].add(q);full_groups[key(corrected)].add(q)
    assert len(contract)==648 and len(calls)==648
    if combined:
        from judge_audit import audit
        return {"actual_missing_question":audit(audit_contract,observed),
                "corrected_projection":audit(audit_contract,projected),
                "bound_corrupted_projection":audit(corrupted_contract,corrupted)}
    collision=lambda mapping:{"distinct_payloads":len(mapping),"different_question_collision_groups":sum(len(v)>1 for v in mapping.values()),"largest_distinct_question_group":max(map(len,mapping.values()))}
    return {"rows":len(contract),"mock_calls":len(calls),"legacy_receipt":review(contract,observed),
            "corrected_projection_receipt":review(contract,projected),"legacy_collisions":collision(groups),
            "corrected_projection_collisions":collision(full_groups),
            "source_sha256":hashlib.sha256(source(upstream,"local_judge.py")).hexdigest(),"dataset_sha256":DATA_SHA256}
if __name__=="__main__":print(json.dumps(replay(Path(sys.argv[1]),Path(sys.argv[2]),"--combined" in sys.argv[3:]),sort_keys=True,indent=2))
