"""Actual fixed Digits KNN outputs: class ordering is independent of scores."""
from fractions import Fraction
import hashlib
import json

from class_probability_receipt import compare


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import log_loss
    x,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    labels=list(range(10))
    models=[]
    for k in (3,9):
        model=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[train],y[train])
        assert model.classes_.tolist()==labels
        scores=model.predict_proba(x[test]);votes=np.rint(scores*k).astype(int)
        assert np.array_equal(votes/k,scores)
        def artifact(order):
            return {"classes":[str(c) for c in order],
                    "rows":[{"id":str(int(i)),"probabilities":[str(Fraction(int(v[c]),k)) for c in order]}
                            for i,v in zip(test,votes)]}
        normal=artifact(labels);reversed_columns=artifact(labels[::-1])
        incorrect={"classes":normal["classes"],"rows":reversed_columns["rows"]}
        right=compare(normal,reversed_columns);wrong=compare(normal,incorrect)
        assert right["matches"] and not right["same_class_order"] and not wrong["matches"]
        models.append({"k":k,"normal_loss":float(log_loss(y[test],scores,labels=labels)),
                       "reversed_array_loss":float(log_loss(y[test],scores[:,::-1],labels=labels)),
                       "reordered_label_receipt":right,"wrong_identity_receipt":wrong,
                       "row_sums_preserved":bool(np.allclose(scores.sum(axis=1),1))})
    cases=[]
    for rev_a,rev_b in ((False,False),(True,False),(False,True),(True,True)):
        losses=[m["reversed_array_loss"] if rev else m["normal_loss"]
                for m,rev in zip(models,(rev_a,rev_b))]
        cases.append({"a_reversed":rev_a,"b_reversed":rev_b,"losses":losses,
                      "lower_loss":"a" if losses[0]<losses[1] else "b" if losses[1]<losses[0] else "tie"})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"rows":len(test),
            "test_index_sha256":hashlib.sha256(json.dumps(test.tolist(),separators=(",",":")).encode()).hexdigest(),
            "models":models,"cases":cases}


if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
