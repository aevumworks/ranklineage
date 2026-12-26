"""Exact feature-key overlap receipt, independent of targets and model scores."""
from collections import Counter


def audit(train_keys,test_keys):
    """Keys must be explicitly canonicalized hashable feature tuples or group IDs."""
    train=list(train_keys);test=list(test_keys)
    if not train or not test:raise ValueError("both splits must be nonempty")
    a,b=Counter(train),Counter(test)
    common=a.keys() & b.keys()
    train_overlaps=[i for i,k in enumerate(train) if k in common]
    test_overlaps=[i for i,k in enumerate(test) if k in common]
    return {"train_rows":len(train),"test_rows":len(test),"shared_keys":len(common),
            "train_overlap_rows":len(train_overlaps),"test_overlap_rows":len(test_overlaps),
            "train_overlap_indices":train_overlaps,"test_overlap_indices":test_overlaps}


def nonoverlap_training_positions(train_keys,test_keys):
    test=set(test_keys)
    return [i for i,k in enumerate(train_keys) if k not in test]
