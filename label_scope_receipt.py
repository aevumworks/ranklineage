"""Distinguish truth-selected accuracy from a two-axis label-filtered confusion matrix."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
from class_probability_receipt import read

def literal(x):
    return isinstance(x,str) and 0<len(x)<=256

def ratio(n,d):
    return str(Fraction(n,d)) if d else None

def winning(x,y):
    if x is None or y is None:return None
    a,b=Fraction(x),Fraction(y)
    return "a" if a>b else "b" if b>a else "tie"

def compare(rows, labels):
    if not isinstance(labels,list) or not 1<=len(labels)<=64 or not all(literal(x) for x in labels) or len(set(labels))!=len(labels):
        raise ValueError("explicit unique literal selected labels required")
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:
        raise ValueError("1..10000 paired rows required")
    selected=set(labels);seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","truth","a","b"} or not all(literal(row[k]) for k in row) or row["id"] in seen:
            raise ValueError("unique ID, truth and paired literal predictions required")
        seen.add(row["id"])
    truth_rows=[row for row in rows if row["truth"] in selected]
    if not truth_rows:
        raise ValueError("no truth-selected examples")
    n=len(truth_rows)
    result={}
    for key in ("a","b"):
        correct=sum(r[key]==r["truth"] for r in truth_rows)
        covered=sum(r[key] in selected for r in truth_rows)
        result[key]={"all_rows_correct":sum(r[key]==r["truth"] for r in rows),
                     "all_rows_accuracy":ratio(sum(r[key]==r["truth"] for r in rows),len(rows)),
                     "truth_selected_correct":correct,"truth_selected_rows":n,
                     "truth_selected_accuracy":ratio(correct,n),"matrix_rows":covered,
                     "matrix_trace":correct,"matrix_accuracy":ratio(correct,covered),
                     "truth_selected_prediction_outside":n-covered,
                     "truth_outside_prediction_inside":sum(r["truth"] not in selected and r[key] in selected for r in rows)}
    fixed=winning(result["a"]["truth_selected_accuracy"],result["b"]["truth_selected_accuracy"])
    matrix=winning(result["a"]["matrix_accuracy"],result["b"]["matrix_accuracy"])
    return {"scope":"paired_truth_selected_cohort_vs_both_axes_selected","total_rows":len(rows),
            "truth_selected_rows":n,"truth_outside_rows":len(rows)-n,
            "a":result["a"],"b":result["b"],"truth_selected_winner":fixed,"matrix_winner":matrix,
            "winner_differs":None if matrix is None else fixed!=matrix,
            "both_matrix_populations_cover_truth_cohort":all(r["matrix_rows"]==n for r in result.values())}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("paired_rows",type=Path);p.add_argument("--label",action="append",required=True)
    p.add_argument("--require-equal-population",action="store_true")
    a=p.parse_args()
    try:r=compare(read(a.paired_rows),a.label)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"label-scope review unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return int(a.require_equal_population and not r["both_matrix_populations_cover_truth_cohort"])

if __name__=="__main__":raise SystemExit(main())
