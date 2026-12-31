"""Compare native pandas VariableOffsetWindowIndexer with independent receipt."""
from datetime import date, timedelta
from itertools import product
import json
import pandas as pd
from pandas.api.indexers import VariableOffsetWindowIndexer
from business_window_receipt import expected, review

def replay():
    counts, examples = {}, []
    for start,length,gap,reverse,offset,closed in product(
            (date(2020,1,6),date(2020,1,10)),(3,9),(1,2),(False,True),(1,2,3),
            ("left","right","both","neither")):
        dates = [start+timedelta(days=i*gap) for i in range(length)]
        if reverse:
            dates.reverse()
        values = [2**i for i in range(length)]
        direction = "desc" if reverse else "asc"
        rows = [{"id":str(i),"date":d.isoformat(),"value":v} for i,(d,v) in enumerate(zip(dates,values))]
        plan = {"direction":direction,"business_days":offset,"closed":closed,"rows":rows}
        index = pd.DatetimeIndex(dates)
        series = pd.Series(values,index=index)
        window = VariableOffsetWindowIndexer(index=index,offset=pd.offsets.BusinessDay(offset))
        raw = series.rolling(window,closed=closed,min_periods=0).sum().tolist()
        if any(not x.is_integer() for x in raw):
            raise ValueError("nonintegral result on exact small fixture")
        actual = [{"id":str(i),"sum":int(x)} for i,x in enumerate(raw)]
        receipt = review(plan,actual)
        c = counts.setdefault(direction+"/"+closed,{"cases":0,"rows":0,"wrong_cases":0,"wrong_rows":0})
        c["cases"]+=1
        c["rows"]+=length
        c["wrong_cases"]+=not receipt["matched"]
        c["wrong_rows"]+=len(receipt["wrong_sum_ids"])
        if not receipt["matched"] and len(examples)<4:
            examples.append({"plan":plan,"actual":actual,"expected":expected(plan)})
    return {"pandas":pd.__version__,"counts":counts,"examples":examples}
if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
