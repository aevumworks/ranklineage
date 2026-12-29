"""Capture a small fictional group-data example from actual PyArrow."""
import json
import pyarrow as pa
import pyarrow.compute as pc
from group_min_count_receipt import AGG

def capture():
    rows=[["north",3],["south",9],["east",None],["north",None],["north",-2],["south",None],["north",4]]
    plan={"rows":rows,"min_count":2,"skip_nulls":True}
    options=pc.ScalarAggregateOptions(skip_nulls=True,min_count=2)
    table=pa.table({"group":pa.array([r[0] for r in rows],type=pa.string()),"v":pa.array([r[1] for r in rows],type=pa.int64())})
    native=table.group_by("group",use_threads=False).aggregate([("v","count",pc.CountOptions(mode="only_valid"))]+[("v",f,options) for f in AGG]).to_pylist()
    native=[{"group":row["group"],**{f:row["v_"+f] for f in ("count",*AGG)}} for row in native]
    scalar=[]
    for k in sorted({r[0] for r in rows}):
        v=pa.array([r[1] for r in rows if r[0]==k],type=pa.int64())
        scalar.append({"group":k,"count":pc.count(v,mode="only_valid").as_py(),
                       **{f:getattr(pc,f)(v,options=options).as_py() for f in AGG}})
    return {"approved":plan,"native_grouped":sorted(native,key=lambda r:r["group"]),"native_scalar":scalar}

if __name__=="__main__":print(json.dumps(capture(),sort_keys=True,indent=2))
