"""Run actual statsmodels beta intervals on invented counts."""
import json
from pathlib import Path
import statsmodels
from statsmodels.stats.proportion import proportion_confint
from binomial_interval_receipt import receipt

def run():
    plan, native, control = {}, {}, {}
    for n in (1, 5, 12, 32, 100):
        for k in sorted({0, 1, n//2, n-1, n}):
            for alpha in ("0.05", "0.2"):
                for side in ("larger", "smaller"):
                    name = f"{k}/{n}:{alpha}:{side}"
                    case = dict(count=k, nobs=n, alpha=alpha, alternative=side, method="beta")
                    plan[name] = case
                    bounds = proportion_confint(k,n,alpha=float(alpha),method="beta",alternative=side)
                    native[name] = [float(x) for x in bounds]
                    # Two-sided beta at double alpha has the corresponding one-sided bound.
                    low, high = proportion_confint(k,n,alpha=2*float(alpha),method="beta")
                    control[name] = [float(low),1.0] if side=="larger" else [0.0,float(high)]
    for group in (native, control):
        print(sum(receipt(c["count"],c["nobs"],c["alpha"],c["alternative"],group[name])["accepted"]
                  for name,c in plan.items()),len(plan))
    return {"version": statsmodels.__version__, "plan": plan, "native": native, "control": control}

if __name__ == "__main__":
    import sys
    Path(sys.argv[1]).write_text(json.dumps(run(),indent=2,sort_keys=True)+"\n",encoding="utf-8")
