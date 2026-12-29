"""No-install replay of a captured pandas quota failure; no producer execution."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CAPTURE='de6c5017810afb0c9d2214738c386ff62ef9f546f2cf2c823fa8ad808b7cf9ef'
# Exact source fixture in pandas_partition_topk_replay.py, missing/ascending/k=2.
PLAN={'selection':{'order':['asc','asc'],'k':2,'rows':[
    {'id':f'r{i}','scores':[a,i]} for i,a in enumerate((1,None,None,2,3,4))]},
    'shards':{'first':['r2','r1','r0'],'second':['r5','r4','r3']}}

def run():
    captured=(ROOT/'observed-partition-topk-223.json').read_bytes()
    if hashlib.sha256(captured).hexdigest()!=CAPTURE:raise ValueError('pinned native report changed')
    native=json.loads(captured)['examples']['native/missing/masked_local']
    if native['direction']!='asc' or native['k']!=2:raise ValueError('captured selector identity')
    plan=json.dumps(PLAN,sort_keys=True,separators=(',',':')).encode();pin=hashlib.sha256(plan).hexdigest()
    actual={'plan_sha256':pin,'local':native['local'],'merged_ids':native['merged']}
    # Explicit local roster from the approved ascending/nulls-last policy.
    exact={'plan_sha256':pin,'local':{'second':['r3','r4'],'first':['r0','r1']},'merged_ids':['r0','r3']}
    swapped=dict(exact,local={'first':exact['local']['second'],'second':exact['local']['first']})
    stale=dict(exact,plan_sha256='0'*64)
    outcomes={}
    with tempfile.TemporaryDirectory() as td:
        p,f=Path(td)/'plan.json',Path(td)/'result.json';p.write_bytes(plan)
        for name,value,want in [('native',actual,1),('explicit',exact,0),('swapped',swapped,1),('stale',stale,2)]:
            raw=json.dumps(value,sort_keys=True,separators=(',',':')).encode();f.write_bytes(raw)
            r=subprocess.run([sys.executable,'-S','-B',str(ROOT/'nullable_topk_partition.py'),str(p),str(f),'--require-plan-sha256',pin],capture_output=True,text=True)
            if r.returncode!=want or p.read_bytes()!=plan or f.read_bytes()!=raw:raise RuntimeError('receipt outcome or inputs changed')
            report=json.loads(r.stdout) if want<2 else None
            outcomes[name]={'exit':r.returncode,'all_match':report['matched'] if report else None,'final_matches':report['global_receipt']['matched'] if report else None,'different_local_shards':report['different_local_shards'] if report else None}
    return {'captured_report_sha256':CAPTURE,'approved_plan_sha256':pin,'outcomes':outcomes}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
