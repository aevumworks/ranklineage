"""No-install receipt over actual native binary capture files."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    directory=ROOT/"studies/weighted-quantile";plan=directory/"plan.json"
    raw=plan.read_bytes();pin=hashlib.sha256(raw).hexdigest();rows=[]
    for case,wanted in (("native",[1,2]),("reordered",[2]),("filtered",[2]),("expanded",[2]),("direct_rank",[])):
        capture=directory/(case+".json");before=capture.read_bytes()
        command=[sys.executable,"-S","-B","-m","weighted_quantile_receipt",str(plan),str(capture),"--plan-sha256",pin]
        p=subprocess.run(command,cwd=ROOT,capture_output=True,timeout=15)
        if p.returncode!=int(bool(wanted)):raise ValueError("unexpected receipt")
        r=json.loads(p.stdout)
        if r["mismatch_indices"]!=wanted or r["capture_sha256"]!=hashlib.sha256(before).hexdigest():
            raise ValueError("unexpected observation")
        if plan.read_bytes()!=raw or capture.read_bytes()!=before:raise ValueError("source modified")
        rows.append({"case":case,"exit":p.returncode,"mismatch_indices":wanted})
    wrong=subprocess.run(command[:-1]+["0"*64],cwd=ROOT,capture_output=True,timeout=15)
    if wrong.returncode!=2 or wrong.stdout:raise ValueError("stale approval accepted")
    return {"cases":rows,"stale_pin_refused":True,"unchanged_inputs":True}
if __name__=="__main__":print(json.dumps(main(),sort_keys=True))
