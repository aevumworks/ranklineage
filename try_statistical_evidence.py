"""No-install trial of actual captured incorrect and correct aggregate results."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
PINS={
    "group-demo-observed.json":"2e58e63a0abc7b766c7d22c2f217c7e1df15994f300035b6fc1fd12bfbfebc84",
    "exact-kurtosis-27-observed.json":"344034c1d8e7dc2cba33c3c294de685ff7c5732915b199f18332c953ea1aecc3",
    "exact-kurtosis-csv-27-observed.json":"2944e0921c170b624033476a1014318ac7227ef3006f78fa4ee860268f563422",
}

def sha(raw):return hashlib.sha256(raw).hexdigest()

def fixture(name):
    raw=(ROOT/name).read_bytes()
    if sha(raw)!=PINS[name]:raise ValueError("captured fixture digest mismatch")
    return json.loads(raw)

def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

def run(large_csv=False):
    group=fixture("group-demo-observed.json")
    series=fixture("exact-kurtosis-27-observed.json")
    csv=fixture("exact-kurtosis-csv-27-observed.json")
    rows=[]
    with tempfile.TemporaryDirectory(prefix="statistical-evidence-trial-") as d:
        root=Path(d);plan=root/"approved.json";observed=root/"observed.json"
        def check(label,script,approved,received,expected,extra=()):
            before,after=enc(approved),enc(received)
            plan.write_bytes(before);observed.write_bytes(after)
            p=subprocess.run([sys.executable,"-S","-B",str(ROOT/script),str(plan),str(observed),
                              "--require-approved-sha256",sha(before),*extra],capture_output=True,timeout=120)
            if p.returncode!=expected:raise ValueError("unexpected CLI verdict: "+label)
            r=json.loads(p.stdout)
            if r["matched"]!=(expected==0) or plan.read_bytes()!=before or observed.read_bytes()!=after:
                raise ValueError("verdict or read-only boundary mismatch")
            rows.append({"case":label,"exit":p.returncode,"verdict":"pass" if r["matched"] else "reject"})
        check("native_grouped_undersized","group_min_count_receipt.py",group["approved"],group["native_grouped"],1)
        check("native_scalar_control","group_min_count_receipt.py",group["approved"],group["native_scalar"],0)
        n=2**21
        plan_range={"segments":[{"start":0,"step":1,"count":n}],"absolute_tolerance":"1e-9"}
        selected={r["layout"]:r for r in series["rows"] if r["count"]==n}
        for layout,code in (("contiguous",0),("halves",1),("interleaved",0)):
            check("native_range_"+layout,"exact_kurtosis_receipt.py",plan_range,
                  {"count":n,"value":selected[layout]["native"]},code)
        # Optional real file scale: write only inside our disposable directory.
        if large_csv:
            source=root/"readings.csv";digest=hashlib.sha256()
            with source.open("xb") as f:
                def emit(raw):
                    f.write(raw);digest.update(raw)
                emit(b"id,score\n")
                for i in range(n):emit(f"{i},{i%127-63+(1000 if i>=n//2 else 0)}\n".encode("ascii"))
            source_pin=csv["source"]["source_sha256"]
            if digest.hexdigest()!=source_pin:raise ValueError("generated CSV differs from captured experiment")
            plan_csv={"source_sha256":source_pin,"column":"score","null_policy":"reject_empty","absolute_tolerance":"1e-9"}
            for row in csv["native"]:
                check("native_csv_"+row["layout"],"exact_kurtosis_receipt.py",plan_csv,
                      {"count":n,"value":row["native"]},0 if row["layout"]=="contiguous" else 1,
                      ("--source-csv",str(source)))
            with source.open("rb") as f:
                h=hashlib.sha256()
                for chunk in iter(lambda:f.read(65536),b""):h.update(chunk)
            if h.hexdigest()!=source_pin:raise ValueError("source changed")
    return {"scope":"captured_native_no_install_acceptance_trial","large_csv":large_csv,
            "cli_invocations":len(rows),"cases":rows}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--large-csv",action="store_true")
    args=p.parse_args()
    try:print(json.dumps(run(args.large_csv),sort_keys=True,indent=2))
    except (ValueError,OSError,subprocess.SubprocessError):p.exit(2,"statistical evidence trial unavailable\n")
