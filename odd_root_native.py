"""Native SymPy principal-root solveset compared to exact real-domain intervals."""
import json
from fractions import Fraction
from odd_root_interval import solve,contains

def replay():
    import sympy as s
    x=s.Symbol("x",real=True)
    records=[]
    for degree in (3,5,7):
        for c in ("-2","-1/2","0","1/2","1","2"):
            q=Fraction(c)
            for op in (">",">="):
                spec=solve(degree,c,op,"principal-real-domain")
                expression=x**s.Rational(1,degree)+s.Rational(q.numerator,q.denominator)
                relation=expression>0 if op==">" else expression>=0
                try:
                    result=s.solveset(relation,x,s.S.Reals)
                    native_type=type(result).__name__
                except (ValueError,NotImplementedError,TypeError) as exc:
                    result=None;native_type=type(exc).__name__
                mismatches=[]
                unknown=0
                # Integer powers of rational roots are exact witness points.
                for y in (Fraction(-3),Fraction(-2),Fraction(-1),Fraction(-1,2),Fraction(0),Fraction(1,2),Fraction(1),Fraction(2),Fraction(3)):
                    point=y**degree
                    sx=s.Rational(point.numerator,point.denominator)
                    real_expected=(y+q>0 if op==">" else y+q>=0)
                    principal_expected=y>=0 and real_expected
                    assert contains(spec,point)==principal_expected
                    assert contains(solve(degree,c,op,"real"),point)==real_expected
                    actual_real=s.real_root(sx,degree)+s.Rational(q.numerator,q.denominator)
                    assert actual_real==s.Rational((y+q).numerator,(y+q).denominator)
                    if y>=0:
                        assert expression.subs(x,sx)==actual_real
                    if result is None:
                        unknown+=1;continue
                    try:found=result.contains(sx)
                    except (ValueError,TypeError,NotImplementedError):unknown+=1;continue
                    if found not in (s.S.true,s.S.false):
                        unknown+=1;continue
                    if bool(found)!=principal_expected:
                        mismatches.append({"point":str(point),"expected":principal_expected,"native":bool(found)})
                records.append({"degree":degree,"offset":c,"op":op,"spec":spec,"native_type":native_type,"native_result":str(result),"witness_mismatches":mismatches,"unknown":unknown})
    return {"sympy":s.__version__,"solves":len(records),"differing_solves":sum(bool(r["witness_mismatches"]) for r in records),"wrong_witnesses":sum(len(r["witness_mismatches"]) for r in records),"unknown_witnesses":sum(r["unknown"] for r in records),"records":records}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
