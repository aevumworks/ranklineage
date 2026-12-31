"""Capture one fixed held-out public regression roster for offline replay."""
import json
import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.model_selection import train_test_split
from sklearn.linear_model import Ridge
from sklearn.dummy import DummyRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import mean_absolute_percentage_error

def capture():
    X,y=load_diabetes(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.25,random_state=3)
    model={"ridge":Ridge(alpha=.1),"knn":KNeighborsRegressor(n_neighbors=5),"median":DummyRegressor(strategy="median")}
    truth=[{"id":str(i),"value":str(int(y[i]))} for i in test]
    observations=[];native={}
    for name,e in model.items():
        pred=e.fit(X[train],y[train]).predict(X[test])
        rows=[{"id":str(i),"value":f"{v:.8f}"} for i,v in zip(test,pred)]
        observations.append({"model":name,"rows":rows})
        b=np.asarray([float(r["value"]) for r in rows]);a=y[test]
        native[name]={"mape_nonzero":format(mean_absolute_percentage_error(a,b),".6f"),
                      "wape_all":format(np.abs(a-b).sum()/np.abs(a).sum(),".6f")}
    return {"seed":3,"truth":truth,"models":list(model),"observations":observations,"native":native}
if __name__=="__main__":print(json.dumps(capture(),sort_keys=True,separators=(",",":")))
