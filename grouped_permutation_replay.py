"""Instrument actual local sklearn shuffle inputs/outputs without changing them."""
import json
import warnings
from unittest.mock import patch
from grouped_permutation_receipt import audit,p_value

def replay():
    import numpy as np,scipy,sklearn
    from sklearn import config_context
    from sklearn.model_selection import GroupKFold,permutation_test_score
    from sklearn.model_selection import _validation
    from sklearn.tree import DecisionTreeClassifier
    rows=[]
    for case in ("constant","mixed"):
        groups=np.repeat(np.arange(4),3)
        labels=groups%2 if case=="constant" else np.array([0,1,0,1,0,1,0,1,1,1,0,0])
        X=labels.reshape(-1,1)
        for seed in range(4):
            for route in (False,True):
                capture=[];group_seen=[]
                original=_validation._shuffle
                def tap(y,g,rng):
                    out=original(y,g,rng)
                    capture.append(np.asarray(out).tolist())
                    group_seen.append(g is not None)
                    return out
                with config_context(enable_metadata_routing=route),patch.object(_validation,"_shuffle",tap),warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    kwargs={"params":{"groups":groups}} if route else {"groups":groups}
                    score,null,p=permutation_test_score(DecisionTreeClassifier(random_state=0),X,labels,cv=GroupKFold(4),
                        n_permutations=19,n_jobs=1,random_state=seed,**kwargs)
                rec=audit(groups.tolist(),labels.tolist(),capture)
                p_exact=p_value(str(float(score)),[str(float(s)) for s in null])
                assert abs(float(p_exact)-float(p))<1e-12 and len(capture)==19
                rows.append({"case":case,"seed":seed,"routing":route,"groups":groups.tolist(),"labels":labels.tolist(),
                    "shuffles":capture,"group_argument_present":group_seen,"observed":str(float(score)),
                    "null_scores":[str(float(s)) for s in null],"p_value":str(p_exact),"invalid":rec["invalid_permutations"]})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"scipy":scipy.__version__,"cases":rows}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
