"""Invented fixed roster benchmark: compare single-window and batch counts."""
import json
import time
from citation_horizon_batch import expected
from test_citation_horizon_batch import observations


def replay():
    times={"f":2020,"p":2018,"q":2019}
    edges=[["f","p"],["f","q"]]
    for i in range(5000):
        node=f"n{i}"
        times[node]=2019+i%512
        if i%3!=0:edges.append([node,"f"])
        if i%3!=1:edges.append([node,"p" if i%2 else "q"])
    queries=[{"id":f"h{i}","cutoff":2020+i//2,"include_same_time":bool(i%2)}
             for i in range(512)]
    plan={"times":times,"edges":edges,"focal":"f","queries":queries}
    start=time.perf_counter();old=observations(plan);single=time.perf_counter()-start
    start=time.perf_counter();new=expected(plan);batch=time.perf_counter()-start
    assert old==new
    return {"nodes":len(times),"edges":len(edges),"queries":len(queries),
            "equal":True,"single_seconds":single,"batch_seconds":batch}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True))
