"""Record actual NetworkX ring lattice swaps for independent monotonicity review."""
import itertools,json
from lattice_trace_receipt import review

def run(capture=None,check=None):
    import networkx as nx
    import numpy as np
    class Traced(nx.Graph):
        def __init__(self,*args,**kwargs):
            self.events=[]
            super().__init__(*args,**kwargs)
        def add_edge(self,u,v,**attrs):
            self.events.append(('add',[str(u),str(v)]))
            return super().add_edge(u,v,**attrs)
        def remove_edge(self,u,v):
            self.events.append(('remove',[str(u),str(v)]))
            return super().remove_edge(u,v)
        def copy(self,*args,**kwargs):
            result=super().copy(*args,**kwargs);result.events.clear();return result
    rows=[]
    for n,p,seed in itertools.product((20,40,60),(0.2,0.4),(2,7)):
        g=Traced(nx.connected_watts_strogatz_graph(n,6,p,seed=seed))
        order=list(g);idx=np.arange(n);raw=np.abs(idx[:,None]-idx[None,:]);D=np.minimum(raw,n-raw)
        plan={'order':list(map(str,order)),'edges':[[str(u),str(v)] for u,v in g.edges()]}
        result=nx.lattice_reference(g,niter=3,D=D,connectivity=False,seed=seed+1)
        log=result.events
        if len(log)%4:raise ValueError('incomplete accepted trace')
        swaps=[]
        for i in range(0,len(log),4):
            group=log[i:i+4]
            if [k for k,_ in group]!=['add','add','remove','remove']:raise ValueError('unexpected mutation order')
            swaps.append({'add':[e for _,e in group[:2]],'remove':[e for _,e in group[2:]]})
        trace={'swaps':swaps,'final_edges':[[str(u),str(v)] for u,v in result.edges()]}
        receipt=review(plan,trace)
        if not receipt['final_edges_match'] or dict(g.degree)!=dict(result.degree):raise ValueError('native graph identity differs')
        if check is not None:check(plan,trace,receipt)
        if capture is not None and not capture and receipt['lengthening_swaps']:
            capture.extend([plan,trace,receipt])
        rows.append({'n':n,'p':p,'seed':seed,'receipt':receipt})
    return {'networkx':nx.__version__,'rows':rows}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
