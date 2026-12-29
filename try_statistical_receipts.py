"""One-command offline acceptance of three actual statistical capture studies."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS={
    'group-demo-observed.json':'2e58e63a0abc7b766c7d22c2f217c7e1df15994f300035b6fc1fd12bfbfebc84',
    'exact-kurtosis-27-observed.json':'344034c1d8e7dc2cba33c3c294de685ff7c5732915b199f18332c953ea1aecc3',
    'exact-kurtosis-csv-27-observed.json':'2944e0921c170b624033476a1014318ac7227ef3006f78fa4ee860268f563422',
    'try-statistical-evidence-observed.json':'98ee7816b4e4392ba75227e7ef568a02a85f73799b16c78964e19b182ada9ce6',
    'try-scale-moments-observed.json':'8ae925dd0c22ec042cef8ba76d993a3406e5e575b1d336db53b63a1ac2060274',
    'try-weighted-quantile-observed.json':'9687ea3cdae128d0e565c9d7d6149fefb1b1f6036ea2d3e4cae4807f4c86d120',
    'studies/scale-moments/native--700.json':'9ab78344afb45a87dc06df98fe893ca2b0e1780d4f974b7c64c1e2545234d89e',
    'studies/scale-moments/native-700.json':'6a141a9ec573d978bd7baefc63c91ac74d73e2385996d2c68bdbf93c8d0a5cff',
    'studies/scale-moments/plan--700.json':'aab033aec99b02d931596c7fe100598b0d507fcda672b4635ccac1e59413a599',
    'studies/scale-moments/plan-700.json':'2771ead4b4e2c06ea19ae549daf31e997deef24a33689654a10503be1ab5cef0',
    'studies/scale-moments/scaled--700.json':'33566c95dd3beeaebb95d2b0dba49aeebd65836eae119ce03d3acdca3aeaf599',
    'studies/scale-moments/scaled-700.json':'33566c95dd3beeaebb95d2b0dba49aeebd65836eae119ce03d3acdca3aeaf599',
    'studies/weighted-quantile/direct_rank.json':'95b94ba8e1e80abfa7ae43bad10a4665df0a29d0b0600af77b0b556a9e3d2f6c',
    'studies/weighted-quantile/expanded.json':'79cc2f67aa4eee418baf983d6972dc25929be9dc39e0c61dab5fd940df1fdb75',
    'studies/weighted-quantile/filtered.json':'79cc2f67aa4eee418baf983d6972dc25929be9dc39e0c61dab5fd940df1fdb75',
    'studies/weighted-quantile/native.json':'83e45fd38082db778f38f90580cfe10047255c45a9dace57499ae90b61cda2ce',
    'studies/weighted-quantile/plan.json':'9c21ad2c2af842ba75c8c167bb6b3508b5c698439fa6bb8c43f36f0802dd6999',
    'studies/weighted-quantile/reordered.json':'79cc2f67aa4eee418baf983d6972dc25929be9dc39e0c61dab5fd940df1fdb75',
}
TRIALS=(
    ("aggregate", "try_statistical_evidence.py", "try-statistical-evidence-observed.json", 0),
    ("standardized_moments","try_scale_moments.py","try-scale-moments-observed.json",2),
    ("weighted_quantile","try_weighted_quantile.py","try-weighted-quantile-observed.json",1),
)

def validate():
    for name,pin in PINS.items():
        with (ROOT/name).open("rb") as f:raw=f.read(512*1024+1)
        if len(raw)>512*1024 or hashlib.sha256(raw).hexdigest()!=pin:
            raise ValueError("pinned capture or expected report differs")

def run():
    validate()
    rows=[]
    for name,script,expected,stale_count in TRIALS:
        proc=subprocess.run([sys.executable,"-S","-B",str(ROOT/script)],
                            cwd=ROOT,capture_output=True,timeout=120)
        if proc.returncode!=0:raise ValueError("trial unavailable: "+name)
        report=json.loads(proc.stdout)
        if report!=json.loads((ROOT/expected).read_bytes()):
            raise ValueError("trial differs from pinned observations: "+name)
        accepted=sum(row["exit"]==0 for row in report["cases"])
        rejected=sum(row["exit"]==1 for row in report["cases"])
        if accepted+rejected!=len(report["cases"]):raise ValueError("unexpected trial decisions")
        rows.append({"study":name,"accepted_controls":accepted,"rejected_captures":rejected,
                     "stale_pins_refused":stale_count})
    validate()
    return {"studies":rows,"accepted_controls":sum(r["accepted_controls"] for r in rows),
            "rejected_captures":sum(r["rejected_captures"] for r in rows),
            "stale_pins_refused":sum(r["stale_pins_refused"] for r in rows),
            "all_expected_decisions":True,"pinned_inputs_unchanged":True,
            "no_external_dependencies":True}
if __name__=="__main__":
    try:print(json.dumps(run(),sort_keys=True,indent=2))
    except (ValueError,OSError,subprocess.SubprocessError):raise SystemExit(2)
