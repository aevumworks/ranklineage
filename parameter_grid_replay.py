"""Actual sklearn ParameterGrid indexing against an independent bounded oracle."""
import json
from itertools import product
from parameter_grid_receipt import grid_size,review

def roster(blocks):
    for b in blocks:
        keys=sorted(b)
        for vals in product(*(b[k] for k in keys)):yield dict(zip(keys,vals))

def replay():
    import sklearn
    from sklearn.model_selection import ParameterGrid
    templates=({},{"z":[0]},{"a":[0,1]},{"b":[False,True],"a":["x","y"]},{"v":[None,1,2]},{"m":[2],"k":["q","r"]})
    totals={key:{"cases":0,"wrong":0,"returned_out_of_range":0} for key in ("positive","negative","invalid_low","invalid_high")}
    samples=[]
    grids=0
    for length in (1,2,3):
        for combo in product(templates,repeat=length):
            grid=list(combo)
            expected=list(roster(grid))
            native=ParameterGrid(grid)
            if list(native)!=expected or len(native)!=grid_size(grid):
                raise AssertionError("native iteration mismatch")
            grids+=1
            n=len(expected)
            for i in range(-n-2,n+2):
                category="invalid_low" if i<-n else "invalid_high" if i>=n else "negative" if i<0 else "positive"
                try: result={"status":"returned","value":native[i]}
                except IndexError:result={"status":"out-of-range","value":None}
                try: oracle={"status":"returned","value":expected[i]}
                except IndexError:oracle={"status":"out-of-range","value":None}
                r=review(grid,i,result)
                if r["expected"]!=oracle:raise AssertionError("mixed radix versus enumerated oracle")
                t=totals[category]
                t["cases"]+=1;t["wrong"]+=not r["accepted"]
                t["returned_out_of_range"]+=oracle["status"]=="out-of-range" and result["status"]=="returned"
                if not r["accepted"] and len(samples)<8:
                    samples.append({"grid":grid,"index":i,"expected":oracle,"observed":result})
    return {"sklearn":sklearn.__version__,"grids":grids,"categories":totals,"examples":samples}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
