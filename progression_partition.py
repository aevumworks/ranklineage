"""Check a bounded roster of finite progression shards without enumerating rows."""
import argparse,json
from finite_range_slice_receipt import sequence,read
from progression_overlap_receipt import overlap


def audit(shards):
    if type(shards) is not list or not 1<=len(shards)<=256:raise ValueError('1..256 explicit shards required')
    ids=set();ordered=[];assignment_count=0
    for row in shards:
        if type(row) is not dict or set(row)!={'id','range'} or type(row['id']) is not str or not row['id'] or row['id'] in ids or type(row['range']) is not list or len(row['range'])!=3:raise ValueError('unique shard ID and finite range required')
        ids.add(row['id']);r=sequence(*row['range']);assignment_count+=r['count']
        if r['count']:ordered.append((min(r['first'],r['last']),max(r['first'],r['last']),row['id'],row['range']))
    ordered.sort();active=[];conflicts=[]
    for lo,hi,id,r in ordered:
        active=[entry for entry in active if entry[1]>=lo]
        for _,prev_hi,prev_id,prev in active:
            inter=overlap(prev,r)
            if inter['count']:conflicts.append(dict(first_shard=prev_id,second_shard=id,intersection=inter))
        active.append((lo,hi,id,r))
    return dict(shards=len(shards),assigned_members=assignment_count,disjoint=not conflicts,unique_members=assignment_count if not conflicts else None,overlaps=conflicts)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('roster');p.add_argument('--roster-sha256',required=True);a=p.parse_args()
    try:r=audit(read(a.roster,a.roster_sha256))
    except (TypeError,ValueError,OSError):p.exit(2,'partition evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['disjoint'])
if __name__=='__main__':raise SystemExit(main())
