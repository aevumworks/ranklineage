"""Local performance comparison, exact pair counts versus existing enumeration."""
from fractions import Fraction
import json
import random
import statistics
import time
import tracemalloc

from rankdiff import compare_order,compare_order_counts


def summary(r):
    return {"eligible_pairs":r["eligible_pairs"],"reversal_count":len(r["reversals"]),
            "ties_formed_count":len(r["ties_formed"]),"ties_broken_count":len(r["ties_broken"])}


def replay():
    rng=random.Random(267)
    rows=[]
    for n in (400,1000):
        a={i:Fraction(rng.randrange(100),3) for i in range(n)}
        b={i:Fraction(rng.randrange(100),7) for i in range(n)}
        measures={}
        expected=summary(compare_order(a,b))
        for name,fn in (("enumerate",lambda:summary(compare_order(a,b))),("counts",lambda:compare_order_counts(a,b))):
            durations=[]
            for i in range(3):
                start=time.perf_counter();r=fn();durations.append(time.perf_counter()-start)
                assert r==expected
            tracemalloc.start();r=fn();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            assert r==expected
            measures[name]={"median_seconds":round(statistics.median(durations),6),"peak_traced_bytes":peak}
        rows.append({"models":n,"counts":expected,"measurements":measures})
    return rows


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
