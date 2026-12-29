"""Actual pandas local selectors, globally correct output can mask local quota failure."""
import hashlib,json,sys,subprocess,tempfile
from collections import Counter
from pathlib import Path
import pandas as pd
from nullable_topk_partition import verify_bytes
from nullable_topk_receipt import select

def run():
    rows_a=(1,None,None,2,3,4)
    scenarios={'missing':(rows_a,(0,1,2,3,4,5)), 'ties':((0,0,0,0,0,0),(1,1,1,1,1,1)), 'control':((1,2,3,4,5,6),(0,1,2,3,4,5))}
    ids=[f'r{i}' for i in range(6)]
    shards={'first':ids[:3][::-1],'second':ids[3:][::-1]}
    counts=Counter();examples={};trials=[]
    sha=lambda b:hashlib.sha256(b).hexdigest()
    dump=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
    with tempfile.TemporaryDirectory() as td:
        src,candidate=Path(td)/'plan.json',Path(td)/'observed.json'
        for name,(first,second) in scenarios.items():
            frame=pd.DataFrame({'a':pd.array(first,dtype='float64'),'b':second,'ordinal':range(6)},index=ids)
            for asc in (True,False):
                direction='asc' if asc else 'desc'
                for k in (1,2,3):
                    plan={'selection':{'order':[direction,direction],'k':k,'rows':[{'id':i,'scores':[a,b]} for i,a,b in zip(ids,first,second)]},'shards':shards}
                    raw=dump(plan);pin=sha(raw);src.write_bytes(raw)
                    for mode in ('native','ordered'):
                        def ordered(f):return f.sort_values(['a','b','ordinal'],ascending=[asc,asc,True],na_position='last').head(k)
                        local={};parts=[]
                        for label in reversed(shards):
                            f=frame.loc[shards[label]]
                            got=(getattr(f,'nsmallest' if asc else 'nlargest')(k,['a','b']) if mode=='native' else ordered(f))
                            parts.append(got);local[label]=list(got.index)
                        merged=list(ordered(pd.concat(parts)).index)
                        out={'plan_sha256':pin,'local':local,'merged_ids':merged}
                        observed=json.dumps(out,separators=(',',':')).encode();candidate.write_bytes(observed)
                        receipt=verify_bytes(raw,observed,pin)
                        assert receipt['global_receipt']['matched']==(merged==select(plan['selection']))
                        state='match' if receipt['matched'] else 'masked_local' if receipt['global_receipt']['matched'] else 'wrong_global'
                        counts[f'{mode}/{name}/{state}']+=1
                        if state!='match':examples.setdefault(f'{mode}/{name}/{state}',{'direction':direction,'k':k,'local':local,'merged':merged,'different_local_shards':receipt['different_local_shards']})
                        cli=subprocess.run([sys.executable,'-S','-B',str(Path(__file__).with_name('nullable_topk_partition.py')),str(src),str(candidate),'--require-plan-sha256',pin],capture_output=True,text=True)
                        assert cli.returncode==int(not receipt['matched']) and json.loads(cli.stdout)==receipt
                        trials.append(state)
        for label,mutation,code in [('missing_shard',dict(out,local={'first':out['local']['first']}),2),('stale_result',dict(out,plan_sha256='0'*64),2),('swapped_shards',dict(out,local={k:out['local'][other] for k,other in [('first','second'),('second','first')]}),1)]:
            candidate.write_bytes(dump(mutation))
            cli=subprocess.run([sys.executable,'-S','-B',str(Path(__file__).with_name('nullable_topk_partition.py')),str(src),str(candidate),'--require-plan-sha256',pin],capture_output=True)
            assert cli.returncode==code,(label,cli.returncode,cli.stderr);counts['rejected_control/'+label]=1
    return {'pandas':pd.__version__,'counts':dict(counts),'actual_producer_trials':len(trials),'cli_decisions':len(trials)+3,'examples':examples}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
