"""Native synthetic integer/float image coefficient calibration."""
import hashlib,json,math,warnings
from collections import Counter
import numpy as np
import skimage
from skimage.measure import manders_overlap_coeff
from manders_overlap_receipt import review


def run():
    rows=[]
    patterns=[([1,2,3,4,5,6,7,8],[8,7,6,5,4,3,2,1]),([1,4,8,12,16,2,7,10],[1,4,8,12,16,2,7,10]),([3,0,4,0,7,0,6,0],[0,3,0,5,0,8,0,2]),([1,16,5,2,12,3,8,9],[9,2,7,4,3,15,2,7])]
    for i,(rawa,rawb) in enumerate(patterns):
        for scale in (1,7,15):
            for mask in ([True]*8,[True,True,False,False,True,True,False,False]):
                a=[x*scale for x in rawa];b=[x*scale for x in rawb]
                plan={'first':a,'second':b,'mask':mask,'absolute_tolerance_hex':(1e-12).hex()}
                for dtype in ('uint8','uint16','int32','float64'):
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore',RuntimeWarning)
                        actual=float(manders_overlap_coeff(np.array(a,dtype=dtype).reshape(2,4),np.array(b,dtype=dtype).reshape(2,4),mask=np.array(mask).reshape(2,4)))
                    # Some native float results for mathematically exact 1 may exceed one by 1 ULP;
                    # keep that visible rather than silently clipping it.
                    r=review(plan,{'overlap_hex':actual.hex() if math.isfinite(actual) else None})
                    rows.append(dict(pattern=i,scale=scale,mask=sum(mask),dtype=dtype,status=r['status'],outside=r['outside_unit_interval'],squared=r['squared']))
    return {'scikit_image':skimage.__version__,'numpy':np.__version__,'cases':len(rows),
            'by_dtype':{d:dict(Counter(r['status'] for r in rows if r['dtype']==d)) for d in ('uint8','uint16','int32','float64')},
            'rows_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
