"""Review a single assertion's captured body-attempt trace against explicit policy."""
import argparse
import hashlib
import json
from pathlib import Path
from fractions import Fraction


def review(plan, observation):
    if not isinstance(plan,dict) or set(plan)!={'min_attempts','max_attempts','max_failed_attempts'}:
        raise ValueError('explicit attempt policy required')
    lo,hi,m=plan['min_attempts'],plan['max_attempts'],plan['max_failed_attempts']
    if any(type(x) is not int for x in (lo,hi,m)) or not 1<=lo<=hi<=1000 or not 0<=m<=hi:
        raise ValueError('attempt policy bounds')
    if not isinstance(observation,dict) or not isinstance(observation.get('trace'),list) or not isinstance(observation.get('report'),dict):
        raise ValueError('captured report and independent trace required')
    trace=observation['trace'];r=observation['report'];exitcode=observation.get('exit')
    if not 1<=len(trace)<=1000:raise ValueError('bounded nonempty trace required')
    for i,x in enumerate(trace,1):
        if (not isinstance(x,dict) or set(x)!={'attempt','status'} or type(x['attempt']) is not int or x['attempt']!=i or x['status'] not in ('passed','failed')):
            raise ValueError('ordered unique body-attempt observations required')
    final=trace[-1]['status']=='passed'
    for k,v in {'total':1,'passed':int(final),'failed':int(not final)}.items():
        if type(r.get(k)) is not int or r[k]!=v:raise ValueError('report/terminal body outcome disagreement')
    if (type(r.get('success')) is not bool or r['success']!=final or r.get('assertion_status')!=trace[-1]['status'] or type(exitcode) is not int or exitcode!=int(not final)):
        raise ValueError('terminal report disagreement')
    failed=sum(x['status']=='failed' for x in trace);passed=len(trace)-failed
    return {'matches':bool(final and lo<=len(trace)<=hi and failed<=m),'attempts_observed':len(trace),'failed_attempts_observed':failed,'passed_attempts_observed':passed,
            'attempt_pass_fraction':str(Fraction(passed,len(trace))),'first_attempt_passed':trace[0]['status']=='passed','final_passed':final,'all_body_attempts_passed':failed==0,
            'scope':'single_synthetic_assertion_body_trace_and_terminal_summary'}


def read(path,pin):
    with Path(path).open('rb') as f:raw=f.read(1024*1024+1)
    if len(raw)>1024*1024 or hashlib.sha256(raw).hexdigest()!=pin:raise ValueError('approved evidence digest mismatch')
    def unique(pairs):
        o={}
        for k,v in pairs:
            if k in o:raise ValueError('duplicate JSON field')
            o[k]=v
        return o
    return json.loads(raw,object_pairs_hook=unique)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('observation');p.add_argument('--case',required=True);p.add_argument('--plan-sha256',required=True);p.add_argument('--observation-sha256',required=True);a=p.parse_args()
    try:
        plan=read(a.plan,a.plan_sha256);report=read(a.observation,a.observation_sha256)
        if not isinstance(report,dict) or not isinstance(report.get('cases'),list):raise ValueError('case roster')
        found=[x for x in report['cases'] if isinstance(x,dict) and x.get('case')==a.case]
        if len(found)!=1:raise ValueError('unique case required')
        result=review(plan,found[0])
    except (OSError,ValueError,TypeError,KeyError,RecursionError):p.exit(2,'attempt evidence unavailable\n')
    print(json.dumps(result,sort_keys=True));return int(not result['matches'])
if __name__=='__main__':raise SystemExit(main())
