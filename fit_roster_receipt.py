"""Review declared fitted-stage row inventories against an approved train/test split."""
import argparse
import json
from pathlib import Path

MAX_BYTES=2*1024*1024


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON member")
        out[k]=v
    return out


def load(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
    if not raw or len(raw)>MAX_BYTES:raise ValueError("byte budget")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique)


def name(x):
    if not isinstance(x,str) or not 1<=len(x.encode("utf8"))<=256:
        raise ValueError("bounded literal ID required")
    return x


def ids(values):
    if not isinstance(values,list) or not 1<=len(values)<=10000:
        raise ValueError("bounded nonempty roster required")
    result=set(map(name,values))
    if len(result)!=len(values):raise ValueError("duplicated roster identity")
    return result


def review(approved,observed):
    if not isinstance(approved,dict) or set(approved)!={"train_ids","test_ids","stages"}:
        raise ValueError("approved split shape")
    train,test=ids(approved["train_ids"]),ids(approved["test_ids"])
    if train&test:raise ValueError("approved split overlaps")
    stages=ids(approved["stages"])
    if len(stages)>64:raise ValueError("stage count budget")
    if not isinstance(observed,dict) or set(observed)!={"stages"} or not isinstance(observed["stages"],list) or len(observed["stages"])>64:
        raise ValueError("observed stage shape")
    seen={}
    for row in observed["stages"]:
        if not isinstance(row,dict) or set(row)!={"stage","fit_ids"}:raise ValueError("observed stage record")
        stage=name(row["stage"])
        if stage in seen:raise ValueError("duplicate stage fit evidence")
        seen[stage]=ids(row["fit_ids"])
    rows=[]
    for stage in sorted(stages):
        actual=seen.get(stage)
        rows.append({"stage":stage,"present":actual is not None,
                     "fit_rows":len(actual) if actual is not None else None,
                     "missing_train_rows":len(train-actual) if actual is not None else len(train),
                     "unexpected_rows":len(actual-train) if actual is not None else None,
                     "heldout_fit_rows":len(actual&test) if actual is not None else None,
                     "matched":actual==train})
    extra=len(seen.keys()-stages)
    return {"matched":not extra and all(r["matched"] for r in rows),
            "approved_train_rows":len(train),"approved_test_rows":len(test),
            "unexpected_stages":extra,"stages":rows}


def review_folds(approved, observed):
    """Fold identity is part of the declaration; the same row may train other folds."""
    def mapped(doc, fields):
        if not isinstance(doc,dict) or set(doc)!={"folds"} or not isinstance(doc["folds"],list) or len(doc["folds"])>64:
            raise ValueError("fold inventory shape")
        out={}
        for row in doc["folds"]:
            if not isinstance(row,dict) or set(row)!={"fold",*fields}:
                raise ValueError("fold record shape")
            fold=name(row["fold"])
            if fold in out:raise ValueError("duplicate fold identity")
            out[fold]={key:row[key] for key in fields}
        return out
    want=mapped(approved,("train_ids","test_ids","stages"))
    actual=mapped(observed,("stages",))
    if not want:raise ValueError("empty approved folds")
    results=[]
    for fold,contract in want.items():
        report=review(contract,actual.get(fold,{"stages":[]}))
        results.append({"fold":fold,"present":fold in actual,**report})
    extra=len(actual.keys()-want.keys())
    return {"matched":not extra and all(x["matched"] and x["present"] for x in results),
            "approved_folds":len(want),"unexpected_folds":extra,"folds":results}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--folds",action="store_true",help="verify independently approved fold-specific stage rosters")
    a=p.parse_args()
    try:r=(review_folds if a.folds else review)(load(a.approved),load(a.observed))
    except (OSError,ValueError,TypeError,RecursionError):
        p.exit(2,"fit roster evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
