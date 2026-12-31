"""Exact report acceptance for positive integer nanosecond latency samples."""
from fractions import Fraction
from pathlib import Path
import argparse,hashlib,json,re
from scale_moments_receipt import unique,refuse_constant

FIELDS=('average_latency_ms','latency_variance','latency_90_percentile','latency_95_percentile','latency_99_percentile','QPS')

def reference(plan):
    if type(plan) is not dict or set(plan)!={'latencies_ns','batch_size'}:raise ValueError('explicit samples and batch size')
    a,n_batch=plan['latencies_ns'],plan['batch_size']
    if type(a) is not list or not 1<=len(a)<=100000 or any(type(x) is not int or not 1<=x<=10**15 for x in a):raise ValueError('positive bounded integer nanoseconds')
    if type(n_batch) is not int or not 1<=n_batch<=1000000:raise ValueError('bounded batch size')
    n=len(a);s=sum(a);ss=sum(x*x for x in a);ordered=sorted(a)
    def pct(p):
        i,rem=divmod((n-1)*p,100)
        return Fraction(ordered[i]*(100-rem)+ordered[min(i+1,n-1)]*rem,100*10**6)
    return {'average_latency_ms':Fraction(s,n*10**6),'latency_variance':Fraction(n*ss-s*s,n*n*10**12),
            'latency_90_percentile':pct(90),'latency_95_percentile':pct(95),'latency_99_percentile':pct(99),
            'QPS':Fraction(n_batch*10**9*n,s)}

def review(plan,actual):
    want=reference(plan)
    if type(actual) is not dict or set(actual)!=set(FIELDS)|{'test_times'} or type(actual['test_times']) is not int:raise ValueError('explicit complete report')
    findings={}
    for k,v in want.items():
        token=actual[k]
        if type(token) is not str or not re.fullmatch(r'[0-9]{1,40}\.[0-9]{2}',token):raise ValueError('two-decimal nonnegative output required')
        received=Fraction(token)
        findings[k]={'exact':str(v),'reported':token,'matched':abs(received-v)<=Fraction(1,200)}
    count_matches=actual['test_times']==len(plan['latencies_ns'])
    return {'matched':count_matches and all(f['matched'] for f in findings.values()),'count_matches':count_matches,'fields':findings}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('actual',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    def read(path):
        with path.open('rb') as f:b=f.read(2*1024*1024+1)
        if len(b)>2*1024*1024:raise ValueError('byte budget')
        return b
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('plan pin')
        decode=lambda b:json.loads(b,object_pairs_hook=unique,parse_constant=refuse_constant)
        r=review(decode(raw),decode(read(a.actual)))
    except (ValueError,TypeError,OverflowError,OSError,RecursionError):p.exit(2,'latency report evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
