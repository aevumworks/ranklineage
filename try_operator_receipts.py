"""Try actual captured ONNX operator differences offline, no package installation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
CAPTURE_SHA="3cdeeeba86a2761b0b4ad9f60d867e7af2e717bfa6a8c0f7e537d3a3f8a551ae"
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode("utf8")
def replay():
    source=ROOT/"operator-demo-captured.json";raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CAPTURE_SHA:raise ValueError("capture pin")
    recorded=json.loads(raw);results=[]
    with tempfile.TemporaryDirectory(prefix="operator-receipt-") as d:
        work=Path(d)
        for case in recorded["cases"]:
            plan=enc(case["plan"]);pp=work/"plan.json";pp.write_bytes(plan)
            for engine,output in sorted(case["outputs"].items()):
                if output["status"]=="unavailable":
                    results.append({"case":case["case"],"engine":engine,"status":"unavailable"})
                    continue
                is_pool=case["kind"]=="pool"
                if is_pool and output["shape"]!=[1,1,2]:raise ValueError("pool fixture output shape")
                observed=output["values"] if is_pool else {"shape":output["shape"],"values":output["values"]}
                op=work/"observed.json";op.write_bytes(enc(observed))
                command=[sys.executable,"-I","-S",str(ROOT/("average_pool_receipt.py" if is_pool else "causal_mask_receipt.py")),str(pp),str(op),
                         "--plan-sha256",hashlib.sha256(plan).hexdigest()]
                if not is_pool:command.append("--uniform-output")
                # Python -I removes script directory from sys.path. Run in a clean subprocess
                # with the known project directory only, without site packages or user paths.
                command=[sys.executable,"-I","-S","-c",
                         "import sys,runpy;sys.path.insert(0,sys.argv.pop(1));p=sys.argv.pop(1);sys.argv[0]=p;runpy.run_path(p,run_name='__main__')",
                         str(ROOT),*command[3:]]
                result=subprocess.run(command,cwd=work,capture_output=True,text=True,timeout=20)
                intended=1 if engine=="reference" and case["case"] in ("pool-ceil-only","attention-broadcast") else 0
                if result.returncode!=intended:raise ValueError("operator verdict changed")
                r=json.loads(result.stdout)
                if r["matched"]!=(intended==0):raise ValueError("inconsistent receipt")
                results.append({"case":case["case"],"engine":engine,"status":"matched" if intended==0 else "different","receipt":r})
    if source.read_bytes()!=raw:raise ValueError("capture modified")
    return {"demo_ok":True,"capture_sha256":CAPTURE_SHA,"cases":results}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
