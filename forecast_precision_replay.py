"""Compare native CSV parsing with decimal-order preflight on synthetic quantiles."""
import pandas as pd
from decimal import Decimal
from io import StringIO
from forecast_roster_receipt import review
import hashlib, json
HEADER=("question_id","q05","q10","q25","q50","q75","q90","q95")
from collections import Counter

def replay():
    rows=[]; plan={}
    for exponent in [0,1,6,12,15,16,17,20,25,30,100,200,300]:
        b=10**exponent
        for delta in [1,2,3,4,8,16,32,64]:
            for reverse in [False,True]:
                a,c=(b+delta,b) if reverse else (b,b+delta)
                k=f"{exponent}/{delta}/{int(reverse)}"
                vals=[str(min(a,c)-1)]*4+[str(a),str(c),str(max(a,c)+1)]
                rows.append((k,vals,reverse)); plan[k]="study"
    data=",".join(HEADER)+"\n"+"\n".join(k+","+",".join(v) for k,v,_ in rows)+"\n"
    plan_raw=json.dumps({"id_column":HEADER[0],"quantile_columns":list(HEADER[1:]),"questions":plan},sort_keys=True).encode()
    # Check full roster count and then each singleton independently because the
    # general receipt bounds its printed diagnostics to 32 rows.
    full=review(plan_raw,data.encode(),hashlib.sha256(plan_raw).hexdigest())
    assert full["invalid_row_count"]==104
    exact=set()
    for k,vals,_ in rows:
        p=json.dumps({"id_column":HEADER[0],"quantile_columns":list(HEADER[1:]),"questions":{k:plan[k]}}).encode()
        result=review(p,(",".join(HEADER)+"\n"+k+","+",".join(vals)+"\n").encode(),hashlib.sha256(p).hexdigest())
        if not result["matched"]:exact.add(k)
    expected={k for k,v,rev in rows if rev}; assert exact==expected
    d={q:"float64" for q in HEADER[1:]}
    matrix={}
    for name,options in (("float64",{"dtype":d}),("roundtrip_float64",{"dtype":d,"float_precision":"round_trip"}),("decimal",{"dtype":str})):
        invalid=set(); captures={}
        got=pd.read_csv(StringIO(data),**options)
        for record in got.itertuples(index=False,name=None):
            k,*vals=record
            if name=="decimal": vals=list(map(Decimal,vals))
            elif any(isinstance(x,str) for x in vals): vals=list(map(float,vals))
            if any(a>b for a,b in zip(vals,vals[1:])):
                invalid.add(k)
                if k not in expected: captures[k]=[str(x) for x in vals]
        matrix[name]={"false_accept":len(expected-invalid),"false_reject":len(invalid-expected),"first_false_reject":next(iter(captures.items()),None)}
    return {"version":pd.__version__,"cases":len(rows),"true_invalid":len(expected),"results":matrix}
if __name__=="__main__":
    import json
    print(json.dumps(replay(),indent=2))
