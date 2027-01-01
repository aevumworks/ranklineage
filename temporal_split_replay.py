"""Actual sklearn row-gap splits versus independent strict time/label audit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
import sklearn
from sklearn.model_selection import TimeSeriesSplit

ROOT=Path(__file__).resolve().parent
N=36
SCENARIOS={
    "uniform_immediate":([i for i in range(N)],[0]*N,0),
    "uniform_delayed":([i for i in range(N)],[3]*N,2),
    "duplicate_times":([i//3 for i in range(N)],[1]*N,1),
    "irregular_bursts":([i//6*30+i%6 for i in range(N)],[5]*N,4),
    "variable_horizons":([i*2+(i//8)*10 for i in range(N)],[1+i%7 for i in range(N)],5),
}


def encoded(data):return json.dumps(data,sort_keys=True,separators=(",",":")).encode()


def replay():
    rows=[]
    with tempfile.TemporaryDirectory(prefix="temporal-split-demo-") as td:
        d=Path(td);a=d/"approved.json";f=d/"folds.json"
        for case,(times,horizon,gap) in SCENARIOS.items():
            approved={"schema":"temporal-split-v1","minimum_gap_ticks":gap,"rows":[
                {"id":str(i),"prediction_tick":times[i],"label_available_tick":times[i]+horizon[i]} for i in range(N)]}
            raw=encoded(approved);a.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            for row_gap in (0,1,3,5):
                splits=list(TimeSeriesSplit(n_splits=3,test_size=6,gap=row_gap).split(np.arange(N)))
                for mode in ("native","purged_control"):
                    roster=[];wants=[];spans=[];excluded=[]
                    for i,(train,test) in enumerate(splits):
                        safe=[int(j) for j in train if all(times[j]+horizon[j]<times[k]-gap for k in test)]
                        chosen=[int(j) for j in train] if mode=="native" else safe
                        assert chosen
                        want=sum(any(times[j]+horizon[j]>=times[k]-gap for k in test) for j in chosen)
                        wants.append(want)
                        spans.append(int(times[test[-1]]-times[test[0]]))
                        excluded.append(len(train)-len(chosen))
                        roster.append({"id":str(i),"train":[str(j) for j in chosen],"test":[str(k) for k in test]})
                    supplied=encoded({"schema":"temporal-folds-v1","folds":roster});f.write_bytes(supplied)
                    q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"temporal_split_receipt.py"),str(a),str(f),"--require-approved-sha256",pin],capture_output=True,timeout=20)
                    receipt=json.loads(q.stdout)
                    assert q.returncode==int(any(wants))
                    assert [r["late_label_rows"] for r in receipt["folds"]]==wants
                    assert a.read_bytes()==raw and f.read_bytes()==supplied
                    rows.append({"case":case,"row_gap":row_gap,"mode":mode,"late_label_rows":wants,
                                 "test_spans_ticks":spans,"excluded_training_rows":excluded,"receipt_exit":q.returncode})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"native_split_calls":20,"native_folds":60,
            "cli_calls":len(rows),"records":rows}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
