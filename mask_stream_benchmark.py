"""Compare validated streaming, list materialization and dense mask scoring.

Measurements are optional; CI asserts identical contingency counts only.
"""
import argparse
import json
import platform
import statistics
import time
import tracemalloc

import numpy as np
from binary_mask_score import score
from strict_binary_rle import intervals,iter_intervals


def rle(starts,length):
    return " ".join(f"{start+1} {length}" for start in starts)


def dense(y,p,h,w):
    def raster(text):
        data=np.zeros(h*w,dtype=bool)
        for lo,hi in iter_intervals(text,h,w):data[lo:hi]=True
        return data
    a,b=raster(y),raster(p)
    tp=int(np.count_nonzero(a&b));ta=int(np.count_nonzero(a));pa=int(np.count_nonzero(b))
    union=ta+pa-tp
    return {"tp":tp,"fp":pa-tp,"fn":ta-tp,"tn":h*w-union,"union":union,
            "score_tenths":10 if not union else sum(20*tp>k*union for k in range(10,20))}


def measure(fn):
    times=[]
    for _ in range(3):
        t=time.perf_counter_ns();fn();times.append(time.perf_counter_ns()-t)
    tracemalloc.start()
    try:
        fn();peak=tracemalloc.get_traced_memory()[1]
    finally:tracemalloc.stop()
    return {"median_elapsed_ns":int(statistics.median(times)),"traced_peak_bytes":peak}


def replay(measurements=False):
    cases=[
        ("sparse_2048",2048,2048,rle(range(0,4_194_304,32768),10),
         rle(range(2,4_194_304,32768),10)),
        ("fragmented_512",512,512,rle(range(0,262144,4),2),
         rle(range(1,262144,4),2)),
        ("empty_2048",2048,2048,"",rle(range(0,4_194_304,32768),10)),
    ]
    result=[]
    for name,h,w,y,p in cases:
        methods={
            "interval_stream":lambda:score(iter_intervals(y,h,w),iter_intervals(p,h,w),h*w),
            "interval_list":lambda:score(intervals(y,h,w),intervals(p,h,w),h*w),
            "dense_numpy":lambda:dense(y,p,h,w)}
        expected=methods["dense_numpy"]()
        if any(fn()!=expected for fn in methods.values()):raise ValueError("score/count disagreement")
        row={"case":name,"pixels":h*w,"rle_text_bytes":len(y.encode())+len(p.encode()),"score":expected}
        if measurements:row["measurements"]={name:measure(fn) for name,fn in methods.items()}
        result.append(row)
    out={"cases":result,"numpy":np.__version__}
    if measurements:out.update({"python":platform.python_version(),"platform":platform.platform(),
      "measurement_scope":"input RLE text already present; median of three untraced local calls; separate tracemalloc peak, not RSS"})
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--measure",action="store_true");a=p.parse_args()
    print(json.dumps(replay(a.measure),sort_keys=True,indent=2))
