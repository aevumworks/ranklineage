"""Dependency-free replay of two actual captured regression unit checks."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PINS={"18":"1502ee3da09d0481f85c85bd9ed9a68647189a4f926d7b0891633c50621ea557",
      "191":"36ec2830bf14d5367b9de096a6ddf257a952a323d0a63fa5a97525b84a1e4ded"}
CASES=["axis0_0_default","axis0_7_default","axis0_7_low_tol","axis1_7_default","axis1_7_explicit_units"]
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":")).encode()

def run():
    out=[]
    with tempfile.TemporaryDirectory(prefix="原始 units trial ") as d:
        root=Path(d);a,b=root/"approved.json",root/"observed.json"
        for tag,pin in PINS.items():
            raw=(ROOT/f"unit-invariance-{tag}-captured.json").read_bytes()
            if sha(raw)!=pin:raise ValueError("capture digest mismatch")
            data=json.loads(raw)
            if [c["case"] for c in data["cases"]]!=CASES:raise ValueError("capture roster mismatch")
            cases=[]
            for c in data["cases"]:
                name=c["case"]
                changed={"axis0_7_default":["0","1","2"],"axis1_7_default":["0","1","3"]}.get(name,[]) if tag=="191" else []
                cases.append((name,c["plan"],c["observed"],int(bool(changed)),not changed,changed,[],False))
            good=data["cases"][0];p=good["plan"];v=good["observed"];rows=v["predictions"]
            cases.extend((
                ("reordered",p,{**v,"predictions":list(reversed(rows))},0,True,[],[],False),
                ("missing",p,{**v,"predictions":rows[:-1]},1,True,[],["3"],False),
                ("rank_only",p,{**v,"rank":1},1,False,[],[],False),
                ("wrong_pin",p,v,2,None,None,[],True)))
            for name,plan,observed,code,rank,changed,missing,wrong in cases:
                approved,received=enc(plan),enc(observed);a.write_bytes(approved);b.write_bytes(received)
                q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"unit_invariance_receipt.py"),str(a),str(b),
                                  "--plan-sha256","0"*64 if wrong else sha(approved)],capture_output=True,timeout=15)
                if q.returncode!=code or a.read_bytes()!=approved or b.read_bytes()!=received:raise ValueError("verdict or input changed")
                if code!=2:
                    r=json.loads(q.stdout)
                    if (r["rank_matches"],r["changed_ids"],r["missing_ids"])!=(rank,changed,missing):raise ValueError("incorrect findings")
                out.append({"sklearn":data["sklearn"],"case":name,"exit":code,"rank_matches":rank,"changed_ids":changed})
    return {"versions":2,"model_fits_this_run":0,"files_unchanged":True,"cases":out}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
