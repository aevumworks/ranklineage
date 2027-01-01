import concurrent.futures,hashlib,json,math,statistics
import numpy as np
from resample_block_receipt import review
# Invented skewed dataset, fixed integer arithmetic on raw sample sums.
N=80; DRAWS=512; WORKERS=4
DATA=np.arange(N,dtype=np.int64)**2
def worker(args):
    seed,mode,index=args
    ss=np.random.SeedSequence(seed)
    rng=np.random.default_rng(ss if mode=="repeated" else ss.spawn(WORKERS)[index])
    samples=rng.integers(0,N,(DRAWS,N),dtype=np.int64)
    digest=hashlib.sha256(samples.astype("<i8",copy=False).tobytes()).hexdigest()
    sums=DATA[samples].sum(axis=1,dtype=np.int64)
    return digest,int(sums.sum()),len(sums)
def main():
    records=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=WORKERS) as pool:
        for seed in range(40):
            for mode in ("repeated","spawned"):
                rows=list(pool.map(worker,[(seed,mode,i) for i in range(WORKERS)]))
                unique=len({r[0] for r in rows})
                assert unique==(1 if mode=="repeated" else WORKERS)
                total=sum(r[1] for r in rows)
                records.append({"seed":seed,"mode":mode,"reported_draws":DRAWS*WORKERS,"unique_stream_blocks":unique,"total":total,"digests":[r[0] for r in rows]})
    context=hashlib.sha256(json.dumps({"data":DATA.tolist(),"shape":[DRAWS,N],"encoding":"little-endian-int64","operation":"bootstrap-with-replacement"},sort_keys=True).encode()).hexdigest()
    plan={"worker_ids":[str(i) for i in range(WORKERS)],"draws_per_worker":DRAWS,"context_sha256":context}
    for row in records:
        evidence=[{"worker_id":str(i),"draws":DRAWS,"context_sha256":context,"sha256":d} for i,d in enumerate(row["digests"])]
        checked=review(plan,evidence)
        assert checked["complete"] and checked["all_declared_blocks_distinct"]==(row["mode"]=="spawned")
    result={"numpy":np.__version__,"dataset_size":N,"workers":WORKERS,"draws_per_worker":DRAWS,"records":records}
    for mode in ("repeated","spawned"):
        estimates=[r["total"]/(DRAWS*WORKERS*N) for r in records if r["mode"]==mode]
        reference=float(DATA.mean())
        result[mode+"_rmse"]=round(math.sqrt(statistics.mean((x-reference)**2 for x in estimates)),6)
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
