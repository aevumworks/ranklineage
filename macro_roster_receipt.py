"""Compare explicit truth-cohort macro-F1 with model-dependent observed label sets."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

from class_probability_receipt import read
from rankdiff import compare_order, winners


def literal(value):
    return isinstance(value,str) and 0<len(value)<=256


def compare(rows, labels):
    if (not isinstance(labels,list) or not 1<=len(labels)<=64
            or not all(literal(x) for x in labels) or len(set(labels))!=len(labels)):
        raise ValueError("explicit unique selected labels required")
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:
        raise ValueError("paired rows required")
    models=None; ids=set()
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"id","truth","predictions"}
                or not literal(row["id"]) or not literal(row["truth"]) or row["id"] in ids
                or not isinstance(row["predictions"],dict)
                or not 1<=len(row["predictions"])<=64
                or not all(literal(k) and literal(v) for k,v in row["predictions"].items())):
            raise ValueError("unique row IDs and paired literal predictions required")
        ids.add(row["id"])
        if models is None:models=set(row["predictions"])
        elif models!=set(row["predictions"]):raise ValueError("incomplete paired model roster")
    cohort=[row for row in rows if row["truth"] in labels]
    if not cohort:raise ValueError("empty truth-selected cohort")
    truth=Counter(row["truth"] for row in cohort)
    fixed={}; observed={}; details={}
    for name in sorted(models):
        predictions=Counter(row["predictions"][name] for row in cohort)
        hits=Counter(row["truth"] for row in cohort if row["predictions"][name]==row["truth"])
        universe=sorted(truth.keys()|predictions.keys())
        if len(universe)>256:raise ValueError("label budget")
        def f1(label):
            den=truth[label]+predictions[label]
            return Fraction(2*hits[label],den) if den else Fraction(0)
        fixed[name]=sum(map(f1,labels),Fraction())/len(labels)
        observed[name]=sum(map(f1,universe),Fraction())/len(universe)
        details[name]={"observed_labels":universe,
                       "fixed_denominator":len(labels),"observed_denominator":len(universe),
                       "outside_predictions":sum(n for k,n in predictions.items() if k not in labels),
                       "fixed_macro_f1":str(fixed[name]),"observed_macro_f1":str(observed[name]),
                       "observed_only_labels":sorted(set(universe)-set(labels)),
                       "fixed_unobserved_labels":sorted(set(labels)-set(universe))}
    return {"scope":"same_truth_cohort_fixed_vs_model_dependent_macro_f1_zero_division_0",
            "selected_labels":labels,"cohort_rows":len(cohort),
            "truth_counts":{label:truth[label] for label in labels},
            "models":details,"fixed_winners":winners(fixed),"observed_winners":winners(observed),
            "winner_differs":winners(fixed)!=winners(observed),**compare_order(observed,fixed)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows",type=Path)
    parser.add_argument("--label",action="append",required=True)
    parser.add_argument("--require-common-roster",action="store_true")
    args=parser.parse_args()
    try:result=compare(read(args.rows),args.label)
    except (OSError,ValueError,TypeError,RecursionError):
        parser.exit(2,"macro-F1 roster evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(args.require_common_roster and any(
        set(row["observed_labels"])!=set(args.label) for row in result["models"].values()))


if __name__=="__main__":raise SystemExit(main())
