"""Fixed-test Digits sensitivity to deliberately injected source-lineage overlap."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from feature_overlap import audit


def replay(export_dir=None):
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import accuracy_score

    x, y = load_digits(return_X_y=True)
    # Predeclared synthetic near-variants, distinct from original integer pixels.
    # The original row index is a known source identity, not a claimed writer ID.
    transformed = x * 0.99
    cases = []
    if export_dir is not None:
        export_dir=Path(export_dir);export_dir.mkdir(exist_ok=False)

    def export(path,features,origins,kind):
        with path.open('x',encoding='utf-8',newline='') as f:
            writer=csv.writer(f);writer.writerow(['row_id','source_id','feature_sha256'])
            for feature,origin,label in zip(features,origins,kind):
                digest=hashlib.sha256(np.asarray(feature,dtype='<f8').tobytes()).hexdigest()
                writer.writerow([f'{label}:{int(origin)}',int(origin),digest])
    for seed in (11,22,33,44,55):
        tr, te = train_test_split(np.arange(len(y)),test_size=.3,
                                  random_state=seed,stratify=y)
        rng = np.random.default_rng(seed)
        # Keep base training, held-out original rows, class histogram and
        # supplemental count fixed. Only the synthetic source lineage changes.
        control = np.concatenate([rng.choice(tr[y[tr]==label],
                        size=int((y[te]==label).sum()),replace=False)
                        for label in range(10)])
        variants = {"disjoint_sources":control,"shared_sources":te}
        reports = {}
        if seed==11 and export_dir is not None:
            export(export_dir/"test.csv",x[te],te,["original"]*len(te))
        for name, extra in variants.items():
            tx = np.concatenate([x[tr],transformed[extra]])
            ty = np.concatenate([y[tr],y[extra]])
            origins = np.concatenate([tr,extra])
            if seed==11 and export_dir is not None:
                export(export_dir/(name+'.csv'),tx,origins,['original']*len(tr)+['scaled']*len(extra))
            exact = audit(map(tuple,tx),map(tuple,x[te]))
            lineage = audit(origins.tolist(),te.tolist())
            correct = {}
            for k in (1,9):
                model=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(tx,ty)
                pred=model.predict(x[te])
                n=int((pred==y[te]).sum())
                assert abs(accuracy_score(y[te],pred)-n/len(te))<1e-12
                correct[str(k)]=n
            reports[name]={"train_rows":len(tx),"train_class_counts":np.bincount(ty,minlength=10).tolist(),
                "exact_feature_shared_keys":exact["shared_keys"],"exact_feature_test_overlap_rows":exact["test_overlap_rows"],
                "source_shared_keys":lineage["shared_keys"],"source_test_overlap_rows":lineage["test_overlap_rows"],
                "correct":correct}
        a,b=reports.values()
        assert a["train_rows"]==b["train_rows"] and a["train_class_counts"]==b["train_class_counts"]
        assert a["exact_feature_shared_keys"]==b["exact_feature_shared_keys"]==0
        assert a["source_shared_keys"]==0 and b["source_shared_keys"]==len(te)
        cases.append({"seed":seed,"test_rows":len(te),
                      "test_ids_sha256":hashlib.sha256(json.dumps(te.tolist()).encode()).hexdigest(),
                      "variants":reports})
    return {"dataset":"sklearn bundled Digits","sklearn":sklearn.__version__,"numpy":np.__version__,
            "source_rows":len(y),"transformation":"scale original pixels by 0.99",
            "neighbors":[1,9],"cases":cases}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-lineage",type=Path,help="new directory for seed-11 row/source IDs and exact feature digests")
    args=parser.parse_args()
    print(json.dumps(replay(args.export_lineage),sort_keys=True,indent=2))
