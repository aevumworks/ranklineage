"""Exact binary weighted AUC for finite scores and nonnegative integer weights."""
from fractions import Fraction
from itertools import groupby
from math import isfinite

def weighted_auc(labels, scores, weights):
    if not len(labels)==len(scores)==len(weights) or not 1<=len(labels)<=100000:
        raise ValueError("matching bounded row roster required")
    rows=[]
    for label, score, weight in zip(labels,scores,weights):
        if type(label) is not int or label not in (0,1):
            raise ValueError("explicit binary labels required")
        if type(score) not in (int,float) or (type(score) is float and not isfinite(score)):
            raise ValueError("finite numeric scores required")
        if type(weight) is not int or not 0<=weight<=10**9:
            raise ValueError("bounded nonnegative integer weights required")
        rows.append((score,label,weight))
    p=sum(w for _,y,w in rows if y==1)
    n=sum(w for _,y,w in rows if y==0)
    if p==0 or n==0:
        raise ValueError("both classes require positive total weight")
    lower=ties=wins=0
    for _,group in groupby(sorted(rows),key=lambda r:r[0]):
        pos=neg=0
        for _,label,weight in group:
            if label:pos+=weight
            else:neg+=weight
        wins+=pos*lower
        ties+=pos*neg
        lower+=neg
    return {"positive_weight":p,"negative_weight":n,"wins":wins,"ties":ties,
            "auc":str(Fraction(2*wins+ties,2*p*n))}

def compare(labels,scores,weights,reported):
    if type(reported) is not str or len(reported)>100:
        raise ValueError("exact rational score required")
    value=Fraction(reported)
    if not 0<=value<=1:raise ValueError("score outside [0,1]")
    result=weighted_auc(labels,scores,weights)
    return {**result,"reported":str(value),"matched":Fraction(result["auc"])==value}
