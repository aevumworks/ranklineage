import json, hashlib
from itertools import product
from pathlib import Path
import unittest
from parameter_grid_receipt import grid_at,grid_size,review

class ParameterGridTests(unittest.TestCase):
    def test_enumerated_small_grids(self):
        templates=[{},{"a":[1,2]},{"b":[None,False],"a":["x","y"]},{"z":[3]}]
        for n in range(4):
            for blocks in product(templates,repeat=n):
                blocks=list(blocks)
                expected=[]
                for b in blocks:
                    keys=sorted(b)
                    expected.extend(dict(zip(keys,vs)) for vs in product(*(b[k] for k in keys)))
                self.assertEqual(grid_size(blocks),len(expected))
                for i in range(-len(expected),len(expected)):
                    self.assertEqual(grid_at(blocks,i),expected[i])
                for i in (-len(expected)-1,len(expected)):
                    with self.assertRaises(IndexError):grid_at(blocks,i)
    def test_large_grid_without_materialization(self):
        grid={f"k{i:02}":[0,1,2] for i in range(30)}
        self.assertEqual(grid_size(grid),3**30)
        self.assertEqual(grid_at(grid,-1),{k:2 for k in grid})
        self.assertEqual(grid_at(grid,-(3**30)),{k:0 for k in grid})
        with self.assertRaises(IndexError):grid_at(grid,-(3**30)-1)
    def test_literal_types_and_bad_input(self):
        self.assertFalse(review({"a":[True]},0,{"status":"returned","value":{"a":1}})["accepted"])
        self.assertTrue(review({"a":[True]},-2,{"status":"out-of-range","value":None})["accepted"])
        for grid in ({"a":[]},{"a":"xyz"},{"a":[1.0]},[{"a":[1]},None]):
            with self.assertRaises(ValueError):grid_size(grid)
        with self.assertRaises(TypeError):grid_at({"a":[1]},True)
    def test_archived_native(self):
        for tag,ver in (("180","1.8.0"),("191","1.9.1")):
            raw=(Path(__file__).parent/f"observed-parameter-grid-{tag}.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),{"180":"100a6e1c05d0bee780a20705dca7484bd017f4f5cb8cd2ee3c11ed5c0b85dcaa","191":"eb41e58162eac8f5e2c9d447b510619717595c564f500f4a1c69e24a213ce471"}[tag])
            d=json.loads(raw)
            self.assertEqual(d["sklearn"],ver)
            self.assertEqual(d["grids"],258)
            cat=d["categories"]
            self.assertEqual(sum(x["cases"] for x in cat.values()),4178)
            self.assertEqual(sum(x["wrong"] for x in cat.values()),1719)
            self.assertEqual(cat["invalid_low"]["returned_out_of_range"],510)
            for row in d["examples"]:
                r=review(row["grid"],row["index"],row["observed"])
                self.assertFalse(r["accepted"])
                self.assertEqual(r["expected"],row["expected"])
