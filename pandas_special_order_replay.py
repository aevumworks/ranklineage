"""Compare native pandas ordering against a literal independently defined category policy."""
import itertools,json
import pandas as pd
import numpy as np
from special_order_receipt import select,review
VALUES=(None,"-inf",0,1,"+inf")
def native(x):
    return float("nan") if x is None else float("-inf") if x=="-inf" else float("inf") if x=="+inf" else float(x)

def replay():
    counts={};examples=[]
    for values in itertools.product(VALUES,repeat=3):
        for secondary in ((1,1,1),(2,None,"-inf"),("+inf",1,None)):
            source=[{"id":str(i),"scores":[a,b]} for i,(a,b) in enumerate(zip(values,secondary))]
            frame=pd.DataFrame({"id":[r["id"] for r in source],"a":[native(v) for v in values],"b":[native(v) for v in secondary]})
            for directions in itertools.product(("asc","desc"),repeat=2):
                for nulls in ("first","last"):
                    plan={"order":list(directions),"nulls":[nulls]*2,"k":3,"rows":source}
                    expected=select(plan)
                    got=frame.sort_values(["a","b"],ascending=[d=="asc" for d in directions],na_position=nulls)["id"].tolist()
                    r=review(plan,got);key="/".join((*directions,nulls))
                    item=counts.setdefault(key,{"checked":0,"wrong":0,"explicit_category_wrong":0});item["checked"]+=1;item["wrong"]+=not r["matched"]
                    # The candidate sorts explicit numeric category/value pairs, not NaN sentinels.
                    projected={"id":frame["id"].tolist(),"ordinal":list(range(len(source)))}
                    columns=[]
                    for idx,direction in enumerate(directions):
                        raw=frame[("a","b")[idx]].to_numpy()
                        missing=np.isnan(raw)
                        column=f"k{idx}_missing";columns.append(column)
                        projected[column]=~missing if nulls=="first" else missing
                        column=f"k{idx}_number";columns.append(column)
                        projected[column]=np.where(missing,0,raw if direction=="asc" else -raw)
                    corrected=pd.DataFrame(projected).sort_values(columns+["ordinal"])["id"].tolist()
                    item["explicit_category_wrong"]+=corrected!=expected
                    if corrected!=expected:raise ValueError("candidate mismatch")
                    if not r["matched"] and len(examples)<6:examples.append({"plan":plan,"actual":got,"expected":expected})
    return {"pandas":pd.__version__,"counts":counts,"examples":examples}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
