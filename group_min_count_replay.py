"""Offline native PyArrow grouped min_count vs independent integral oracle."""
import json
import pyarrow as pa
import pyarrow.compute as pc
from group_min_count_receipt import AGG,expected,review,sha

def encode(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

def run():
    keys=["a","b","c","a","d","b","a","d","c","d","e","e"]
    values=[3,4,None,None,-4,None,1,2,None,9,None,0]
    reports=[]
    for cuts in ([0,len(keys)],[0,2,5,9,len(keys)]):
        k=pa.chunked_array([pa.array(keys[a:b],type=pa.string()) for a,b in zip(cuts,cuts[1:])])
        v=pa.chunked_array([pa.array(values[a:b],type=pa.int64()) for a,b in zip(cuts,cuts[1:])])
        table=pa.table({"group":k,"v":v})
        for limit in (0,1,2,3,4):
            plan={"rows":[list(row) for row in zip(keys,values)],"min_count":limit,"skip_nulls":True}
            approved=encode(plan);wanted=expected(plan)
            options=pc.ScalarAggregateOptions(skip_nulls=True,min_count=limit)
            native=table.group_by("group",use_threads=False).aggregate(
                [("v","count",pc.CountOptions(mode="only_valid"))]+[("v",f,options) for f in AGG]).to_pylist()
            native=[{"group":row["group"],**{field:row["v_"+field] for field in ("count",*AGG)}} for row in native]
            result=review(approved,encode(native),sha(approved))
            # Independent scalar/native route on the literal group selection.
            scalar=[]
            for group,fields in wanted.items():
                selected=pa.array([x for k,x in plan["rows"] if k==group],type=pa.int64())
                vals={field:getattr(pc,field)(selected,options=options).as_py() for field in AGG}
                scalar.append({"group":group,"count":pc.count(selected,mode="only_valid").as_py(),**vals})
            sr=review(approved,encode(scalar),sha(approved))
            # A narrowly scoped mask, using independent input counts rather than reported counts.
            masked=[]
            for row in native:
                corrected=dict(row)
                if wanted[row["group"]]["count"]<limit:
                    corrected.update({field:None for field in ("min","max","first","last")})
                    corrected["min_max"]={"min":None,"max":None}
                    corrected["first_last"]={"first":None,"last":None}
                masked.append(corrected)
            mr=review(approved,encode(masked),sha(approved))
            if not sr["matched"] or not mr["matched"]:raise ValueError("scalar or masked control mismatch")
            reports.append({"chunks":len(cuts)-1,"min_count":limit,"groups":len(wanted),
                            "native_mismatches":result["different_fields"],"scalar_matched":sr["matched"],
                            "independent_mask_matched":mr["matched"]})
    return {"pyarrow":pa.__version__,"scenarios":len(reports),"group_field_comparisons":len(reports)*len(set(keys))*7,"rows":reports}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
