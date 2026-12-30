"""Exact macro ROC-AUC aggregation from approved directed class-pair counts."""
from fractions import Fraction

def aggregate(support, doubled_wins):
    """Rows [positive class, negative class, twice wins + ties] are directed."""
    n=len(support)
    if not 3<=n<=128 or any(type(s) is not int or not 1<=s<=10**9 for s in support):
        raise ValueError("complete multiclass support required")
    pairs={}
    for row in doubled_wins:
        if not isinstance(row,(tuple,list)) or len(row)!=3 or any(type(x) is not int for x in row):
            raise ValueError("integer directed pair required")
        i,j,w=row
        if not 0<=i<n or not 0<=j<n or i==j or (i,j) in pairs or not 0<=w<=2*support[i]*support[j]:
            raise ValueError("invalid or repeated pair")
        pairs[i,j]=w
    if len(pairs)!=n*(n-1):raise ValueError("incomplete directed roster")
    total=sum(support)
    ovr=sum((Fraction(sum(pairs[i,j] for j in range(n) if i!=j),2*support[i]*(total-support[i])) for i in range(n)),Fraction())/n
    ovo=sum((Fraction(w,2*support[i]*support[j]) for (i,j),w in pairs.items()),Fraction())/(n*(n-1))
    return {"ovr":str(ovr),"ovo":str(ovo),"equal":ovr==ovo,"difference":str(ovr-ovo)}

def review(support, doubled_wins, approved_mode, reported):
    if approved_mode not in ("ovr","ovo") or type(reported) is not str or len(reported)>100:
        raise ValueError("explicit macro mode and exact rational score required")
    received=Fraction(reported)
    if not 0<=received<=1:raise ValueError("reported score outside [0,1]")
    r=aggregate(support,doubled_wins)
    return {"mode":approved_mode,"expected":r[approved_mode],
            "reported":str(received),"matched":received==Fraction(r[approved_mode])}
