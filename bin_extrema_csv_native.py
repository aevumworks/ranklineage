"""Native SciPy extrema/counts written to actual CSV files, independent reader."""
import argparse,csv,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
import scipy
from scipy.stats import binned_statistic_dd
from bin_extrema_csv import review

ROOT=Path(__file__).parent
def run(out=None):
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for dim in (1,2):
            # One mixed bin, one all-missing bin, one empty bin, finite bin at final edge.
            edges=[[0,2,4,6,8]]*dim
            points=[[0]*dim,[1]*dim,[2]*dim,[3]*dim,[6]*dim,[8]*dim,[9]*dim]
            values=[8,None,None,None,4,7,99]
            a=np.array(points); y=np.array([np.nan if x is None else x for x in values])
            finite=~np.isnan(y)
            for policy in ("omit","propagate"):
                plan={"edges":edges,"points":points,"values":values,"missing":policy}
                plan_bytes=json.dumps(plan,sort_keys=True,indent=2).encode()+b"\n"
                pp=root/"plan.json";pp.write_bytes(plan_bytes)
                pin=hashlib.sha256(plan_bytes).hexdigest()
                count=binned_statistic_dd(a,None,statistic="count",bins=edges).statistic
                fcount=binned_statistic_dd(a,finite.astype(int),statistic="sum",bins=edges).statistic
                mask=finite if policy=="omit" else np.ones(len(y),dtype=bool)
                ex=[binned_statistic_dd(a[mask],y[mask],statistic=stat,bins=edges).statistic for stat in ("min","max")]
                def val(v):
                    if np.isnan(v):return ""
                    if not np.isfinite(v) or int(v)!=v:raise ValueError("unexpected native cell")
                    return int(v)
                rows=[]
                for k in np.ndindex(*count.shape):
                    rows.append([*k,val(count[k]),val(fcount[k]),val(ex[0][k]),val(ex[1][k])])
                # For propagation, explicitly apply missing mask to both extrema.
                corrected=[r[:dim+2]+(["",""] if policy=="propagate" and r[dim+1]<r[dim] else r[dim+2:]) for r in rows]
                loss=[r[:dim]+[r[dim+1],r[dim+1]]+r[dim+2:] for r in corrected]
                variants={"native_direct":rows,"explicit_policy":corrected,"filtered_counts":loss,
                          "missing_bin":corrected[:-1],"reordered":list(reversed(corrected))}
                for label,data in variants.items():
                    path=root/"actual.csv"
                    with path.open("w",encoding="utf-8",newline="") as stream:
                        w=csv.writer(stream,lineterminator="\n");w.writerow([f"bin_{i}" for i in range(dim)]+["count","finite_count","min","max"]);w.writerows(data)
                    raw=path.read_bytes();r=review(plan,raw)
                    p=subprocess.run([sys.executable,"-S","-B",str(ROOT/"bin_extrema_csv.py"),str(pp),str(path),"--plan-sha256",pin],capture_output=True,text=True)
                    assert p.returncode==int(not r["matched"]) and json.loads(p.stdout)==r
                    assert raw==path.read_bytes() and plan_bytes==pp.read_bytes()
                    if label in ("explicit_policy","reordered"):assert r["matched"]
                    if label in ("filtered_counts","missing_bin"):assert not r["matched"]
                    if out and dim==1 and policy=="omit" and label in ("explicit_policy","filtered_counts"):
                        out.mkdir(parents=True,exist_ok=True);(out/"approved.json").write_bytes(plan_bytes)
                        (out/(label+".csv")).write_bytes(raw)
                    records.append({"dims":dim,"policy":policy,"variant":label,**r})
    return {"scipy":scipy.__version__,"records":records,"inputs_unchanged":True}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--example-dir",type=Path);a=p.parse_args()
    print(json.dumps(run(a.example_dir),sort_keys=True,indent=2))
