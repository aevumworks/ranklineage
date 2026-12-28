import unittest
from batch_gain_receipt import evaluate


class GainTests(unittest.TestCase):
    def test_exact_boundary_grid(self):
        for k in range(91,1001):
            b={"samples":2,"input_tokens":400,"output_tokens":77,"wall_ms":11*k}
            for delta in (-1,0,1):
                t=dict(b,wall_ms=10*k+delta)
                got=evaluate(b,t)
                self.assertEqual(got["reaches_gain"],delta<=0)
    def test_comparability_and_decimal_contract(self):
        b={"samples":2,"input_tokens":400,"output_tokens":64,"wall_ms":1000}
        self.assertTrue(evaluate(b,dict(b,wall_ms=500),"2.0")["reaches_gain"])
        for t in (dict(b,output_tokens=63),dict(b,input_tokens=0),dict(b,wall_ms=0),dict(b,samples=True)):
            with self.assertRaises(ValueError):evaluate(b,t)
        with self.assertRaises(ValueError):evaluate(b,b,1.1)
