"""Independent MILP calibration and actual shared-order witnesses, research only."""
from fractions import Fraction
import json
from quota_tie_receipt import compare


def independent_witnesses(votes,good,quota):
    import numpy as np
    from scipy.optimize import milp,Bounds,LinearConstraint
    from scipy.sparse import lil_matrix
    n=len(votes[0]);lower=np.zeros(2*n);upper=np.ones(2*n)
    ties=[]
    for k,v in enumerate(votes):
        boundary=np.sort(v)[-quota]
        fixed=np.flatnonzero(v>boundary);below=np.flatnonzero(v<boundary)
        lower[k*n+fixed]=1;upper[k*n+below]=0
        ties.append(set(np.flatnonzero(v==boundary).tolist()))
    common=sorted(ties[0]&ties[1])
    objective=np.concatenate((good[0].astype(float),-good[1].astype(float)))
    results=[]
    for a_shorter in (True,False):
        # Independent formulation: binary membership for each case and
        # model, fixed above/below-boundary selections, exact two quotas,
        # and a single nested-prefix orientation on the common ties.
        matrix=lil_matrix((2+len(common),2*n),dtype=float)
        matrix[0,:n]=1;matrix[1,n:]=1
        for j,i in enumerate(common,2):
            matrix[j,i]=1 if a_shorter else -1
            matrix[j,n+i]=-1 if a_shorter else 1
        constraints=LinearConstraint(matrix.tocsc(),[quota,quota]+[-np.inf]*len(common),
                                    [quota,quota]+[0]*len(common))
        for direction in (1,-1):
            solution=milp(direction*objective,integrality=np.ones(2*n),bounds=Bounds(lower,upper),
                          constraints=constraints,options={"time_limit":15,"mip_rel_gap":0.0})
            assert solution.status==0 and solution.x is not None and solution.mip_gap==0
            rounded=np.rint(solution.x).astype(int)
            assert np.allclose(solution.x,rounded,rtol=0,atol=1e-7)
            assert set(rounded.tolist())<={0,1} and np.all(rounded>=lower) and np.all(rounded<=upper)
            sa=set(np.flatnonzero(rounded[:n]).tolist());sb=set(np.flatnonzero(rounded[n:]).tolist())
            assert len(sa)==len(sb)==quota
            ca=sa&set(common);cb=sb&set(common)
            assert ca<=cb if a_shorter else cb<=ca
            # Realize the feasible selection with one common permutation.
            # Only this fictional diagnostic uses correctness to construct
            # extremal witnesses; never output or use them as evaluation policy.
            selected_outside=sorted((sa&(ties[0]-set(common)))|(sb&(ties[1]-set(common))))
            both=sorted(ca&cb);middle=sorted(ca^cb)
            neither=sorted(set(common)-(ca|cb))
            prefix=selected_outside+both+middle+neither
            priority=np.array(prefix+sorted(set(range(n))-set(prefix)),dtype=int)
            assert len(priority)==n and len(set(priority.tolist()))==n
            selected=[]
            for v,want in zip(votes,(sa,sb)):
                ix=priority[np.argsort(-v[priority],kind="stable")][:quota]
                assert set(ix.tolist())==want
                selected.append(ix)
            gap=int(np.count_nonzero(good[0][selected[0]]))-int(np.count_nonzero(good[1][selected[1]]))
            assert abs(solution.fun-direction*gap)<1e-6
            results.append((direction,gap,priority,selected))
    return min(r[1] for r in results if r[0]==1),max(r[1] for r in results if r[0]==-1),results


def replay():
    import numpy as np
    import scipy
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import accuracy_score
    x,y=load_digits(return_X_y=True);reports=[]
    for seed in (11,22,33,44,55):
        tr,te=train_test_split(np.arange(len(y)),test_size=.3,random_state=seed,stratify=y)
        rows=[{"id":str(int(i))} for i in te];votes=[];good=[];pred=[]
        for key,k in (("a",3),("b",9)):
            model=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[tr],y[tr])
            p=model.predict_proba(x[te]);prediction=model.classes_[p.argmax(axis=1)]
            confidence=np.rint(p.max(1)*k).astype(int)
            assert np.array_equal(confidence/k,p.max(axis=1))
            for row,v,correct in zip(rows,confidence,prediction==y[te]):
                row[key+"_confidence"]=str(Fraction(int(v),k));row[key+"_correct"]=bool(correct)
            votes.append(confidence);good.append(prediction==y[te]);pred.append(prediction)
        quota=486
        exact=compare(rows,quota,shared_exact=True)["exact_common_priority"]["gap_correct_bounds"]
        low,high,witnesses=independent_witnesses(votes,good,quota)
        assert [low,high]==exact
        for direction,gap,priority,selected in witnesses:
            receipt=compare(rows,quota,[str(int(te[i])) for i in priority])
            assert receipt["shared_priority"]["a_minus_b_correct"]==gap
            for key,ix,prediction in zip(("a","b"),selected,pred):
                assert abs(float(Fraction(receipt[key]["chosen_accuracy"]))-accuracy_score(y[te][ix],prediction[ix]))<1e-12
        reports.append({"seed":seed,"quota":quota,"dp_bounds":exact,"independent_milp_bounds":[low,high],
                        "native_common_priority_witnesses_verified":len(witnesses)})
    return {"sklearn":sklearn.__version__,"scipy":scipy.__version__,"numpy":np.__version__,
            "rows_per_case":540,"cases":reports,"scope":"controlled public-dataset diagnostic only; no priority IDs emitted"}

if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
