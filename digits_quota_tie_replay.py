"""Fixed native Digits votes and truth; vary only shared label-blind tie priority."""
from fractions import Fraction
import hashlib
import json
from quota_tie_receipt import compare


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import accuracy_score
    x,y=load_digits(return_X_y=True);results=[]
    for seed in (11,22,33,44,55):
        tr,te=train_test_split(np.arange(len(y)),test_size=.3,random_state=seed,stratify=y)
        rows=[{"id":str(int(i))} for i in te];data=[]
        for key,k in (("a",3),("b",9)):
            model=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[tr],y[tr])
            p=model.predict_proba(x[te]);pred=model.classes_[p.argmax(axis=1)]
            votes=np.rint(p.max(axis=1)*k).astype(int);good=pred==y[te]
            assert np.array_equal(votes/k,p.max(axis=1))
            for row,v,c in zip(rows,votes,good):
                row[key+"_confidence"]=str(Fraction(int(v),k));row[key+"_correct"]=bool(c)
            data.append((votes,good,pred))
        orders=[np.argsort(te),np.argsort(-te)]+[np.random.default_rng(rs).permutation(len(te)) for rs in range(32)]
        curves=[]
        for order in orders:
            cumulative=[]
            for votes,good,_ in data:
                # Stable confidence sort preserves the same independent
                # priority within every tied confidence group.
                ix=order[np.argsort(-votes[order],kind="stable")]
                cumulative.append(np.cumsum(good[ix]))
            curves.append(cumulative[0]-cumulative[1])
        gaps=np.array(curves)
        opposite=np.flatnonzero((gaps.min(axis=0)<0)&(gaps.max(axis=0)>0))
        j=485 # report the fixed 90% quota used by the earlier coverage study
        controls=[]
        for i,order in enumerate(orders):
            chosen=[str(int(te[idx])) for idx in order]
            r=compare(rows,j+1,chosen)
            assert r["shared_priority"]["a_minus_b_correct"]==int(gaps[i,j])
            for key,(votes,good,pred) in zip(("a","b"),data):
                ix=order[np.argsort(-votes[order],kind="stable")][:j+1]
                assert abs(float(Fraction(r[key]["chosen_accuracy"]))-accuracy_score(y[te][ix],pred[ix]))<1e-12
            bounds=r["independent_gap_correct_bounds"]
            assert bounds[0]<=int(gaps[i,j])<=bounds[1]
            controls.append(r)
        exact=compare(rows,j+1,shared_exact=True)["exact_common_priority"]
        assert exact["gap_correct_bounds"][0]<=int(gaps[:,j].min())<=int(gaps[:,j].max())<=exact["gap_correct_bounds"][1]
        results.append({"seed":seed,"test_ids_sha256":hashlib.sha256(json.dumps(te.tolist()).encode()).hexdigest(),
            "strict_reversal_quota_count":len(opposite),"scanned_quotas":len(te),"priority_count":len(orders),
            "fixed_quota":j+1,"observed_gap_correct":[int(gaps[:,j].min()),int(gaps[:,j].max())],
            "independent_gap_correct_bounds":controls[0]["independent_gap_correct_bounds"],"exact_common_priority":exact,
            "minimum_priority_index":int(gaps[:,j].argmin()),"maximum_priority_index":int(gaps[:,j].argmax()),
            "min_example":controls[int(gaps[:,j].argmin())],"max_example":controls[int(gaps[:,j].argmax())]})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"cases":results,
            "scope":"fixed predictions; observed shared priority sensitivity, not confidence interval"}

if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
