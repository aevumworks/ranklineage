import importlib.util,json,math,random,time,statistics,sys,hashlib
from pathlib import Path
from scale_moments_receipt import reference
if hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()!="5c7759e604e516d8de3311e14d35badb15309a8cfc6f6adc320bb13619a30a5d":
    raise ValueError("unapproved prior implementation")
spec=importlib.util.spec_from_file_location("old",sys.argv[1]);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
rng=random.Random(1829)
def normalized(values):
    return {k:[v.hex() for v in x] if isinstance(x,list) else x.hex() for k,x in values.items()}
patterns=[]
for n in (2,3,8,31,128,512,4096):
 for _ in range(12 if n<4096 else 2):
    vals=[math.ldexp(rng.uniform(-1,1),rng.randrange(-1020,1020)) for i in range(n)]
    if len(set(vals))>1:patterns.append(vals)
for n in (3,8,64,4096):
    patterns.append([math.ldexp(float(i%7-3),-1074) for i in range(n)])
    patterns.append([math.nextafter(1.0,2.0) if i%2 else 1.0 for i in range(n)])
for v in patterns:
 assert normalized(reference(v))==normalized(old.reference(v))
rows=[]
for label,v in [('ordinary',[rng.random()*2-1 for _ in range(4096)]),
                ('mixed-exponent',patterns[-10]),('subnormal',patterns[-2])]:
 if len(v)!=4096:
    v=(v*(4096//len(v)+1))[:4096]
 times={}
 for name,fn in [('baseline',old.reference),('integer',reference)]:
    t=[]
    for _ in range(3):
     start=time.perf_counter();r=fn(v);t.append(time.perf_counter()-start)
    times[name]=statistics.median(t)
 assert normalized(reference(v))==normalized(old.reference(v))
 rows.append(dict(case=label,count=len(v),seconds=times,ratio=times['baseline']/times['integer']))
print(json.dumps(dict(parity_vectors=len(patterns),parity_inputs=sum(map(len,patterns)),benchmark=rows),sort_keys=True))
