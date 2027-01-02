"""Source-pinned one-predicate NetworkX counterfactual, local graphs only."""
import hashlib
import inspect
import itertools
import json
import networkx as nx
import numpy as np
from lattice_trace_receipt import review

PINS={
    "3.6.1":"cab64424a1b37a72862cc5234c3e78c740995a54226c7105fd4027fb9da049a9",
    "3.7":"bcbc34dd750c93d8c565f895b1ae86114ed71194c3bbdba4ac22299a5d6fdde9",
}
OMEGA="8778cbbbef8d634d0459ddbc586f0d300f77ad14520e6a03a41b0b7c620fa3cb"
OLD="D[ai, bi] + D[ci, di] >= D[ai, ci] + D[bi, di]"
NEW="D[ai, bi] + D[ci, di] >= D[ai, di] + D[ci, bi]"

def local_copy(function,pin,change=None,overrides=None):
    raw=inspect.unwrap(function)
    source=inspect.getsource(raw)
    if hashlib.sha256(source.encode()).hexdigest()!=pin:
        raise ValueError("native function source differs from reviewed pin")
    # Remove decorators only for the isolated clone. Supply an equivalent
    # explicit random-state object at the call site; never mutate the module.
    code=source[source.index("def "+raw.__name__+"("):]
    if change:
        if code.count(change[0])!=1:
            raise ValueError("exactly one reviewed predicate required")
        code=code.replace(*change)
    env=dict(raw.__globals__)
    env.update(overrides or {})
    exec(compile(code,"<isolated-reviewed-function>","exec"),env)
    return env[raw.__name__]

def wrap(fn):
    def call(G,niter=5,D=None,connectivity=True,seed=None):
        return fn(G,niter,D,connectivity,nx.utils.create_py_random_state(seed))
    return call

def replay():
    pin=PINS[nx.__version__]
    native_clone=wrap(local_copy(nx.lattice_reference,pin))
    corrected=wrap(local_copy(nx.lattice_reference,pin,(OLD,NEW)))
    repaired_omega=local_copy(nx.omega,OMEGA,overrides={"lattice_reference":corrected})
    original_omega=local_copy(nx.omega,OMEGA,overrides={"lattice_reference":native_clone})
    class Traced(nx.Graph):
        def __init__(self,*args,**kwargs):
            self.events=[];super().__init__(*args,**kwargs)
        def add_edge(self,u,v,**attrs):
            self.events.append(("add",[str(u),str(v)]));return super().add_edge(u,v,**attrs)
        def remove_edge(self,u,v):
            self.events.append(("remove",[str(u),str(v)]));return super().remove_edge(u,v)
        def copy(self,*args,**kwargs):
            out=super().copy(*args,**kwargs);out.events.clear();return out
    traces=[]
    for n,p,seed in itertools.product((20,40,60),(0.2,0.4),(2,7)):
        g=Traced(nx.connected_watts_strogatz_graph(n,6,p,seed=seed))
        order=list(g);idx=np.arange(n);raw=np.abs(idx[:,None]-idx[None,:]);D=np.minimum(raw,n-raw)
        plan={"order":list(map(str,order)),"edges":[[str(u),str(v)] for u,v in g.edges()]}
        reports=[]
        for mode,fn in (("native",nx.lattice_reference),("native_clone",native_clone),("corrected",corrected)):
            out=fn(g,niter=3,D=D,connectivity=False,seed=seed+1)
            log=out.events
            if len(log)%4:raise ValueError("incomplete swap")
            swaps=[]
            for i in range(0,len(log),4):
                group=log[i:i+4]
                if [k for k,_ in group]!=["add","add","remove","remove"]:
                    raise ValueError("mutation order")
                swaps.append({"add":[e for _,e in group[:2]],"remove":[e for _,e in group[2:]]})
            trace={"swaps":swaps,"final_edges":[[str(u),str(v)] for u,v in out.edges()]}
            receipt=review(plan,trace)
            if not receipt["final_edges_match"] or dict(out.degree)!=dict(g.degree):
                raise ValueError("edge/degree mismatch")
            if mode=="corrected" and not receipt["accepted"]:
                raise ValueError("corrected trajectory lengthened")
            reports.append(receipt)
        if reports[0]!=reports[1]:
            raise ValueError("unmodified local clone differs from native")
        traces.append({"n":n,"p":p,"seed":seed,"native":reports[0],"corrected":reports[2]})
    omegas=[]
    for seed in (2,7):
        for p in (0.2,0.4):
            g=nx.connected_watts_strogatz_graph(20,4,p,seed=seed)
            native=nx.omega(g,niter=2,nrand=3,seed=seed+1)
            clone=original_omega(g,niter=2,nrand=3,seed=nx.utils.create_py_random_state(seed+1))
            altered=repaired_omega(g,niter=2,nrand=3,seed=nx.utils.create_py_random_state(seed+1))
            if native!=clone:raise ValueError("native omega clone differs")
            omegas.append({"p":p,"seed":seed,"native":round(float(native),12),
                           "corrected":round(float(altered),12)})
    return {"networkx":nx.__version__,"lattice_source":pin,"omega_source":OMEGA,
            "traces":traces,"omega_pairs":omegas}

if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
