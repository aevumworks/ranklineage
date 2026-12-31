import json, itertools
from collections import defaultdict
import numpy as np
import sklearn
from sklearn.cluster import AgglomerativeClustering
from scipy.cluster.hierarchy import fcluster
from threshold_tree_receipt import expected,review
from threshold_tree_sweep import sweep

def partition(labels):
    groups=defaultdict(list)
    for i,l in enumerate(labels): groups[int(l)].append(i)
    return sorted(tuple(v) for v in groups.values())

def cut(children,distances,threshold,n):
    members={i:(i,) for i in range(n)}
    height={i:-np.inf for i in range(n)}
    for j,((a,b),distance) in enumerate(zip(children,distances),n):
        a,b=int(a),int(b)
        members[j]=tuple(sorted(members[a]+members[b]))
        height[j]=max(float(distance),height[a],height[b])
    stack=[2*n-2]; groups=[]
    while stack:
        node=stack.pop()
        if node<n or height[node]<threshold: groups.append(members[node])
        else: stack.extend(map(int,children[node-n]))
    return sorted(groups)

def run():
    rng=np.random.default_rng(104)
    samples=[np.array([[0.],[1.],[0.]]),np.array([[0.],[2.],[0.],[2.]]),np.array([[1.],[0.],[1.],[0.],[1.]])]
    for n,dim in itertools.product((3,4,5,6,8),(1,2)):
        for _ in range(3):samples.append(rng.integers(-3,4,size=(n,dim)).astype(float))
    counts={};examples=[]
    for case,X in enumerate(samples):
        n=len(X)
        path=np.eye(n,k=1)+np.eye(n,k=-1)
        for mode,conn in [('path',path),('unrestricted',None)]:
            m=AgglomerativeClustering(n_clusters=None,distance_threshold=0.0,connectivity=conn,linkage='ward').fit(X)
            children=m.children_; distances=m.distances_
            sizes=np.ones(2*n-1)
            for j,(a,b) in enumerate(children,n):sizes[j]=sizes[a]+sizes[b]
            scipy_z=np.column_stack((children,distances,sizes[n:]))
            thresholds=sorted({0.,.5,1.,2.,4.,*(float(x) for x in distances),*(float(np.nextafter(x,np.inf)) for x in distances)})
            sweep_plan={'leaf_ids':[str(i) for i in range(n)],'merges':[{'children':[int(a),int(b)],'distance_hex':float(d).hex()} for (a,b),d in zip(children,distances)],'threshold_hex':0.0.hex()}
            swept={row["threshold_hex"]:row["clusters"] for row in sweep(sweep_plan,[t.hex() for t in thresholds])}
            c=counts.setdefault(mode,dict(trees=0,inverted_trees=0,calls=0,wrong=0,control_wrong=0,tree_changed=0))
            c['trees']+=1
            c['inverted_trees']+=bool(np.any(np.diff(distances)<0))
            for t in thresholds:
                native=AgglomerativeClustering(n_clusters=None,distance_threshold=t,connectivity=conn,linkage='ward').fit(X)
                c['calls']+=1
                if not np.array_equal(children,native.children_) or not np.array_equal(distances,native.distances_):
                    c['tree_changed']+=1
                expect=cut(native.children_,native.distances_,t,n)
                if swept[t.hex()]!=len(expect):raise ValueError('sweep versus independent subtree height oracle')
                actual=partition(native.labels_)
                plan={'leaf_ids':[str(i) for i in range(n)],'merges':[{'children':[int(a),int(b)],'distance_hex':float(d).hex()} for (a,b),d in zip(native.children_,native.distances_)],'threshold_hex':t.hex()}
                approved=sorted(tuple(sorted(int(x) for x in group)) for group in expected(plan))
                if approved!=expect: raise ValueError('receipt vs independent height oracle')
                if review(plan,[[str(x) for x in group] for group in actual])['matched']!=(actual==expect): raise ValueError('receipt verdict mismatch')
                control=partition(fcluster(scipy_z,float(np.nextafter(t,-np.inf)),criterion='distance'))
                c['control_wrong']+=control!=expect
                c['wrong']+=actual!=expect
                if actual!=expect and len(examples)<6:
                    examples.append(dict(case=case,mode=mode,X=X.tolist(),children=native.children_.tolist(),distance_hex=[float(x).hex() for x in native.distances_],threshold_hex=t.hex(),actual=actual,expected=expect))
    return dict(sklearn=sklearn.__version__,counts=counts,examples=examples)

if __name__=='__main__': print(json.dumps(run(),indent=2,sort_keys=True))
