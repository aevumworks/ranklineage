"""Actual pinned RLE and grade functions, compared under optimization, all local fictional data."""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
import warnings
import numpy as np
import pandas as pd

from execution_mode_receipt import review
from salt_rle_replay import UTILS_SHA, BASE_SHA, InvalidSubmissionError


def raw(value):return json.dumps(value,sort_keys=True,separators=(",",":")).encode()
def digest(value):return hashlib.sha256(raw(value)).hexdigest()


def nodes(path,pin,names):
    content=Path(path).read_bytes()
    if hashlib.sha256(content).hexdigest()!=pin:raise ValueError("pinned source differs")
    result=[x for x in ast.parse(content).body if isinstance(x,ast.FunctionDef) and x.name in names]
    if {x.name for x in result}!=set(names):raise ValueError("pinned functions missing")
    return result


class ExplicitAssertions(ast.NodeTransformer):
    def visit_Assert(self,node):
        return ast.copy_location(ast.If(test=ast.UnaryOp(op=ast.Not(),operand=node.test),
            body=[ast.Raise(exc=ast.Call(func=ast.Name(id="AssertionError",ctx=ast.Load()),
                args=[node.msg] if node.msg else [],keywords=[]),cause=None)],orelse=[]),node)


def candidate(original):
    fn=ExplicitAssertions().visit(copy.deepcopy(original))
    body=[];added_pair=added_bound=False
    for statement in fn.body:
        if isinstance(statement,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="starts" for x in statement.targets):
            if isinstance(statement.value,ast.BinOp):
                body+=ast.parse("if any(start + length - 1 > height * width for start, length in zip(starts, lengths)):\n    raise AssertionError('An RLE pair extends beyond the image.')").body
                added_bound=True
        body.append(statement)
        if isinstance(statement,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="s" for x in statement.targets):
            body+=ast.parse("if len(s) % 2 != 0:\n    raise AssertionError('The RLE string must contain complete start/length pairs.')").body
            added_pair=True
    if not added_pair or not added_bound:raise ValueError("expected pinned guard positions missing")
    fn.body=body
    return ast.fix_missing_locations(fn)


def load(functions,namespace,optimize):
    module=ast.fix_missing_locations(ast.Module(body=copy.deepcopy(functions),type_ignores=[]))
    exec(compile(module,"<pinned-functions>","exec",optimize=optimize),namespace)
    return namespace


def result(callback):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            value=callback()
            if isinstance(value,np.ndarray):
                v={"shape":list(value.shape),"values":value.astype(int).tolist()}
            else:
                v={"scalar":str(value)}
            return {"accepted":True,"result_sha256":digest(v)}
        except (AssertionError,ValueError,OverflowError,AttributeError,TypeError,InvalidSubmissionError) as e:
            return {"accepted":False,"exception":type(e).__name__}


def contract_and_calls():
    invalid=["1 1 4","1","6 2","7 1","1 999999999999999999999999999999",
             "999999999999999999999999999999 1","2 1 1 1","1 2 2 1",
             "1 0","0 1","-1 1","1 -1"]
    types=[(None,2,3),("","2",3),("",2,"3")]
    valid=[("",[]),("  ",[]),("1 1",[0]),("6 1",[5]),("1 2 3 1",[0,1,2]),("1 6",list(range(6)))]
    grade=["1 1 4","10201 2","0 1","1 2 2 1"]
    cases={};calls=[]
    for i,text in enumerate(invalid):
        case=f"invalid_pair_{i+1}";cases[case]={"accepted":False,"exception":"AssertionError"};calls.append((case,"decoder",(text,2,3)))
    for i,args in enumerate(types):
        case=f"invalid_arg_{i+1}";cases[case]={"accepted":False,"exception":"AssertionError"};calls.append((case,"decoder",args))
    for i,(text,positions) in enumerate(valid):
        case=f"valid_mask_{i+1}"
        # Independent column-major placement from explicitly approved offsets.
        vals=[[int(col*2+row in positions) for col in range(3)] for row in range(2)]
        cases[case]={"accepted":True,"result_sha256":digest({"shape":[2,3],"values":vals})}
        calls.append((case,"decoder",(text,2,3)))
    for i,text in enumerate(grade):
        case=f"grader_invalid_{i+1}";cases[case]={"accepted":False,"exception":"InvalidSubmissionError"};calls.append((case,"grade",text))
    return {"version":1,"cases":cases},calls


def replay(utils,grade_source):
    source,=nodes(utils,UTILS_SHA,{"rle_decode"})
    grade_nodes=nodes(grade_source,BASE_SHA,{"grade","iou_metric"})
    contract,calls=contract_and_calls()
    contract_raw=raw(contract);pin=hashlib.sha256(contract_raw).hexdigest()
    variants={}
    for label,fn in (("baseline",source),("explicit_guard_candidate",candidate(source))):
        observations=[]
        for mode,level in (("normal",0),("optimized",1)):
            decoder=load([fn],{"np":np,"ndarray":np.ndarray},level)["rle_decode"]
            grader=load(grade_nodes,{"np":np,"ndarray":np.ndarray,"DataFrame":pd.DataFrame,
                       "InvalidSubmissionError":InvalidSubmissionError,"rle_decode":decoder,
                       "IMG_HEIGHT":101,"IMG_WIDTH":101},level)["grade"]
            for case,kind,args in calls:
                if kind=="decoder":observed=result(lambda:decoder(*args))
                else:
                    sub=pd.DataFrame([{"id":"fictional","rle_mask":args}])
                    truth=pd.DataFrame([{"id":"fictional","rle_mask":"1 10201"}])
                    observed=result(lambda:grader(sub,truth))
                observations.append({"case":case,"mode":mode,"outcome":observed})
        verdict=review(contract_raw,raw(observations),pin)
        variants[label]={"observations":observations,"receipt":verdict}
    if variants["baseline"]["receipt"]["matched"] or not variants["explicit_guard_candidate"]["receipt"]["matched"]:
        raise ValueError("unexpected baseline/candidate result")
    return {"numpy":np.__version__,"pandas":pd.__version__,"contract":contract,
            "contract_sha256":pin,"variants":variants,"live_api_calls":0,"datasets_downloaded":0}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("utils");p.add_argument("grade");a=p.parse_args()
    print(json.dumps(replay(a.utils,a.grade),sort_keys=True,indent=2))
