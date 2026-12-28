"""Human-annotated SQuAD numeric slice; fixed synthetic response perturbations."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import types
from scalar_answer_receipt import review
from scalar_judge_replay import source

DATA_SHA256="95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9"

def replay(path,upstream):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:raise ValueError("dataset digest mismatch")
    module=types.ModuleType("pinned_squad_judge");sys.modules[module.__name__]=module;env=module.__dict__
    exec(compile(source(upstream,"canonicalize.py"),"canonicalize.py","exec"),env)
    exec(compile(source(upstream,"schema.py"),"schema.py","exec"),env)
    tree=ast.parse(source(upstream,"local_judge.py"))
    fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="_heuristic_judge")
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"local_judge.py","exec"),env)
    judge=env["_heuristic_judge"]
    doc=json.loads(raw);counts=Counter();ids=[];groups={}
    def observe(name,gold,answer,context,expect):
        actual=judge(answer,gold,context).decision=="pass"
        typed=review(gold,answer,gold)["matched"] # use human annotated exact span, never infer from passage
        assert typed==expect,(name,gold,answer)
        row=groups.setdefault(name,{"cases":0,"legacy_pass":0,"expected_pass":0,"legacy_false_pass":0,"legacy_false_fail":0,"typed_mismatch":0})
        row["cases"]+=1;row["legacy_pass"]+=actual;row["expected_pass"]+=expect
        row["legacy_false_pass"]+=actual and not expect;row["legacy_false_fail"]+=not actual and expect;row["typed_mismatch"]+=typed!=expect
    for article in doc["data"]:
        for para in article["paragraphs"]:
            context=para["context"]
            for item in para["qas"]:
                counts["all_questions"]+=1
                answers=item["answers"]
                if len(answers)<2:
                    counts["under_two_annotators"]+=1;continue
                gold=answers[0]["text"]
                if not re.fullmatch("[1-9][0-9]{0,30}",gold):
                    counts["first_answer_not_positive_integer"]+=1;continue
                if any(a["text"]!=gold for a in answers):
                    counts["unanimity_failed"]+=1;continue
                if any(context[a["answer_start"]:a["answer_start"]+len(gold)]!=gold for a in answers):
                    counts["invalid_offsets"]+=1;continue
                ids.append(item["id"])
                counts["eligible"]+=1
                observe("exact",gold,gold,context,True)
                observe("decimal_equivalent",gold,gold+".0",context,True)
                observe("prefix_digit",gold,"1"+gold,context,False)
                observe("suffix_digit",gold,gold+"0",context,False)
                observe("empty",gold,"",context,False)
                # Strict subset: wrong number need not even occur as a complete
                # digit sequence anywhere in the real evidence passage.
                wrong="1"+gold
                if re.search(r"(?<![0-9])"+re.escape(wrong)+r"(?![0-9])",context) is None:
                    observe("prefix_absent_from_passage",gold,wrong,context,False)
    assert len(ids)==len(set(ids)) and counts["eligible"]>0
    roster=hashlib.sha256(("\n".join(sorted(ids))+"\n").encode()).hexdigest()
    return {"data_sha256":DATA_SHA256,"counts":dict(counts),"roster_sha256":roster,"groups":groups,
            "note":"Synthetic answer perturbations against exact unanimous human-annotated spans; no model inference."}
if __name__=="__main__":print(json.dumps(replay(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2))
