"""Exact inverse-CDF quantile of bounded integer weights and ordered finite/infinite values."""
MAX_COUNT=4096
MAX_WEIGHT=2**31-1

def key(v):
    if type(v) is int and -(2**53)<=v<=2**53:return (0,v)
    if type(v) is str and v=="-inf":return (-1,0)
    if type(v) is str and v=="+inf":return (1,0)
    raise ValueError("exact bounded integer or explicit infinity required")

def reference(values,weights,numerator,denominator):
    if (type(values) is not list or type(weights) is not list or not 1<=len(values)==len(weights)<=MAX_COUNT
            or type(numerator) is not int or type(denominator) is not int
            or not 0<=numerator<=denominator<=10**9 or denominator==0):
        raise ValueError("bounded source and rational quantile required")
    items=[]
    for value,weight in zip(values,weights):
        order=key(value)
        if type(weight) is not int or not 0<=weight<=MAX_WEIGHT:raise ValueError("integer weight required")
        if weight:items.append((order,value,weight))
    total=sum(w for _,_,w in items)
    if not total:raise ValueError("positive total weight required")
    rank=max(1,(numerator*total+denominator-1)//denominator)
    cumulative=0
    for _,value,weight in sorted(items,key=lambda row:row[0]):
        cumulative+=weight
        if cumulative>=rank:return value
    raise ValueError("unreachable rank")

def qualify(observed,expected):
    try:key(observed)
    except ValueError:return False
    return type(observed) is type(expected) and observed==expected
