"""Actual two-version Arrow boundaries against a partition-invariant exact reference."""
import json
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
from exact_kurtosis_receipt import review,sha,source_moments,excess

def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

def run():
    rows=[]
    for n in (2_000_000,2**21-2,2**21,2**21+2,2_200_000,2**22):
        x=np.arange(n,dtype=np.float64)
        plans=[{"start":0,"step":1,"count":n}]
        target=excess(source_moments({"segments":plans,"absolute_tolerance":"1e-9"})[0])
        # Same exact multiset, represented as one range or two range segments.
        for layout,array,segments in (
            ("contiguous",pa.array(x),plans),
            ("halves",pa.chunked_array([x[:n//2],x[n//2:]]),
              [{"start":0,"step":1,"count":n//2},{"start":n//2,"step":1,"count":n-n//2}]),
            ("interleaved",pa.chunked_array([x[::2],x[1::2]]),
              [{"start":0,"step":2,"count":n//2},{"start":1,"step":2,"count":n//2}])):
            plan={"segments":segments,"absolute_tolerance":"1e-9"}
            if excess(source_moments(plan)[0])!=target:raise ValueError("partition changed exact oracle")
            raw=enc(plan)
            value=pc.kurtosis(array).as_py()
            r=review(raw,enc({"count":len(array),"value":repr(value)}),sha(raw))
            rows.append({"count":n,"layout":layout,"native":format(value,".12g"),"matched":r["matched"],
                         "outside_population_lower_bound":r["outside_population_lower_bound"],
                         "expected_excess":r["expected_excess"]})
    return {"pyarrow":pa.__version__,"comparisons":len(rows),"failures":sum(not r["matched"] for r in rows),"rows":rows}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
