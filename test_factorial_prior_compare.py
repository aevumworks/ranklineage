import copy,hashlib,json,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
from factorial_prior_compare import compare
from build_factorial_prior_kit import build
D=Path(__file__).with_name("factorial-prior-demo")
PINS={'report.json': '80ddd46bd2ff8c2c783ec9efed10a847b76a4476353f7c87a6e864c7d2070bab', 'factorial-prior.pyz': '6edb617e50372831574860947b586a590779f0d9bbca82010be7a46e81321725', 'approved.json': 'e255f278eb77a0f6dbe272f89e5a8946fb809d2b6f6738bcc1f56d7cb4660ebc'}

def independent(p,prior):
    # Small authorized demo only: independent replicated population means.
    expanded=[]
    for row in p["rows"]:
        count=1
        for axis,key in zip(p["axes"],row["levels"]):
            count*=prior["weights"][axis["name"]][axis["levels"].index(key)]
        expanded.extend([(tuple(row["levels"]),Fraction(row["value"]))]*count)
    n=len(expanded);mean=sum(v for _,v in expanded)/n
    var=sum((v-mean)**2 for _,v in expanded)/n
    out=[]
    for i,axis in enumerate(p["axes"]):
        def eq(partial):
            groups={}
            for key,y in expanded:groups.setdefault(partial(key),[]).append(y)
            return sum(Fraction(len(g),n)*(sum(g)/len(g)-mean)**2 for g in groups.values())/var
        out.append(dict(axis=axis["name"],first=str(eq(lambda k:k[i])),total=str(1-eq(lambda k:k[:i]+k[i+1:]))))
    return out

class PriorTests(unittest.TestCase):
    def test_demo_and_independent_oracle(self):
        p=json.loads((D/"approved.json").read_bytes());r=compare(p)
        self.assertEqual(sum(x["status"]=="strict-reversal" for x in r["pairs"]),4)
        for a,b in zip(r["priors"],p["priors"]):self.assertEqual(a["indices"],independent(p,b))
        p["rows"].reverse();self.assertEqual(compare(p),r)
    def test_ties_and_invalid(self):
        p=json.loads((D/"approved.json").read_bytes())
        q=copy.deepcopy(p)
        q["priors"][1]["weights"].pop("A")
        with self.assertRaises(ValueError):compare(q)
        q=copy.deepcopy(p);q["priors"][1]["id"]=q["priors"][0]["id"]
        with self.assertRaises(ValueError):compare(q)
        q=copy.deepcopy(p)
        q["priors"]=[dict(id="same",weights=dict(A=[1,1],B=[1,1],C=[1,1])),
                     dict(id="rare",weights=dict(A=[10,1],B=[1,1],C=[1,1]))]
        for row in q["rows"]:row["value"]=int(row["levels"][0])+int(row["levels"][1])
        r=compare(q)
        pair=next(x for x in r["pairs"] if x["metric"]=="first" and x["left"]=="A" and x["right"]=="B")
        self.assertEqual(pair["status"],"tie-sensitive")
    def test_portable_exact_bytes_and_pin(self):
        for name,digest in PINS.items():self.assertEqual(hashlib.sha256((D/name).read_bytes()).hexdigest(),digest)
        with tempfile.TemporaryDirectory() as work:
            work=Path(work);kit=work/"kit.pyz";build(kit)
            self.assertEqual(kit.read_bytes(),(D/"factorial-prior.pyz").read_bytes())
            approved=(D/"approved.json").read_bytes();plan=work/"approved.json";plan.write_bytes(approved)
            digest=hashlib.sha256(approved).hexdigest()
            r=subprocess.run([sys.executable,"-S","-B",str(kit),str(plan),"--sha256",digest],cwd=work,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout),json.loads((D/"report.json").read_bytes()))
            r=subprocess.run([sys.executable,"-S","-B",str(kit),str(plan),"--sha256","0"*64],cwd=work,capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertFalse(json.loads(r.stdout)["accepted"])
            self.assertEqual(plan.read_bytes(),approved)
