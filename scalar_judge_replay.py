"""Replay exact upstream functions in isolation; no retrieval/model execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import types
from scalar_answer_receipt import review

PINNED={"canonicalize.py":"caed31d5e5bf41f01f6b062af22254631c9db5e8031987f434a59bba2102a296",
        "local_judge.py":"4fad43c881f7dbeaef6d72e567824d1a79e61adbb6dc6e37e3c7e2edad21f8b6",
        "schema.py":"fc19a55d78bf0534df887095e0ac339d8e373e14768a8575b71d69e3c1b7e27b"}
def source(root,name):
    raw=(root/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINNED[name]:raise ValueError("source pin mismatch")
    return raw

def replay(root):
    # Actual canonicalizer and actual Pydantic JudgeDecision; isolate only
    # upstream heuristic function AST to avoid importing service/network modules.
    module=types.ModuleType("pinned_judge_fixture");sys.modules[module.__name__]=module;env=module.__dict__
    exec(compile(source(root,"canonicalize.py"),"canonicalize.py","exec"),env)
    exec(compile(source(root,"schema.py"),"schema.py","exec"),env)
    tree=ast.parse(source(root,"local_judge.py"))
    fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="_heuristic_judge")
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"local_judge.py","exec"),env)
    judge=env["_heuristic_judge"]
    summary={};score={"A":{"legacy":0,"exact":0},"B":{"legacy":0,"exact":0}}
    def case(name,gold,pred,evidence,expected,system=None):
        legacy=judge(pred,gold,"Recorded value: "+evidence+".").decision=="pass"
        result=review(gold,pred,evidence)["matched"]
        assert result==expected,(name,gold,pred,evidence)
        row=summary.setdefault(name,{"cases":0,"legacy_pass":0,"expected_pass":0,"legacy_false_pass":0,"legacy_false_fail":0,"exact_mismatch":0})
        row["cases"]+=1;row["legacy_pass"]+=legacy;row["expected_pass"]+=expected
        row["legacy_false_pass"]+=legacy and not expected;row["legacy_false_fail"]+=not legacy and expected;row["exact_mismatch"]+=result!=expected
        if system:score[system]["legacy"]+=legacy;score[system]["exact"]+=result
    for n in range(11,41):
        x=str(n)
        for unit in (""," yr"):
            gold=x+unit
            case("exact",gold,gold,gold,True)
            case("decimal_equivalent",gold,x+".0"+unit,x+".00"+unit,True)
            case("prefix_wrong",gold,"1"+gold,gold,False)
            case("empty_answer",gold,"",gold,False)
            case("wrong_unit",gold,x+" v",gold,False)
            case("wrong_evidence",gold,gold,"1"+gold,False)
        gold=x+" yr"
        case("alias_evidence",gold,x+" years",x+" years",True,"A")
        case("padded_wrong_answer",gold,"1"+gold,gold,False,"B")
    return {"source_sha256":PINNED,"case_groups":summary,"paired_systems":score,"cases":sum(x["cases"] for x in summary.values())}
if __name__=="__main__":print(json.dumps(replay(Path(sys.argv[1])),sort_keys=True,indent=2))
