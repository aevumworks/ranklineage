"""Select nonlengthening degree-preserving proposals for an explicit ring graph."""
import argparse,hashlib,json
from collections import Counter
from lattice_trace_receipt import review,read,unique

def select(plan,proposals):
    # Check initial order and edge set with the separate trace verifier.
    if type(plan) is not dict or set(plan)!={'order','edges'}:raise ValueError('initial graph required')
    review(plan,{'swaps':[],'final_edges':plan['edges']})
    if type(proposals) is not list or len(proposals)>100000:raise ValueError('bounded proposal list')
    pos={v:i for i,v in enumerate(plan['order'])};n=len(pos)
    def normalize(e):
        if type(e) is not list or len(e)!=2 or any(type(v) is not str or v not in pos for v in e) or e[0]==e[1]:raise ValueError('explicit ordinary edge required')
        return tuple(sorted(e,key=pos.__getitem__))
    def distance(e):
        d=abs(pos[e[0]]-pos[e[1]]);return min(d,n-d)
    state={normalize(e) for e in plan['edges']};accepted=[];rejected=[]
    initial=sum(map(distance,state))
    for i,proposal in enumerate(proposals):
        if type(proposal) is not dict or set(proposal)!={'add','remove'} or any(type(proposal[k]) is not list or len(proposal[k])!=2 for k in ('add','remove')):raise ValueError('explicit two-edge proposal required')
        add={normalize(e) for e in proposal['add']};remove={normalize(e) for e in proposal['remove']}
        c=Counter(v for e in remove for v in e)
        if len(add)!=2 or len(remove)!=2 or len(c)!=4 or c!=Counter(v for e in add for v in e):
            raise ValueError('degree-preserving four-node proposal required')
        if not remove<=state or add&state:
            rejected.append({'proposal':i,'reason':'stale-topology'});continue
        delta=sum(map(distance,add))-sum(map(distance,remove))
        if delta>0:
            rejected.append({'proposal':i,'reason':'lengthening','delta':delta});continue
        state.difference_update(remove);state.update(add)
        accepted.append({'add':[list(e) for e in sorted(add,key=lambda e:(pos[e[0]],pos[e[1]]))],
                         'remove':[list(e) for e in sorted(remove,key=lambda e:(pos[e[0]],pos[e[1]]))]})
    trace={'swaps':accepted,'final_edges':[list(e) for e in sorted(state,key=lambda e:(pos[e[0]],pos[e[1]]))]}
    independent=review(plan,trace)
    if not independent['accepted'] or independent['initial_ring_distance']!=initial:
        raise ValueError('accepted trace failed independent replay')
    return {'accepted_proposals':len(accepted),'rejected_proposals':len(rejected),
            'rejected_lengthening':sum(x['reason']=='lengthening' for x in rejected),
            'rejected_stale':sum(x['reason']=='stale-topology' for x in rejected),
            'rejections':rejected,'trace':trace,'receipt':independent}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('proposals');p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('approved plan digest')
        candidates=json.loads(read(a.proposals),object_pairs_hook=unique)
        # Existing full trace can be used as a proposal roster; its final
        # graph is deliberately ignored after any rejected proposal.
        if type(candidates) is dict and set(candidates)=={'swaps','final_edges'}:candidates=candidates['swaps']
        r=select(json.loads(raw,object_pairs_hook=unique),candidates)
    except (OSError,ValueError,TypeError,KeyError,RecursionError):print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(r,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
