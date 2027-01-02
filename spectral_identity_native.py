"""Actual unitary FFTs of equal-energy but different integer images."""
import json
import numpy as np
import skimage
from skimage.restoration import uft
from spectral_identity_receipt import review

def run():
    rows=[]
    for r,c in ((3,5),(4,4),(4,7),(5,8),(8,9),(8,14)):
        for pattern in ("impulse","ramp"):
            if pattern=="impulse":a=np.zeros((r,c),dtype=np.int32);a[0,c-1]=13
            else:a=(np.arange(r*c).reshape(r,c)%17-5).astype(np.int32)
            assert not np.array_equal(a,-a) and not np.array_equal(a,np.roll(a,1,axis=0))
            for layout,fun in (("full",uft.ufft2),("real_half",uft.urfft2)):
                plan={"shape":[r,c],"kind":layout,"pixels":a.tolist()}
                for kind,b in (("correct",a),("sign", -a),("shift",np.roll(a,1,axis=0))):
                    spec=fun(b)
                    output={"coefficients":[[[float(z.real),float(z.imag)] for z in row] for row in spec]}
                    receipt=review(plan,output)
                    rows.append([r,c,pattern,layout,kind,receipt["energy_matched"],receipt["matched"],len(receipt["different_indices"])])
                    assert receipt["energy_matched"] and receipt["matched"]==(kind=="correct")
    return {"skimage":skimage.__version__,"numpy":np.__version__,"columns":["rows","cols","pattern","layout","candidate","energy_match","identity_match","wrong_coefficients"],"records":rows}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
