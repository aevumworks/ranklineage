import hashlib,json,tempfile,unittest
from fractions import Fraction
from pathlib import Path
from odd_root_interval import solve,contains,main

class OddRootTest(unittest.TestCase):
    def test_branch_boundary(self):
        self.assertEqual(solve(3,"1",">","principal-real-domain"),{"empty":False,"lower":"0","upper":None,"lower_closed":True,"upper_closed":False})
        self.assertEqual(solve(3,"1",">","real")["lower"],"-1")
        self.assertEqual(solve(5,"0","<=","principal-real-domain"),{"empty":False,"lower":"0","upper":"0","lower_closed":True,"upper_closed":True})
        self.assertEqual(solve(5,"1","<=","principal-real-domain"),{"empty":True})
        self.assertEqual(solve(3,"-1/2",">=","real")["lower"],"1/8")
    def test_exact_witness_family(self):
        for n in (3,5,7,31):
            for c in ("-3/2","0","1/2","2"):
                for op in (">",">=","<","<="):
                    for branch in ("real","principal-real-domain"):
                        spec=solve(n,c,op,branch)
                        for i in range(-12,13):
                            y=Fraction(i,4);v=y+Fraction(c)
                            expected={">":v>0,">=":v>=0,"<":v<0,"<=":v<=0}[op]
                            if branch=="principal-real-domain" and y<0:expected=False
                            self.assertEqual(contains(spec,y**n),expected)
    def test_refused_and_cli(self):
        for args in ((2,"1",">","real"),(3,"0.5",">","real"),(3,"1","=","real"),(3,"1",">","complex")):
            with self.assertRaises(ValueError):solve(*args)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plan";raw=json.dumps({"degree":3,"offset":"1","op":">","branch":"real"}).encode();p.write_bytes(raw)
            self.assertEqual(main([str(p),"--plan-sha256",hashlib.sha256(raw).hexdigest()]),0)
            self.assertEqual(main([str(p),"--plan-sha256","0"*64]),2)
            self.assertEqual(p.read_bytes(),raw)
