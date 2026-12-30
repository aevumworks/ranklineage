"""Compare shared exact integer moments with explicit centered fractions."""
import hashlib
import json
import statistics
import time
from fractions import Fraction
from unittest.mock import patch
import r2_roster_receipt as r


def centered(truth, columns):
    result={}
    for col in sorted(columns):
        values=[row[col] for row in truth.values()]
        mean=Fraction(sum(values),len(values))
        result[col]=sum((v-mean)**2 for v in values)
    return result


def benchmark():
    cols=[f"x{i}" for i in range(8)]
    truth=[dict(id=f"row{i}",values={
        c:(10**8 if j%3==0 else -10**8)+(i%(j+2) if j else 0)
        for j,c in enumerate(cols)}) for i in range(2048)]
    models=[f"m{k}" for k in range(4)]
    plan=dict(columns=cols,truth=truth,models=models,policy="uniform_finite")
    obs=[dict(model=m,rows=[dict(id=row["id"],values={
        c:v+((i+j+k)%5)-2 for j,(c,v) in enumerate(row["values"].items())})
        for i,row in enumerate(truth)]) for k,m in enumerate(models)]
    times={"centered_shared":[],"integer_shared":[]}
    digests=set()
    for _ in range(3):
        for label,method in [("centered_shared",centered),("integer_shared",r.truth_moments)]:
            start=time.perf_counter()
            with patch.object(r,"truth_moments",method):
                result=r.analyze(plan,obs)
            times[label].append(time.perf_counter()-start)
            digests.add(hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest())
    if len(digests)!=1:raise RuntimeError("report mismatch")
    return dict(rows=2048,columns=8,models=4,report_sha256=digests.pop(),
                median_seconds={k:statistics.median(v) for k,v in times.items()},
                median_speedup=statistics.median(times["centered_shared"])/statistics.median(times["integer_shared"]))


if __name__=="__main__":print(json.dumps(benchmark(),sort_keys=True,indent=2))
