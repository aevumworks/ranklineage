"""Real pandas CSV handoff to native SciPy and exact staged matrix."""
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import warnings
import numpy as np
import pandas as pd
import scipy
from scipy.stats import spearmanr
from spearman_csv_stage import sha

SCRIPT=Path(__file__).resolve().with_name("spearman_csv_stage.py")

def replay():
    rows=[]
    for base,n in itertools.product((2**52,2**53,2**60),(8,64)):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);source=p/"measurements.csv";plan=p/"approved.json";native=p/"native.json";delivered=p/"delivered.json"
            idx=np.arange(n,dtype=np.int64)
            ids=[f"{i:04d},记录" for i in range(n)]
            names=["metric-a","metric-b","counter","counter-tied"]
            df=pd.DataFrame({"row_id":ids,names[0]:(idx%7)/2,names[1]:(idx[::-1]%11)/4,
                             names[2]:base+idx,names[3]:base+np.roll(idx,1)//2})
            df.to_csv(source,index=False,lineterminator="\n")
            raw=source.read_bytes()
            approval=dict(source_sha256=sha(raw),row_id="row_id",rows=ids,columns=names)
            plan.write_text(json.dumps(approval,ensure_ascii=False)+"\n",encoding="utf-8")
            pin=sha(plan.read_bytes())
            readback=pd.read_csv(source,dtype={"row_id":str})
            assert readback["row_id"].tolist()==ids
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                matrix=spearmanr(readback[names].to_numpy(),axis=0).statistic
            observed=[[None if math.isnan(float(v)) else float(v) for v in row] for row in matrix]
            native.write_text(json.dumps(dict(source_sha256=sha(raw),plan_sha256=pin,row_count=n,labels=names,observed=observed),allow_nan=False),encoding="utf-8")
            def call(mode,file):
                proc=subprocess.run([sys.executable,"-S",str(SCRIPT),mode,str(source),str(plan),str(file),"--plan-sha256",pin],capture_output=True,timeout=15)
                return proc.returncode,json.loads(proc.stdout)
            bad,receipt=call("review",native)
            good,checked=call("stage",delivered)
            replayed,again=call("review",delivered)
            assert good==replayed==0 and checked==again and source.read_bytes()==raw
            rows.append(dict(base=base,n=n,source_sha256=sha(raw),raw_code=bad,
                             raw_mismatches=receipt["mismatched"],stage_code=good,review_code=replayed,gram=again["gram"]))
    return dict(pandas=pd.__version__,scipy=scipy.__version__,numpy=np.__version__,cases=rows)
if __name__=="__main__":print(json.dumps(replay(),indent=2))
