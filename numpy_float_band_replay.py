"""Native pytest.approx comparisons on exact observed IEEE values."""
import json
import struct
from fractions import Fraction
import numpy as np
import pytest
from mixed_float_band_receipt import decode,compare


def replay():
    cases=[]
    for dtype,kind,fmt in ((np.float16,"binary16",">e"),(np.float32,"binary32",">f"),(np.float64,"binary64",">d")):
        for relative in ("0.000001","0.000000001"):
            counts={"cases":0,"array_false_accept":0,"array_false_reject":0,"scalar_false_accept":0,"scalar_false_reject":0}
            for seed in (0.,0.125,1.,-1.,1000.,-1000.):
                actual=np.array([seed],dtype=dtype)
                value=float(actual[0])
                ulp=float(np.nextafter(actual[0],dtype(np.inf),dtype=dtype))-value
                for offset in (0.,ulp/4,ulp/2,ulp,4e-7,4e-4,-4e-4):
                    ref=value+offset
                    rel=Fraction(relative);ab=Fraction("0.000000000001")
                    a=decode("binary64",struct.pack(">d",ref).hex());b=decode(kind,struct.pack(fmt,value).hex())
                    oracle=compare(a,b,rel,ab)
                    # Independent reference implementation using raw Python ratios.
                    diff=abs(Fraction(ref)-Fraction(value))
                    assert oracle==(diff<=max(abs(Fraction(ref))*rel,ab))
                    arr=bool(actual==pytest.approx(ref,rel=float(relative),abs=1e-12))
                    scalar=bool(value==pytest.approx(ref,rel=float(relative),abs=1e-12))
                    counts["cases"]+=1
                    for k,result in (("array",arr),("scalar",scalar)):
                        counts[k+"_false_accept"]+=int(result and not oracle)
                        counts[k+"_false_reject"]+=int(oracle and not result)
            cases.append({"dtype":kind,"relative":relative,**counts})
    control=bool(np.array([1.],dtype=np.float16)==pytest.approx(1.0004))
    assert control==np.__version__.startswith("2.")
    assert not (float(np.float16(1.))==pytest.approx(1.0004))
    return {"numpy":np.__version__,"pytest":pytest.__version__,"reported_control":control,"cases":cases}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
