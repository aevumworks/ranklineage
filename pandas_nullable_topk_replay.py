"""Native pandas selection replay; independent exact integer roster policy."""
from collections import Counter
from itertools import product
import json
import pandas as pd
from nullable_topk_receipt import select,review

def run():
    counts=Counter()
    for first,secondary,k,direction in product(product((None,0,1),repeat=4),((3,1,0,2),(0,2,3,1)),(1,2,3),("asc","desc")):
        ids=[f"row-{i}" for i in range(4)]
        plan={"order":[direction,direction],"k":k,
              "rows":[{"id":i,"scores":[a,b]} for i,a,b in zip(ids,first,secondary)]}
        frame=pd.DataFrame({"a":pd.array(first,dtype="float64"),"b":secondary},index=ids)
        expected=select(plan)
        sort=list(frame.sort_values(["a","b"],ascending=direction=="asc",na_position="last").head(k).index)
        if sort!=expected:raise RuntimeError("oracle differs from full sort")
        method="nsmallest" if direction=="asc" else "nlargest"
        out=list(getattr(frame,method)(k,["a","b"]).index)
        result=review(plan,out)
        counts["cases"]+=1
        counts["full_sort_matches"]+=1
        counts["exact_matches"]+=result["matched"]
        counts["incorrect_cardinality"]+=len(out)!=k
        counts["excess_rows"]+=len(out)>k
        counts["right_count_wrong_order_or_membership"]+=len(out)==k and not result["matched"]
    print(json.dumps({"pandas":pd.__version__,"counts":dict(counts)},indent=2,sort_keys=True))

if __name__=="__main__":run()
