import json
from sympy import Range,__version__
from finite_range_slice_receipt import sequence,review,expected


def study():
    rows=[]
    for n in (29,2**53+1,10**16,10**17,10**18,10**20):
        for base in ([0,n,1],[7,7+2*n,2],[5,5-3*n,-3]):
            for cut in ([None,None,3],[None,None,-3],[1,-1,7],[-9,None,2],[None,None,1],[2,11,2]):
                plan={'range':base,'slice':cut}
                # Independent Python arbitrary-precision slicing control;
                # never materialize the progression or call len(range).
                ctrl=range(*base)[slice(*cut)]
                ref=sequence(ctrl.start,ctrl.stop,ctrl.step)
                assert ref==expected(plan)
                try:
                    actual=Range(*base)[slice(*cut)]
                    obs={'range':[int(actual.start),int(actual.stop),int(actual.step)],'declared_count':int(actual.size)}
                    row=review(plan,obs)
                    rows.append(dict(plan=plan,observed=obs,matched=row['matched'],differences=row['differences']))
                except (ValueError,IndexError,TypeError,OverflowError,AttributeError) as exc:
                    rows.append(dict(plan=plan,error=type(exc).__name__,matched=False))
    return dict(sympy=__version__,rows=rows,mismatched=sum(not r['matched'] for r in rows),errors=sum('error' in r for r in rows))
if __name__=='__main__':print(json.dumps(study(),sort_keys=True,separators=(',',':')))
