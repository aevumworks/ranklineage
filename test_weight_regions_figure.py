import copy
from fractions import Fraction as F
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from weight_regions_figure import render,project

ROOT=Path(__file__).parent
NS="{http://www.w3.org/2000/svg}"


class WeightFigureTests(unittest.TestCase):
    def test_published_svg_is_exact_and_vertices_match(self):
        data=json.loads((ROOT/"playbench-weight-regions-observed.json").read_text())
        svg=render(data)
        self.assertEqual(svg,(ROOT/"docs/playbench-weight-regions.svg").read_text())
        root=ET.fromstring(svg)
        self.assertEqual(root.attrib["role"],"img")
        self.assertIn("not win probabilities",root.find(NS+"desc").text)
        regions={r["models"][0]:r for r in data["regions"] if F(r["simplex_area_share"])>0}
        polygons=[p for p in root.iter(NS+"polygon") if "data-model" in p.attrib]
        self.assertEqual(len(polygons),len(regions))
        for p in polygons:
            ref=regions[p.attrib["data-model"]]
            projected=[project(tuple(F(x) for x in v)) for v in ref["vertices"]]
            self.assertEqual(p.attrib["points"]," ".join(f"{x:.5f},{y:.5f}" for x,y in projected))
        changed=copy.deepcopy(data)
        changed["regions"][5]["simplex_area_share"]="1/2"
        with self.assertRaises(ValueError):render(changed)
