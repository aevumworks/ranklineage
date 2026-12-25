import copy
import json
from pathlib import Path
from fractions import Fraction as Q
import unittest
from xml.etree import ElementTree as ET

from swe_repo_mix_figure import render

ROOT=Path(__file__).parent
NS={"s":"http://www.w3.org/2000/svg"}


class SweRepoMixFigureTests(unittest.TestCase):
    def setUp(self):
        self.report=json.loads((ROOT/"swe-repo-mix-observed.json").read_text())

    def test_exact_chart_regions_and_labels(self):
        svg=render(self.report)
        self.assertEqual(svg,(ROOT/"docs/swe-repo-mix.svg").read_text())
        root=ET.fromstring(svg)
        self.assertEqual(root.get("role"),"img")
        self.assertIn("not a probability",root.find("s:desc",NS).text.lower())
        bars=[n for n in root.findall(".//s:rect",NS) if n.get("data-lower")]
        self.assertEqual(len(bars),6)
        for scope, intervals in [((Q(0),Q(1)),bars[:3]),((Q(35,100),Q(52,100)),bars[3:])]:
            low,high=scope
            previous=low
            for b in intervals:
                a,z=Q(b.get("data-lower")),Q(b.get("data-upper"))
                self.assertEqual(a,previous)
                expected=Q(832)*(z-a)/(high-low)
                self.assertAlmostEqual(float(b.get("width")),float(expected),places=4)
                self.assertAlmostEqual(float(b.get("x")),float(64+832*(a-low)/(high-low)),places=4)
                previous=z
            self.assertEqual(previous,high)

    def test_unexpected_tie_or_observed_weight_is_refused(self):
        broken=copy.deepcopy(self.report)
        broken["focus_weight_regions"]["boundary_winners"][-1]["winners"]=[]
        with self.assertRaises(ValueError):render(broken)
        broken=copy.deepcopy(self.report)
        broken["observed_focus_weight"]="2/5"
        with self.assertRaises(ValueError):render(broken)
