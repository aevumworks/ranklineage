"""Actual scikit-image unitary FFTs compared to independent spatial integer sums."""
import json,math
import numpy as np
import skimage
from skimage.restoration import uft
from spectral_energy_receipt import energy

def run():
    records=[]
    for r,c in ((4,4),(4,5),(4,6),(4,7),(5,8),(8,14),(8,9),(1,8),(5,1)):
        for pattern in ("constant","impulse","alternating","ramp"):
            if pattern=="constant":a=np.full((r,c),7,dtype=np.int32)
            elif pattern=="impulse":a=np.zeros((r,c),dtype=np.int32);a[0,c-1]=13
            elif pattern=="alternating":a=np.tile(np.array([9 if j%2 else -9 for j in range(c)],dtype=np.int32),(r,1))
            else:a=(np.arange(r*c).reshape(r,c)%17-5).astype(np.int32)
            want=sum(int(v)**2 for v in a.flat)
            for layout,fun in (("full",uft.ufft2),("real_half",uft.urfft2)):
                spec=fun(a);raw=float(uft.image_quad_norm(spec))
                fixed=energy(spec.tolist(),(r,c),layout)
                records.append([r,c,pattern,layout,want,round(raw,9),round(fixed,9),
                                math.isclose(raw,want,rel_tol=1e-12,abs_tol=1e-10),
                                math.isclose(fixed,want,rel_tol=1e-12,abs_tol=1e-10)])
    return {"skimage":skimage.__version__,"numpy":np.__version__,"columns":["rows","cols","pattern","layout","expected","native","explicit","native_matched","explicit_matched"],"records":records}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
