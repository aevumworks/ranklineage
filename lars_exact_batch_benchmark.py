"""Local file benchmark: one approved exact design reused within a batch."""
import hashlib
import json
from pathlib import Path
import statistics
import tempfile
import time
import numpy as np
from sklearn.linear_model import Lars, LinearRegression
from lars_endpoint_file_review import review,review_exact_batch

def main():
    rng=np.random.default_rng(13)
    X=rng.normal(size=(30,8))*np.linspace(.5,2,8)
    y=rng.normal(size=30)
    # Use actual two native model outputs, plus independent perturbation
    # control. Repeated files model repeated delivery, not independent fits.
    X=X+np.linspace(-.7,.7,8)
    p=LinearRegression().fit(X,y).predict(X)
    q=Lars().fit(X,y).predict(X)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);src=root/"plan.json"
        src.write_bytes(json.dumps({"fit_intercept":True,"tolerance":1e-8,"rows":[
            {"id":str(i),"features":v.tolist(),"target":float(t)} for i,(v,t) in enumerate(zip(X,y))]}).encode())
        pin=hashlib.sha256(src.read_bytes()).hexdigest()
        paths=[]
        for i in range(48):
            values=p if i%2==0 else q
            dst=root/f"{i}.json";dst.write_bytes(json.dumps([{"id":str(j),"prediction":float(v)}
                for j,v in enumerate(values)]).encode());paths.append(dst)
        hashes=[hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
        times={"single":[],"batch":[]}
        for _ in range(3):
            start=time.perf_counter();single=[review(src,x,pin,engine="exact") for x in paths];times["single"].append(time.perf_counter()-start)
            start=time.perf_counter();batch=review_exact_batch(src,paths,pin);times["batch"].append(time.perf_counter()-start)
            assert batch["results"]==single
            assert hashlib.sha256(src.read_bytes()).hexdigest()==pin and hashes==[hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
        counts={k:sum(r["status"]==k for r in single) for k in ("match","different","unavailable")}
        print(json.dumps({"files":len(paths),"native_fits":2,"rounds":3,"verdicts":counts,
              "single_median_s":statistics.median(times["single"]),"batch_median_s":statistics.median(times["batch"]),
              "receipts_identical":True,"inputs_unchanged":True},sort_keys=True))

if __name__=="__main__":main()
