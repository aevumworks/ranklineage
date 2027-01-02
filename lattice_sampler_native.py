"""Generate current-state traces and cross-check each accepted graph in NetworkX."""
import itertools
import json
import networkx as nx
from lattice_sampler import sample


def run():
    rows=[]
    cases=[(n,p,seed,400,nx.connected_watts_strogatz_graph(n,6,p,seed=seed))
           for n,p,seed in itertools.product((20,40,60),(0.2,0.4),(2,7))]
    bridge=nx.Graph();bridge.add_nodes_from(range(6));bridge.add_edges_from([(0,1),(1,2),(3,4),(4,5),(0,3),(2,5)])
    cases.append((6,None,0,50,bridge))
    for n,p,seed,attempts,initial in cases:
        plan={"order":list(map(str,initial)),"edges":[[str(u),str(v)] for u,v in initial.edges()]}
        expected=nx.relabel_nodes(initial,str)
        for connected in (False,True):
            result=sample(plan,attempts,seed+1,connected)
            check=expected.copy()
            connected_observations=0
            for swap in result["trace"]["swaps"]:
                # Independently apply actual selected edge IDs and check degrees
                # and connectivity with the real native graph library.
                check.remove_edges_from(swap["remove"])
                check.add_edges_from(swap["add"])
                if dict(check.degree)!=dict(expected.degree):
                    raise RuntimeError("actual native degree mismatch")
                if nx.is_connected(check):
                    connected_observations+=1
                elif connected:
                    raise RuntimeError("connected sampler disconnected")
            if {frozenset(e) for e in check.edges()}!={frozenset(e) for e in result["trace"]["final_edges"]}:
                raise RuntimeError("actual native final edge mismatch")
            if p is None and connected and not result["counts"]["disconnects"]:
                raise RuntimeError("bridge rollback control did not trigger")
            rows.append({"n":n,"p":p,"seed":seed,"attempts":attempts,"connected_policy":connected,
                         "connected_observations":connected_observations,
                         "counts":result["counts"],"receipt":result["receipt"]})
    return {"networkx":nx.__version__,"rows":rows}

if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
