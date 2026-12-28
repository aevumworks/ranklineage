"""Run actual pinned grader and shared RLE helper; fictional submissions only."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import warnings
import numpy as np
import pandas as pd
from salt_mask_replay import BASE_SHA,CANDIDATE_SHA
from strict_binary_rle import intervals

UTILS_SHA="70f903a5f4eb3bd4500f402cd9817ae06b858c9ca332c607cdd735bfcb09e60a"


class InvalidSubmissionError(Exception):
    pass


def load_functions(path,pin,names,namespace):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError("pinned source mismatch")
    nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name in names]
    if {n.name for n in nodes}!=set(names):raise ValueError("missing pinned functions")
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"<pinned upstream functions>","exec"),namespace)
    return namespace


def grader(path,pin,decode):
    return load_functions(path,pin,{"grade","iou_metric"},{"np":np,"ndarray":np.ndarray,
      "DataFrame":pd.DataFrame,"InvalidSubmissionError":InvalidSubmissionError,
      "rle_decode":decode,"IMG_HEIGHT":101,"IMG_WIDTH":101})["grade"]


def evaluate(fn,true_rle,pred_rle):
    truth=pd.DataFrame([{"id":"fictional-example","rle_mask":true_rle}])
    pred=pd.DataFrame([{"id":"fictional-example","rle_mask":pred_rle}])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",category=FutureWarning)
        warnings.simplefilter("ignore",category=RuntimeWarning)
        warnings.simplefilter("ignore",category=UserWarning)
        try:
            score=float(fn(pred,truth))*10
            if not 0<=round(score)<=10 or abs(score-round(score))>1e-8:
                raise ValueError("non-tenth score")
            return {"accepted":True,"score_tenths":round(score)}
        except (AssertionError,ValueError,OverflowError,InvalidSubmissionError) as exc:
            return {"accepted":False,"exception":type(exc).__name__}


def replay(base,candidate,utils):
    decode=load_functions(utils,UTILS_SHA,{"rle_decode"},{"np":np,"ndarray":np.ndarray})["rle_decode"]
    def guarded(text,height,width):
        try:intervals(text,height,width)
        except ValueError as exc:raise AssertionError("invalid strict RLE") from exc
        return decode(text,height,width)
    actual=grader(base,BASE_SHA,decode)
    patched=grader(candidate,CANDIDATE_SHA,decode)
    guarded_grade=grader(candidate,CANDIDATE_SHA,guarded)
    cases=[
        ("empty_control","","",True),
        ("last_pixel_control","10201 1","10201 1",True),
        ("two_runs_control","1 1 4 1","1 1 4 1",True),
        ("adjacent_runs_control","1 2","1 1 2 1",True),
        ("partial_control","1 6","1 4",True),
        ("empty_prediction_control","1 10201","",True),
        ("odd_single_token","","1",False),
        ("odd_broadcast","1 1 4 1","1 1 4",False),
        ("starts_after_raster","","10202 1",False),
        ("last_pixel_overrun","10201 1","10201 2",False),
        ("large_start_overrun","","9223372036854775807 4",False),
        ("oversized_length","1 10201","1 999999",False),
        ("underscore_integer","10 1","1_0 1",False),
        ("signed_integer","1 1","+1 1",False),
        ("unsorted","1 1 4 1","4 1 1 1",False),
        ("overlap","1 4","1 3 3 2",False),
        ("zero_length","","1 0",False),
        ("negative_start","","-1 1",False),
    ]
    reference=np.array([[True,False,False],[True,True,True]],dtype=bool)
    if not np.array_equal(decode("1 2 4 1 6 1",2,3),reference):
        raise ValueError("unexpected native column-major layout")
    rows=[]
    for label,t,p,valid in cases:
        row={"case":label,"strict_valid":valid,"baseline":evaluate(actual,t,p),
             "candidate":evaluate(patched,t,p),"strict_guarded_candidate":evaluate(guarded_grade,t,p)}
        if row["strict_guarded_candidate"]["accepted"]!=valid:raise ValueError("guard verdict mismatch")
        if valid and row["candidate"]!=row["strict_guarded_candidate"]:raise ValueError("valid input changed")
        rows.append(row)
    malformed=[r for r in rows if not r["strict_valid"]]
    structural=[r for r in malformed if r["case"] not in ("underscore_integer","signed_integer")]
    lexical=[r for r in malformed if r["case"] in ("underscore_integer","signed_integer")]
    return {"numpy":np.__version__,"pandas":pd.__version__,"utils_sha256":UTILS_SHA,
      "cases":len(rows),"malformed_count":len(malformed),
      "structural_count":len(structural),"candidate_accepts_structural":sum(r["candidate"]["accepted"] for r in structural),
      "stricter_decimal_policy_controls":len(lexical),
      "baseline_accepts_malformed":sum(r["baseline"]["accepted"] for r in malformed),
      "candidate_accepts_malformed":sum(r["candidate"]["accepted"] for r in malformed),
      "candidate_malformed_full_credit":sum(r["candidate"].get("score_tenths")==10 for r in malformed),
      "guarded_accepts_malformed":sum(r["strict_guarded_candidate"]["accepted"] for r in malformed),
      "rows":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("baseline");p.add_argument("candidate");p.add_argument("utils");a=p.parse_args()
    print(json.dumps(replay(a.baseline,a.candidate,a.utils),sort_keys=True,indent=2))
