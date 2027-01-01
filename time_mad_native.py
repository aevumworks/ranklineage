"""Native DuckDB time MAD comparison on invented same-reference-day clocks."""
import json
from datetime import timedelta
from fractions import Fraction
import duckdb
from time_mad_receipt import receipt
from statistics import median
from datetime import time

def micros(td):
    return (td.days*86400+td.seconds)*1000000+td.microseconds

def independent(xs):
    ticks=[]
    for v in xs:
        if v is None: continue
        t=time.fromisoformat(v)
        ticks.append(Fraction((t.hour*3600+t.minute*60+t.second)*1000000+t.microsecond-micros(t.utcoffset())))
    center=median(ticks)
    return median(abs(t-center) for t in ticks)

def replay():
    c=duckdb.connect()
    cases=[]
    sequences=[
        ['10:00:00','11:00:00','13:00:00'],
        ['10:00:00.000001','10:00:00.000002','10:00:00.000005','10:00:00.000010'],
        ['10:00:00','10:00:00','10:00:00'],
        ['10:00:00.999999','10:00:01','10:00:01.000001'],
        ['08:15:00','09:30:00','12:30:00','16:00:00'],
        ['05:30:00','10:00:00','10:00:00','14:59:59','18:00:00']
    ]
    offsets=[['+00:00'],['+01:00'],['-03:30'],['+00:00','+01:00','+02:00'],['+05:30','-03:30','+00:00']]
    try:
      for seq in sequences:
       for off in offsets:
        for missing in [False,True]:
          values=[v+off[i%len(off)] for i,v in enumerate(seq)]
          if missing: values.insert(1,None)
          expected=independent(values)
          assert Fraction(receipt(values)['mad_us'])==expected
          c.execute('create or replace temp table clocks(t timetz)')
          c.executemany('insert into clocks values (cast(? as timetz))',[(v,) for v in values])
          direct, projected, cnt=c.execute("""select mad(t), mad(
              cast(date_part('hour',t) as bigint)*3600000000 +
              cast(date_part('minute',t) as bigint)*60000000 +
              cast(date_part('microseconds',t) as bigint) -
              cast(date_part('timezone',t) as bigint)*1000000), count(t)
              from clocks""").fetchone()
          assert Fraction(projected)==expected
          cases.append({"clocks":values,"native_us":micros(direct),"projected_us":str(Fraction(projected)),
                        "expected_us":str(expected),"count":cnt})
    finally: c.close()
    return {"duckdb":duckdb.__version__,"cases":cases}

if __name__=='__main__': print(json.dumps(replay(),indent=2))
