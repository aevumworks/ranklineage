"""Run only the exact pinned public upstream benchmark helper on invented samples."""
import ast,hashlib,json,sys
from pathlib import Path
from collections import Counter
import numpy
from latency_report_receipt import review
PIN='d9a3701e5f548bda8e55bb83922b7249154bd523f1f448d1833700d64af7b274'
def run(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('unapproved helper source')
    function,=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=='get_latency_result']
    ns={'numpy':numpy};exec(compile(ast.Module(body=[function],type_ignores=[]),'pinned benchmark helper','exec'),ns)
    rows=[]
    for pattern in ([10,30],[5,15,35,45],[12,12,12],[1,2,7,11],[3,4,10,18,24]):
        for scale in (1,10,100,1000):
            for batch in (1,8,32):
                plan={'latencies_ns':[x*scale*10000 for x in pattern],'batch_size':batch}
                observed=ns['get_latency_result']([x/1e9 for x in plan['latencies_ns']],batch)
                r=review(plan,observed)
                rows.append({'plan':plan,'report':r})
    return {'source_sha256':PIN,'numpy':numpy.__version__,'cases':len(rows),'mismatched_fields':dict(Counter(k for r in rows for k,v in r['report']['fields'].items() if not v['matched'])),
            'rows_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
