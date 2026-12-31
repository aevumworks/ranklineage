"""Actual sklearn and NumPy evaluation on synthetic heterogeneous forecasts."""
import json,math
from fractions import Fraction
import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.model_selection import train_test_split
from sklearn.linear_model import Ridge
from sklearn.dummy import DummyRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import mean_absolute_percentage_error
from percentage_error_receipt import evaluate

def rows(values):return [{"id":str(i),"value":str(v)} for i,v in enumerate(values)]
def run():
    cases=[]
    for scale in (10,100,1000,10000):
        for floor in (1,10,100):
            y=[0,1,scale,scale];pred={"A":[0,1,scale+scale//5,scale+scale//5],"B":[0,2,scale,scale],"C":[2,1,scale,scale]}
            plan={"truth":rows(y),"models":list(pred),"metric":"wape_all","floor":str(floor)}
            exact=evaluate(plan,[{"model":m,"rows":rows(p)} for m,p in pred.items()])
            actual={}
            a=np.asarray(y,dtype=np.float64);eligible=a!=0
            for m,p in pred.items():
                b=np.asarray(p,dtype=np.float64)
                native={"mape_nonzero":mean_absolute_percentage_error(a[eligible],b[eligible]),
                        "mape_floor":np.mean(np.abs(b-a)/np.maximum(np.abs(a),floor)),
                        "wape_all":np.sum(np.abs(b-a))/np.sum(np.abs(a))}
                if not all(math.isclose(float(Fraction(exact["scores"][m][k])),v,rel_tol=1e-14,abs_tol=1e-15) for k,v in native.items()):
                    raise ValueError("native and exact metric disagree")
                actual[m]=native
            cases.append({"scale":scale,"floor":floor,"winners":exact["winners"],"scores":exact["scores"],"native_comparisons":9,
                          "nonzero_vs_wape_differ":exact["winners"]["mape_nonzero"]!=exact["winners"]["wape_all"]})
    native_data=[];X,y=load_diabetes(return_X_y=True)
    for seed in (3,11,42,55):
        train,test=train_test_split(np.arange(len(y)),test_size=.25,random_state=seed)
        truth=[{"id":str(i),"value":str(int(y[i]))} for i in test]
        estimators={"ridge":Ridge(alpha=.1),"knn":KNeighborsRegressor(n_neighbors=5),"median":DummyRegressor(strategy="median")}
        observations=[]
        for m,e in estimators.items():
            pred=e.fit(X[train],y[train]).predict(X[test])
            observations.append({"model":m,"rows":[{"id":str(i),"value":f"{v:.8f}"} for i,v in zip(test,pred)]})
        result=evaluate({"truth":truth,"models":list(estimators),"metric":"wape_all","floor":"1"},observations)
        values={}
        for item in observations:
            m=item["model"];b=np.asarray([float(r["value"]) for r in item["rows"]]);a=y[test]
            scores={"mape_nonzero":mean_absolute_percentage_error(a,b),"wape_all":np.abs(a-b).sum()/np.abs(a).sum()}
            if not all(math.isclose(float(Fraction(result["scores"][m][k])),v,rel_tol=1e-14,abs_tol=1e-15) for k,v in scores.items()):
                raise ValueError("captured prediction comparison differs")
            values[m]={k:format(v,".6f") for k,v in scores.items()}
        native_data.append({"seed":seed,"test_rows":len(test),"scores":values,
             "mape_winners":result["winners"]["mape_nonzero"],"wape_winners":result["winners"]["wape_all"]})
    return {"cases":cases,"native_comparisons":sum(c["native_comparisons"] for c in cases),"winner_differences":sum(c["nonzero_vs_wape_differ"] for c in cases),
            "native_dataset":native_data,"native_dataset_comparisons":6*len(native_data),"native_dataset_winner_differences":sum(x["mape_winners"]!=x["wape_winners"] for x in native_data)}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
