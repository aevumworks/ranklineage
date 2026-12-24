import unittest
from fractions import Fraction as F

from weight_regions import regions, score, assess
from rankdiff import load_rows
from io import StringIO


def contains(polygon, point):
    """Independent geometric membership oracle including segments/points."""
    if not polygon:
        return False
    if len(polygon)==1:
        return polygon[0]==point
    def cross(a,b):
        return (b[0]-a[0])*(point[1]-a[1])-(b[1]-a[1])*(point[0]-a[0])
    if len(polygon)==2:
        a,b=polygon
        return cross(a,b)==0 and all(min(x,y)<=z<=max(x,y) for x,y,z in zip(a,b,point))
    signs=[cross(a,b) for a,b in zip(polygon,polygon[1:]+polygon[:1])]
    if all(x==0 for x in signs):
        return all(min(p[i] for p in polygon)<=point[i]<=max(p[i] for p in polygon) for i in (0,1))
    return all(x>=0 for x in signs) or all(x<=0 for x in signs)


def verify_lattice(means, subdivisions):
    r=regions(means)
    count=0
    for i in range(subdivisions+1):
        for j in range(subdivisions+1-i):
            p=(F(i,subdivisions),F(j,subdivisions))
            direct={m:score(v,p) for m,v in means.items()}
            expected={m for m,v in direct.items() if v==max(direct.values())}
            got={m for ms,poly,_ in r if contains(poly,p) for m in ms}
            if got!=expected:
                raise AssertionError((p,got,expected))
            count+=1
    return count


class WeightRegionTests(unittest.TestCase):
    def test_equal_stage_extremes_identical_group_and_dominated(self):
        means={"a":(1,0,0),"a2":(1,0,0),"b":(0,1,0),"c":(0,0,1),"none":(0,0,0)}
        r={tuple(m):(p,a) for m,p,a in regions(means)}
        self.assertEqual(r[("a","a2")][1], F(1,3))
        self.assertEqual(r[("b",)][1], F(1,3))
        self.assertEqual(r[("c",)][1], F(1,3))
        self.assertEqual(r[("none",)],([],F(0)))
        self.assertEqual(verify_lattice(means,24),325)

    def test_boundary_only_and_zero_area_point(self):
        means={"a":(2,0,0),"b":(0,2,0),"c":(0,0,2),"line":(1,1,0),"point":(F(2,3),)*3}
        r={tuple(m):(p,a) for m,p,a in regions(means)}
        self.assertTrue(r[("line",)][0])
        self.assertEqual(r[("line",)][1],0)
        self.assertEqual(r[("point",)],([(F(1,3),F(1,3))],F(0)))
        self.assertEqual(verify_lattice(means,24),325)

    def test_single_model_entire_simplex_and_invalid_dimension(self):
        self.assertEqual(regions({"one":(2,3,1)})[0][2],F(1))
        with self.assertRaises(ValueError): regions({"one":(1,2)})
        with self.assertRaises(ValueError): regions({})

    def test_csv_design_and_equal_weight(self):
        text="model,stage,phase,episode,warmup_ticks,score\n"
        for m,v in (("a",[4,3,2]),("b",[0,4,1])):
            for s,x in enumerate(v):
                text+=f"{m},{s},blind,0,0,{x}\n"
        r=assess(load_rows(StringIO(text)),"blind")
        self.assertEqual(r["equal_weight_winners"],["a"])
        self.assertEqual(r["stages"],["0","1","2"])
