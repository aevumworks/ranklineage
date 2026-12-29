"""Reproduce the pinned upstream Monte Carlo rank intervals and row-order control."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
from exact_rank_intervals import assess
from rankdiff import load_rows

SOURCE="cb8e0482102a40795ac7156569713a47c26140fdc43c2413d8a4c8bc700bb9e5"
DATA="106fd41a487d2fba2033a343346bfb498967aba4faca6d1deb14caea7207a0f8"

def pinned(path,expected,limit):
    with path.open("rb") as f:data=f.read(limit+1)
    if len(data)>limit or hashlib.sha256(data).hexdigest()!=expected:raise ValueError("upstream pin mismatch")
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("data",type=Path);a=p.parse_args()
    source=pinned(a.source,SOURCE,64*1024);data=pinned(a.data,DATA,2*1024*1024)
    with tempfile.TemporaryDirectory(prefix="playbench-rank-") as td:
        root=Path(td);mod=root/"score.py";mod.write_bytes(source);table=root/"runs.csv";table.write_bytes(data)
        spec=importlib.util.spec_from_file_location("pinned_score",mod);score=importlib.util.module_from_spec(spec);spec.loader.exec_module(score)
        with table.open(encoding="utf8",newline="") as f:
            reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
        reverse=root/"reverse.csv"
        with reverse.open("w",encoding="utf8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(reversed(rows))
        with table.open(encoding="utf8",newline="") as f:ordered=load_rows(f)
        with reverse.open(encoding="utf8",newline="") as f:reordered=load_rows(f)
        if ordered!=reordered:raise ValueError("reordered roster differs")
        result=assess(ordered)
        if result!=assess(reordered):raise ValueError("exact resample depends on row order")
        g=score.load_scores(table);h=score.load_scores(reverse)
        native=score.rank_intervals(g);reversed_native=score.rank_intervals(h);different_seed=score.rank_intervals(g,seed=43)
        print(json.dumps({"source_sha256":SOURCE,"data_sha256":DATA,"rows":len(rows),"same_roster":True,
                          "exact_intervals_row_order_invariant":True,"upstream_5000_seed42":native,
                          "upstream_5000_reversed_seed42":reversed_native,"upstream_5000_seed43":different_seed,
                          "exact_independent":{m:r["interval_90"] for m,r in result["independent"].items()},
                          "exact_paired":{m:r["interval_90"] for m,r in result["paired"].items()}},
                         indent=2,sort_keys=True))
if __name__=="__main__":main()
