"""Actual 2^21-row irregular integer CSV, exact streamed moments versus PyArrow."""
import hashlib
import json
from pathlib import Path
import tempfile

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv
from exact_kurtosis_receipt import csv_source_moments,review_moments,sha,excess,ratio

def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

def run():
    n=2**21
    with tempfile.TemporaryDirectory(prefix="fictional-kurtosis-csv-") as folder:
        path=Path(folder)/"readings.csv"
        digest=hashlib.sha256()
        with path.open("xb") as f:
            def emit(raw):
                f.write(raw);digest.update(raw)
            emit(b"id,score\n")
            for i in range(n):
                emit(f"{i},{i%127-63+(1000 if i>=n//2 else 0)}\n".encode("ascii"))
        source_pin=digest.hexdigest()
        plan={"source_sha256":source_pin,"column":"score","null_policy":"reject_empty","absolute_tolerance":"1e-9"}
        approved=enc(plan);pin=sha(approved)
        moments,tol,receipt=csv_source_moments(plan,path)
        if moments[0]!=n or receipt["source_rows"]!=n:raise ValueError("source row count")
        # Independently derive all moments from the repeating 127-value pattern.
        expected=[0]*5
        for start,stop,shift in ((0,n//2,0),(n//2,n,1000)):
            for r in range(127):
                hits=(stop-1-r)//127-(start-1-r)//127
                for p in range(5):expected[p]+=hits*(r-63+shift)**p
        if moments!=tuple(expected):raise ValueError("streamed moments mismatch")
        table=pacsv.read_csv(path,read_options=pacsv.ReadOptions(block_size=1024*1024),
                             convert_options=pacsv.ConvertOptions(column_types={"id":pa.int64(),"score":pa.int64()}))
        if table.num_rows!=n:raise ValueError("native source row count")
        values=table["score"].combine_chunks()
        rows=[]
        for layout,a in (("contiguous",values),("halves",pa.chunked_array([values.slice(0,n//2),values.slice(n//2)])),
                         ("native_csv_chunks",table["score"])):
            val=pc.kurtosis(a).as_py()
            r=review_moments(moments,tol,enc({"count":len(a),"value":repr(val)}),pin)
            rows.append({"layout":layout,"chunks":a.num_chunks if isinstance(a,pa.ChunkedArray) else 1,
                         "native":format(val,".10g"),"matched":r["matched"]})
        with path.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=source_pin:raise ValueError("source changed")
        return {"pyarrow":pa.__version__,"source":receipt,"exact_excess":ratio(excess(moments)),
                "moment_oracle_matched":True,"native":rows}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
