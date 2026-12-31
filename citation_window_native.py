"""Native NetworkX CD index on small invented citation graphs only."""
import hashlib,json
import networkx as nx
from citation_window_receipt import review

def run():
    rows=[]
    for mixed in (False,True):
        for role in ('prior','focal','both'):
            for time in (2019,2020,2021,2023,2024,2030):
                if time<2020 and role!='prior':continue
                times={'prior':2018,'focal':2020,'early':2021,'other':2022,'extra':time}
                edges=[['focal','prior'],['early','focal']]
                if mixed:edges += [['other','focal'],['other','prior']]
                if role in ('prior','both'):edges.append(['extra','prior'])
                if role in ('focal','both'):edges.append(['extra','focal'])
                g=nx.DiGraph();g.add_nodes_from((k,{'time':v}) for k,v in times.items());g.add_edges_from(edges)
                actual=nx.cd_index(g,'focal',3)
                for include in (False,True):
                    plan=dict(times=times,edges=edges,focal='focal',cutoff=2023,include_same_time=include)
                    r=review(plan,{'score':f'{actual:.2f}'})
                    rows.append({'mixed':mixed,'role':role,'time':time,'include_same':include,'report':r})
    return {'networkx':nx.__version__,'cases':len(rows),'mismatches':sum(not r['report']['matched'] for r in rows),
            'strict_mismatches':sum(not r['report']['matched'] and not r['include_same'] for r in rows),'inclusive_mismatches':sum(not r['report']['matched'] and r['include_same'] for r in rows),
            'rows_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
