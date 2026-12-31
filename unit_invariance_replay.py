import argparse,itertools,json,hashlib
from unit_invariance_receipt import compare
import numpy as np
import sklearn
from sklearn.linear_model import LinearRegression
def run(capture=False):
    cases=[];captured=[]
    # Integer orthogonal columns and novel holdout rows. Independent exact
    # targets calculated from the unscaled row definitions.
    training=np.array([[-1,-1],[-1,1],[1,-1],[1,1]]*2,dtype=np.float64)
    hold=np.array([[-2,3],[3,-2],[0,4],[4,0]],dtype=np.float64)
    for intercept,axis,exponent,mode in itertools.product((False,True),(0,1),(0,4,5,6,7,8,10),("default","low_tol","explicit_units")):
        offset=10 if intercept else 0
        train_y=np.array([2*int(a)+3*int(b)+offset for a,b in training])
        truth=np.array([2*int(a)+3*int(b)+offset for a,b in hold])
        factors=np.ones(2);factors[axis]=10.0**exponent
        x=training*factors;h=hold*factors
        if mode=="explicit_units":x=x/factors;h=h/factors
        kwargs={"fit_intercept":intercept}
        if mode=="low_tol":kwargs["tol"]=1e-15
        model=LinearRegression(**kwargs).fit(x,train_y)
        pred=model.predict(h)
        max_error=float(np.max(np.abs(pred-truth)))
        def rows(values):return [{"id":str(i),"prediction_hex":float(v).hex()} for i,v in enumerate(values)]
        plan=json.dumps({"expected_rank":2,"absolute_tolerance_hex":(1e-7).hex(),"predictions":rows(truth)},sort_keys=True).encode()
        observed=json.dumps({"rank":int(model.rank_),"predictions":rows(pred)},sort_keys=True).encode()
        checked=compare(plan,observed,hashlib.sha256(plan).hexdigest())
        assert checked["matched"]==bool(model.rank_==2 and max_error<=1e-7)
        if intercept and (axis,exponent,mode) in ((0,0,"default"),(0,7,"default"),(1,7,"default"),(0,7,"low_tol"),(1,7,"explicit_units")):
            captured.append({"case":f"axis{axis}_{exponent}_{mode}","plan":json.loads(plan),"observed":json.loads(observed)})
        cases.append({"intercept":intercept,"scale_axis":axis,"scale_exponent":exponent,"mode":mode,
                      "rank":int(model.rank_),"max_holdout_error":round(max_error,8),"matched":checked["matched"],"changed_ids":checked["changed_ids"],
                      "predictions":[round(float(v),8) for v in pred],"truth":truth.tolist()})
    # Separate collinear design; no coefficient uniqueness claim.
    rank_one=np.array([[-2,-4],[-1,-2],[1,2],[2,4]],dtype=np.float64)
    col=[]
    for mode in ("default","low_tol","explicit_units"):
        y=rank_one[:,0]*5
        factors=np.array([1e8,1.]);x=rank_one*factors
        if mode=="explicit_units":x=x/factors
        kwargs={"fit_intercept":False}
        if mode=="low_tol":kwargs["tol"]=1e-15
        m=LinearRegression(**kwargs).fit(x,y)
        col.append({"mode":mode,"rank":int(m.rank_),"max_error":round(float(np.max(abs(m.predict(x)-y))),8)})
    if capture:return {"sklearn":sklearn.__version__,"numpy":np.__version__,"cases":captured}
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"cases":cases,"rank_one_controls":col}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--capture",action="store_true");a=p.parse_args()
    print(json.dumps(run(capture=a.capture),sort_keys=True))
