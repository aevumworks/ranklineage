"""Fixed-test, equal-training-size control for exact feature overlap."""
import argparse
from collections import defaultdict
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import numpy as np
import sklearn
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from feature_overlap import audit, nonoverlap_training_positions

SOURCE_SHA="4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e"
SEEDS=(17,29,42,71,101)


def replay(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError("source bytes do not match pinned UCI red CSV")
    rows=list(csv.reader(raw.decode("utf-8").splitlines(),delimiter=";"))
    if rows[0][-1]!="quality" or len(rows[0])!=12:raise ValueError("unexpected data schema")
    keys=[tuple(Decimal(x) for x in row[:-1]) for row in rows[1:]]
    labels=np.array([int(row[-1]) for row in rows[1:]])
    x=np.array(keys,dtype=np.float64)
    grouped=defaultdict(set)
    for key,label in zip(keys,labels):grouped[key].add(int(label))
    results=[]
    for seed in SEEDS:
        train,test=train_test_split(np.arange(len(keys)),test_size=.25,random_state=seed,stratify=labels)
        train_keys=[keys[i] for i in train];test_keys=[keys[i] for i in test]
        receipt=audit(train_keys,test_keys)
        clean=train[nonoverlap_training_positions(train_keys,test_keys)]
        random_matched=train[np.sort(np.random.default_rng(seed+1000).choice(len(train),len(clean),replace=False))]
        if audit([keys[i] for i in clean],test_keys)["shared_keys"]!=0:
            raise RuntimeError("overlap-removal control failed")
        matrices={}
        for name,indices in [("full",train),("overlap_removed",clean),("random_matched",random_matched)]:
            observed=audit([keys[i] for i in indices],test_keys)
            scores={}
            for k in (1,5):
                model=make_pipeline(StandardScaler(),KNeighborsClassifier(n_neighbors=k))
                pred=model.fit(x[indices],labels[indices]).predict(x[test])
                scores[f"knn{k}"]={"correct":int(np.sum(pred==labels[test])),
                                  "absolute_error_sum":int(np.abs(pred-labels[test]).sum())}
            matrices[name]={"train_rows":len(indices),"test_overlap_rows":observed["test_overlap_rows"],"scores":scores}
        results.append({"seed":seed,"test_rows":len(test),"original_overlap_train_rows":receipt["train_overlap_rows"],
                        "original_overlap_test_rows":receipt["test_overlap_rows"],"observations":matrices})
    return {"source_sha256":SOURCE_SHA,"sklearn":sklearn.__version__,"numpy":np.__version__,
            "rows":len(keys),"unique_exact_feature_keys":len(grouped),
            "keys_with_multiple_target_values":sum(len(v)>1 for v in grouped.values()),"splits":results}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("red_csv",type=Path);a=p.parse_args()
    print(json.dumps(replay(a.red_csv),indent=2))
