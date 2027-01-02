"""Local reproducible comparison of pairwise recomputation vs rank reuse."""
from decimal import Decimal
from itertools import product
from statistics import median
import hashlib
import json
import random
import time
from spearman_matrix_receipt import exact_matrix
from spearman_rank_receipt import terms

def benchmark(n=6000,count=20):
    rng=random.Random(63521)
    values=[{"name":f"c{i}","values":[2**60+rng.randrange(n) if i%2==0 else Decimal(rng.randrange(n))/8 for _ in range(n)]} for i in range(count)]
    def old():
        result=[[0]*count for _ in values]
        for i in range(count):
            for j in range(i,count):
                result[i][j]=result[j][i]=terms(values[i]["values"],values[j]["values"])[0]
        return result
    result=[]
    timings={"pairwise":[],"rank_once":[]}
    for _ in range(3):
        start=time.perf_counter();a=old();timings["pairwise"].append(time.perf_counter()-start)
        start=time.perf_counter();b=exact_matrix(values)[1];timings["rank_once"].append(time.perf_counter()-start)
        assert a==b
        result.append(hashlib.sha256(json.dumps(b,separators=(",",":")).encode()).hexdigest())
    assert len(set(result))==1
    med={k:median(v) for k,v in timings.items()}
    return dict(rows=n,columns=count,pairs=count*(count+1)//2,sha256=result[0],times_seconds=timings,median_seconds=med,speedup=med["pairwise"]/med["rank_once"])
if __name__=="__main__":print(json.dumps(benchmark(),indent=2))
