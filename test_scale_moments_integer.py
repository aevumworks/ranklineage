"""Compare the integer reduction with a direct per-value Fraction oracle."""
from fractions import Fraction
import math
import random
import unittest
from scale_moments_receipt import reference


def direct(values):
    f=[Fraction.from_float(v) for v in values]
    n=len(f);mean=sum(f,Fraction())/n
    d=[v-mean for v in f]
    m2=sum((v*v for v in d),Fraction())/n
    if not m2:raise ValueError("undefined")
    m3=sum((v**3 for v in d),Fraction())/n
    m4=sum((v**4 for v in d),Fraction())/n
    signed=lambda v,r: math.copysign(math.sqrt(float(r)),-1 if v<0 else 1)
    return {"zscore":[signed(v,v*v/m2) for v in d],
            "skew":signed(m3,m3*m3/m2**3),"kurtosis":float(m4/(m2*m2)-3)}


def as_hex(result):
    return {k:[z.hex() for z in v] if type(v) is list else v.hex() for k,v in result.items()}


class IntegerMomentTests(unittest.TestCase):
    def test_exponents_offsets_and_subnormal(self):
        rng=random.Random(1829)
        vectors=[[math.ldexp(rng.uniform(-1,1),rng.randrange(-1020,1020)) for _ in range(n)]
                 for n in (2,3,8,31,64) for _ in range(8)]
        vectors.extend([[math.ldexp(float(i%7-3),-1074) for i in range(n)] for n in (3,8,64)])
        vectors.extend([[math.nextafter(1.0,2.0),1.0,-0.0],[1.0,math.nextafter(1.0,2.0)]])
        for vector in vectors:
            self.assertEqual(as_hex(reference(vector)),as_hex(direct(vector)))
