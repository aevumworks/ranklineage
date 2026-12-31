"""Native full-path predictions delivered as files and audited independently."""
import hashlib
import json
from pathlib import Path
import tempfile
import warnings

import sklearn
from sklearn.linear_model import Lars, LinearRegression

from lars_endpoint_replay import fixtures,check,TOL
from lars_endpoint_file_review import review

def main():
    counts={"match":0,"different":0,"unavailable":0}
    exact_counts=counts.copy()
    with tempfile.TemporaryDirectory() as temp:
        plan=Path(temp)/"批准 设计.json"
        observed=Path(temp)/"实际 预测.json"
        for seed,scaled,intercept,X,y,A in fixtures():
            data={"fit_intercept":intercept,"tolerance":TOL,"rows":[
                {"id":str(i),"features":v.tolist(),"target":float(t)}
                for i,(v,t) in enumerate(zip(X,y))]}
            plan.write_bytes(json.dumps(data).encode("utf-8"))
            pin=hashlib.sha256(plan.read_bytes()).hexdigest()
            for model in (Lars(fit_intercept=intercept),LinearRegression(fit_intercept=intercept)):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    pred=model.fit(X,y).predict(X)
                observed.write_bytes(json.dumps([{"id":str(i),"prediction":float(v)}
                                                for i,v in enumerate(pred)]).encode("utf-8"))
                before=observed.read_bytes()
                r=review(plan,observed,pin)
                assert r["status"]==("match" if check(A,y,pred)["accepted"] else "different")
                assert hashlib.sha256(plan.read_bytes()).hexdigest()==pin and observed.read_bytes()==before
                counts[r["status"]]+=1
                exact=review(plan,observed,pin,engine="exact")
                assert exact["status"]==r["status"]
                assert hashlib.sha256(plan.read_bytes()).hexdigest()==pin and observed.read_bytes()==before
                exact_counts[exact["status"]]+=1
    assert counts=={"match":190,"different":2,"unavailable":0}
    assert exact_counts==counts
    print(json.dumps({"sklearn":sklearn.__version__,**counts,"exact":exact_counts},sort_keys=True))

if __name__=="__main__":
    main()
