"""Exact median absolute deviation for linear, same-reference-day offset clocks."""
import argparse
import csv
from fractions import Fraction
import json
import re
from pathlib import Path

_CLOCK = re.compile(r"([01][0-9]|2[0-3]):([0-5][0-9]):([0-5][0-9])(?:\.([0-9]{1,6}))?([+-])([0-9]{2}):([0-5][0-9])")
DAY_US = 86_400_000_000

def utc_microseconds(text):
    if type(text) is not str or (match := _CLOCK.fullmatch(text)) is None:
        raise ValueError("clock must contain seconds and explicit +/-HH:MM offset")
    h,m,s,frac,sign,oh,om = match.groups()
    if int(oh)>23:
        raise ValueError("offset hours out of range")
    offset = (int(oh)*60+int(om))*60*(1 if sign=="+" else -1)
    raw = ((int(h)*60+int(m))*60+int(s)-offset)*1_000_000+int((frac or "").ljust(6,"0"))
    if not 0 <= raw < DAY_US:
        raise ValueError("UTC crosses reference day; dated or circular analysis required")
    return raw

def median(values):
    if not values: raise ValueError("no finite time observations")
    a=sorted(values)
    k=len(a)//2
    return Fraction(a[k]) if len(a)%2 else (Fraction(a[k-1])+Fraction(a[k]))/2

def receipt(clocks):
    if type(clocks) is not list or not 1<=len(clocks)<=100_000:
        raise ValueError("bounded nonempty clock roster required")
    ticks = [utc_microseconds(x) for x in clocks if x is not None]
    center = median(ticks)
    mad = median([abs(x-center) for x in ticks])
    return {"count":len(ticks),"missing":len(clocks)-len(ticks),
            "median_us":str(center),"mad_us":str(mad)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--column",default="time")
    args=parser.parse_args()
    if args.csv.stat().st_size>16_000_000: parser.error("input too large")
    try:
        with args.csv.open(encoding="utf-8-sig",newline="") as f:
            rows=csv.DictReader(f)
            if not rows.fieldnames or rows.fieldnames.count(args.column)!=1:
                raise ValueError("one named time column required")
            clocks=[]
            for row in rows:
                if None in row or row[args.column] is None: raise ValueError("invalid row")
                clocks.append(row[args.column] or None)
                if len(clocks)>100_000: raise ValueError("row budget exceeded")
        print(json.dumps(receipt(clocks)))
    except ValueError as e:
        parser.error(str(e))

if __name__=="__main__": main()
