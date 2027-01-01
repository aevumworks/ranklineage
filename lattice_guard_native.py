"""Apply the independent monotonic proposal guard to recorded native trajectories."""
import json
from lattice_proposal_guard import select
from lattice_trace_native import run

def replay():
    rows=[]
    def check(plan,trace,original):
        guarded=select(plan,trace['swaps'])
        r=guarded['receipt']
        if not r['accepted'] or r['final_ring_distance']>r['initial_ring_distance'] or guarded['accepted_proposals']+guarded['rejected_proposals']!=original['swaps']:
            raise ValueError('guard receipt invariant failed')
        rows.append({'nodes':len(plan['order']),'native_swaps':original['swaps'],
            'accepted':guarded['accepted_proposals'],'rejected_lengthening':guarded['rejected_lengthening'],
            'rejected_stale':guarded['rejected_stale'],'initial_ring_distance':r['initial_ring_distance'],
            'guarded_final_distance':r['final_ring_distance'],'native_final_distance':original['final_ring_distance'],
            'guarded_delta_sha256':r['delta_sha256']})
    native=run(check=check)
    return {'networkx':native['networkx'],'rows':rows}
if __name__=='__main__':print(json.dumps(replay(),sort_keys=True,indent=2))
