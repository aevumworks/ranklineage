"""Compare a trusted prior probability table implementation with this checkout."""
import importlib.util,sys,pathlib,tracemalloc,time,json,hashlib
sys.path.insert(0,str(pathlib.Path.cwd()))
spec=importlib.util.spec_from_file_location("old",sys.argv[1]);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
from class_probability_receipt import compare
def data(n,m,diverse):
 c=[str(i) for i in range(m)];rows=[];rev=[]
 for i in range(n):
  if diverse:
   # two distinct probabilities per row; exact sum; 62 repeated zeros.
   v=[str(i+1)+"/"+str(n+1),str(n-i)+"/"+str(n+1)]+["0"]*(m-2)
  else:
   q=i%m;v=["0"]*m;v[q]="1/2";v[(q+1)%m]="1/2"
  rows.append(dict(id=str(i),probabilities=v));rev.append(dict(id=str(i),probabilities=list(reversed(v))))
 return dict(classes=c,rows=rows),dict(classes=list(reversed(c)),rows=list(reversed(rev)))
def measure(fn,a,b):
 tracemalloc.start();t=time.perf_counter();r=fn(a,b);elapsed=time.perf_counter()-t;peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop();return r,elapsed,peak
for diverse in (False,True):
 a,b=data(10000,64,diverse)
 x,t,p=measure(old.compare,a,b);y,u,q=measure(compare,a,b);assert x==y
 print(json.dumps(dict(diverse=diverse,old_seconds=t,new_seconds=u,old_bytes=p,new_bytes=q,sha256=hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest())),flush=True)
