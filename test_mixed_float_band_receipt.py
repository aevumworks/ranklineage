import json,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from mixed_float_band_receipt import SCHEMA,decode,compare,review,sha


def raw(rows):return json.dumps({"schema":SCHEMA,"rows":rows},sort_keys=True).encode()


class MixedBandTests(unittest.TestCase):
    def test_all_binary16_values(self):
        # Independent field formula, all 65,536 bit patterns.
        for bits in range(65536):
            exp=(bits>>10)&31;mant=bits&1023;hexstr=f"{bits:04x}"
            if exp==31:
                with self.assertRaises(ValueError):decode("binary16",hexstr)
                continue
            sign=-1 if bits&32768 else 1
            oracle=sign*Fraction(mant if exp==0 else 1024+mant,1024)*Fraction(2)**(max(exp,1)-15)
            self.assertEqual(decode("binary16",hexstr),oracle)

    def test_cli_type_and_row_consistency(self):
        a=raw([{"id":"x","dtype":"binary64","bits":struct.pack(">d",1.0004).hex(),"rel":"0.000001","abs":"0.000000000001"},
               {"id":"y","dtype":"binary32","bits":"3f800000","rel":"0","abs":"0"}])
        pin=sha(a)
        good=[{"id":"y","dtype":"binary16","bits":"3c00"},{"id":"x","dtype":"binary64","bits":struct.pack(">d",1.0004).hex()}]
        bad=[dict(good[0]),{"id":"x","dtype":"binary16","bits":"3c00"}]
        with tempfile.TemporaryDirectory() as d:
            p,q=Path(d)/"a",Path(d)/"b";p.write_bytes(a)
            for vals,code in ((good,0),(bad,1),(good[:1],1),([dict(good[0],bits="7c00"),good[1]],2)):
                q.write_bytes(raw(vals));r=subprocess.run([sys.executable,"-S","-B","-m","mixed_float_band_receipt",str(p),str(q),"--require-approved-sha256",pin],capture_output=True)
                self.assertEqual(r.returncode,code,r.stderr)
                if code==1:self.assertEqual(json.loads(r.stdout)["rejected"][0]["approved_ordinal"],0)
            self.assertEqual(p.read_bytes(),a)
        self.assertTrue(compare(Fraction(1),Fraction(11,10),Fraction(1,10),Fraction(0)))
        self.assertFalse(compare(Fraction(1),Fraction(1101,1000),Fraction(1,10),Fraction(0)))
