"""Independent audit of a pinned upstream mask scorer and existing PR #184.

Only the exact iou_metric AST is executed; no full benchmark or data download.
"""
import argparse
import ast
from collections import Counter,defaultdict
import hashlib
from itertools import combinations
import json
from pathlib import Path
import warnings
import numpy as np
from binary_mask_score import score as interval_score
from strict_binary_rle import iter_intervals

BASE_SHA="3e4ca332f8c61281ebc3457c7fb5503401e32e9a103fed7c4baeb0467bc44b44"
CANDIDATE_SHA="adc1c5fd5c6584e61587aa652820be5ed6f1aec94d765dc2cb3dafdcf675be83"


def load_score(path,pin):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError("pinned upstream source mismatch")
    module=ast.parse(raw)
    func,=[node for node in module.body if isinstance(node,ast.FunctionDef) and node.name=="iou_metric"]
    scope={"np":np,"ndarray":np.ndarray}
    exec(compile(ast.Module(body=[func],type_ignores=[]),"<pinned iou_metric>","exec"),scope)
    return scope["iou_metric"]


def truth_score(tp,fp,fn):
    # Exact rational strict threshold comparison: IoU > 0.50,...,0.95.
    union=tp+fp+fn
    if not union:return 10
    return sum(20*tp>k*union for k in range(10,20))


def score_tenths(fn,y,p):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",category=RuntimeWarning)
        warnings.simplefilter("ignore",category=UserWarning)
        value=float(fn(y,p))*10
    rounded=round(value)
    if not 0<=rounded<=10 or abs(value-rounded)>1e-8:
        raise ValueError("non-tenth score")
    return rounded


def masks(tp,fp,fn,tn):
    size=tp+fp+fn+tn
    y=np.zeros(size,dtype=bool);p=np.zeros(size,dtype=bool)
    y[:tp+fn]=True;p[:tp]=True;p[tp+fn:tp+fn+fp]=True
    return y,p


def counts(y,p):
    return (int(np.count_nonzero(y&p)),int(np.count_nonzero(~y&p)),
            int(np.count_nonzero(y&~p)),int(np.count_nonzero(~y&~p)))


def rle_from_mask(mask):
    # Independent column-major encoding for the new no-raster scorer.
    flat=mask.ravel(order="F")
    starts=np.flatnonzero(flat & ~np.r_[False,flat[:-1]])
    ends=np.flatnonzero(flat & ~np.r_[flat[1:],False])+1
    return " ".join(f"{a+1} {b-a}" for a,b in zip(starts,ends))


def replay(base,candidate):
    before=load_score(base,BASE_SHA);after=load_score(candidate,CANDIDATE_SHA)
    panels=defaultdict(list)
    for a in range(16):
        for b in range(16):
            y=np.array([(a>>i)&1 for i in range(4)],dtype=bool).reshape(2,2)
            p=np.array([(b>>i)&1 for i in range(4)],dtype=bool).reshape(2,2)
            panels["all_2x2_pairs"].append((counts(y,p),y,p))
    # Exact exhaustive contingency counts for 9 pixels (220 classes).
    for tp in range(10):
        for fp in range(10-tp):
            for fn in range(10-tp-fp):
                tn=9-tp-fp-fn;v=(tp,fp,fn,tn)
                y,p=masks(*v);panels["all_3x3_contingencies"].append((v,y.reshape(3,3),p.reshape(3,3)))
    # Actual upstream image shape; every strict threshold and +/- one
    # intersection pixel around an exact 100-pixel union.
    for threshold in range(50,100,5):
        for delta in (-1,0,1):
            tp=threshold+delta;v=(tp,100-tp,0,10201-100)
            y,p=masks(*v);panels["native_shape_thresholds"].append((v,y.reshape(101,101),p.reshape(101,101)))
    for foreground in sorted({0,1,10201,*[10201*x//100 for x in range(1,100)]}):
        v=(0,0,foreground,10201-foreground)
        y,p=masks(*v);panels["native_shape_empty_prediction"].append((v,y.reshape(101,101),p.reshape(101,101)))
    summaries={};count_groups=defaultdict(list);witness=None
    for panel,fixtures in panels.items():
        mismatches=Counter()
        for (tp,fp,fn,tn),y,p in fixtures:
            expected=truth_score(tp,fp,fn)
            h,w=y.shape
            independent=interval_score(iter_intervals(rle_from_mask(y),h,w),
                                       iter_intervals(rle_from_mask(p),h,w),h*w)
            if (independent["tp"],independent["fp"],independent["fn"],independent["tn"],
                    independent["score_tenths"])!=(tp,fp,fn,tn,expected):
                raise ValueError("independent interval scorer disagrees with mask counts")
            old,new=score_tenths(before,y,p),score_tenths(after,y,p)
            for label,observed in (("baseline",old),("candidate",new)):
                if observed!=expected:
                    mismatches[label]+=1
                    if tp==fp==0 and fn>0:mismatches[label+"_empty_prediction"]+=1
            if panel=="all_3x3_contingencies":
                count_groups[tp+fn].append({"counts":[tp,fp,fn,tn],"baseline":old,"candidate":new,"reference":expected})
        summaries[panel]={"cases":len(fixtures),"baseline_mismatches":mismatches["baseline"],
                            "candidate_mismatches":mismatches["candidate"],
                            "baseline_empty_prediction_mismatches":mismatches["baseline_empty_prediction"],
                            "candidate_empty_prediction_mismatches":mismatches["candidate_empty_prediction"]}
    reversals=Counter({key:0 for key in ("strict_reference_pairs","baseline_reversed","baseline_ties_instead","candidate_reversed","candidate_ties_instead")})
    for truth_area,rows in count_groups.items():
        for a,b in combinations(rows,2):
            rank=a["reference"]-b["reference"]
            if not rank:continue
            reversals["strict_reference_pairs"]+=1
            for label in ("baseline","candidate"):
                observed=a[label]-b[label]
                if observed*rank<0:
                    reversals[label+"_reversed"]+=1
                    if label=="baseline" and witness is None:witness={"truth_foreground":truth_area,"a":a,"b":b}
                elif observed==0:reversals[label+"_ties_instead"]+=1
    if sum(v["cases"] for v in summaries.values())!=608 or any(v["candidate_mismatches"] for v in summaries.values()) or reversals["candidate_reversed"] or reversals["candidate_ties_instead"]:
        raise ValueError("unexpected bounded candidate replay")
    return {"numpy":np.__version__,"baseline_source_sha256":BASE_SHA,"candidate_source_sha256":CANDIDATE_SHA,
            "score_unit":"tenths","panels":summaries,"within_same_truth_area_pairs":dict(reversals),
            "first_baseline_reversal":witness}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("baseline");p.add_argument("candidate");a=p.parse_args()
    print(json.dumps(replay(a.baseline,a.candidate),sort_keys=True,indent=2))
