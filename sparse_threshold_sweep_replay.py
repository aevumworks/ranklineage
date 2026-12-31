import itertools,json,hashlib
from collections import defaultdict
from fractions import Fraction
import numpy as np
import scipy
from scipy import sparse
import sklearn
from sklearn.preprocessing import LabelBinarizer
from sparse_threshold_sweep_receipt import review

def digest(value):
    h=hashlib.sha256()
    arrays=(value.data,value.indices,value.indptr) if sparse.issparse(value) else (value,)
    h.update(str(type(value).__name__).encode());h.update(str(value.shape).encode())
    for a in arrays:
        h.update(a.dtype.str.encode());h.update(a.tobytes())
    return h.hexdigest()

def f1(actual,truth):
    flat_actual=np.asarray(actual).ravel();flat_truth=np.asarray(truth).ravel()
    tp=int(np.sum((flat_actual==1)&(flat_truth==1)))
    fp=int(np.sum((flat_actual==1)&(flat_truth==0)))
    fn=int(np.sum((flat_actual==0)&(flat_truth==1)))
    return Fraction(2*tp,2*tp+fp+fn) if 2*tp+fp+fn else Fraction(0)

def run():
    fixtures=[
        ("binary",np.array([[0.],[.25],[.5],[.75],[1.],[.875],[.125],[.625]]),np.array([0,0,0,1,1,1,0,0])),
        ("multilabel",np.array([[.25,.75,0],[.5,.625,1],[.875,.25,.5],[0,.125,.75],[.75,.5,.25]]),
         np.array([[0,1,0],[0,0,1],[1,0,0],[0,0,1],[1,0,0]]))]
    formats={"dense":lambda x:x.copy(),"csr_matrix":sparse.csr_matrix,"csc_matrix":sparse.csc_matrix,
             "csr_array":sparse.csr_array,"csc_array":sparse.csc_array}
    thresholds=(.25,.5,.75)
    counts=defaultdict(lambda:dict(sweeps=0,calls=0,wrong_predictions=0,source_mutated=0,used_input_mutated=0,best_changed=0))
    samples=[]
    for label,scores,truth in fixtures:
        lb=LabelBinarizer().fit([0,1] if label=="binary" else truth)
        expected={t:(scores>t).astype(int).ravel() if label=="binary" else (scores>t).astype(int) for t in thresholds}
        expected_f1={t:f1(v,truth) for t,v in expected.items()}
        target_best=sorted(t for t,v in expected_f1.items() if v==max(expected_f1.values()))
        for fmt,factory in formats.items():
            for order in itertools.permutations(thresholds):
                for mode in ("reuse","copy"):
                    src=factory(scores);source_before=digest(src)
                    c=counts[label+"/"+fmt+"/"+mode];c["sweeps"]+=1
                    actual_scores={};observations=[]
                    flat_truth=truth.reshape(scores.shape)
                    plan={"source_sha256":source_before,"labels":[str(j) for j in range(scores.shape[1])],
                          "rows":[{"id":str(i),"truth":[bool(x) for x in flat_truth[i]],"scores_hex":[float(x).hex() for x in scores[i]]} for i in range(len(scores))],
                          "thresholds_hex":[float(t).hex() for t in thresholds]}
                    for t in order:
                        source_step_before=digest(src)
                        used=src if mode=="reuse" else src.copy()
                        before=digest(used)
                        result=lb.inverse_transform(used,threshold=t)
                        if sparse.issparse(result):result=result.toarray()
                        result=np.asarray(result)
                        actual_scores[t]=f1(result,truth)
                        observations.append({"threshold_hex":float(t).hex(),"source_before_sha256":source_step_before,
                                             "source_after_sha256":digest(src),"rows":[{"id":str(i),"prediction":[bool(x) for x in row]} for i,row in enumerate(result.reshape(scores.shape))]})
                        c["calls"]+=1;c["wrong_predictions"]+=not np.array_equal(result,expected[t])
                        c["source_mutated"]+=digest(src)!=source_before
                        c["used_input_mutated"]+=digest(used)!=before
                    best=sorted(t for t,v in actual_scores.items() if v==max(actual_scores.values()))
                    c["best_changed"]+=best!=target_best
                    receipt=review(plan,observations)
                    if receipt["expected_best"]!=sorted(float(t).hex() for t in target_best) or receipt["observed_best"]!=sorted(float(t).hex() for t in best):raise ValueError("sweep receipt F1 mismatch")
                    if receipt["matched"]!=(all(np.array_equal(np.array([row["prediction"] for row in stage["rows"]]).reshape(scores.shape),expected[float.fromhex(stage["threshold_hex"])].reshape(scores.shape)) for stage in observations) and digest(src)==source_before):raise ValueError("receipt verdict mismatch")
                    if fmt=="csr_matrix" and label=="binary" and order==thresholds:
                        samples.append({"mode":mode,"expected_f1":{str(t):str(v) for t,v in expected_f1.items()},
                                        "actual_f1":{str(t):str(v) for t,v in actual_scores.items()},"expected_best":target_best,"actual_best":best})
    return {"sklearn":sklearn.__version__,"scipy":scipy.__version__,"counts":dict(counts),"selected":samples}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
