"""Draw the pinned PlayBench three-region result as a dependency-free SVG."""
import argparse
from fractions import Fraction as F
from html import escape
import json
from pathlib import Path

# Affine projection from the three nonnegative barycentric weights.
CORNERS = [(400,176),(110,678),(690,678)]
STYLE = {
    "gpt-6.3-astra": ("GPT-6.3 Astra","#badbe5"),
    "qwen4-max": ("Qwen4 Max","#e9d5a5"),
    "minimax-m4": ("MiniMax M4","#d9d0ed"),
}


def project(weights):
    return tuple(float(sum(w*c[d] for w,c in zip(weights,CORNERS,strict=True))) for d in range(2))


def render(report):
    if report["stages"] != ["1-1","1-4","2-1"] or report["phase"] != "blind":
        raise ValueError("this figure is laid out for the pinned PlayBench result")
    positive = [r for r in report["regions"] if F(r["simplex_area_share"]) > 0]
    if (len(positive)!=3 or any(len(r["models"])!=1 for r in positive)
            or {r["models"][0] for r in positive} != set(STYLE)):
        raise ValueError("unsupported region layout")
    if sum(F(r["simplex_area_share"]) for r in positive)!=1:
        raise ValueError("area shares must sum to one")
    if any(r["status"] == "boundary_only" for r in report["regions"]):
        raise ValueError("this figure does not draw boundary-only winners")
    equal = report["equal_weight_winners"]
    if len(equal) != 1 or equal[0] not in STYLE:
        raise ValueError("unsupported equal-weight winner")
    equal_label = STYLE[equal[0]][0]
    description = "Pinned PlayBench data. " + "; ".join(
        f"{STYLE[r['models'][0]][0]} covers {float(F(r['simplex_area_share'])*100):.2f}%"
        for r in positive
    ) + f" of geometric weight space. Equal weighting favors {equal_label}. These areas are not win probabilities."
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 790" role="img" aria-labelledby="title desc">',
           '<title id="title">Winner sensitivity across three arithmetic stage weights</title>',
           f'<desc id="desc">{escape(description)}</desc>',
           '<rect width="800" height="790" fill="#fcfbf8"/>',
           '<g font-family="system-ui, sans-serif" fill="#18272f">',
           '<text x="42" y="35" font-size="13" font-weight="700" letter-spacing="2.4">RANKLINEAGE / SENSITIVITY STUDY</text>',
           '<text x="42" y="77" font-size="31" font-weight="750">One dataset. Three winning regions.</text>',
           '<text x="42" y="107" font-size="16">Each point sets three nonnegative stage weights whose sum is 100%.</text>']
    labels=[]
    for r in positive:
        mean=r["models"][0]
        label,fill=STYLE[mean]
        raw=[tuple(F(x) for x in p) for p in r["vertices"]]
        if any(len(p)!=3 or sum(p)!=1 or min(p)<0 for p in raw):
            raise ValueError("invalid barycentric coordinate")
        # Validate reported area against exact input vertex coordinates.
        twice=abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(raw,raw[1:]+raw[:1])))
        if twice!=F(r["simplex_area_share"]):
            raise ValueError("reported area differs from vertices")
        vertices=[project(p) for p in raw]
        points=" ".join(f"{x:.5f},{y:.5f}" for x,y in vertices)
        svg.append(f'<polygon data-model="{escape(mean)}" points="{points}" fill="{fill}" stroke="#fcfbf8" stroke-width="2.2"/>')
        # Convex polygon vertex average remains inside the region.
        cx=sum(x for x,_ in vertices)/len(vertices)
        cy=sum(y for _,y in vertices)/len(vertices)
        pct=f"{float(F(r['simplex_area_share'])*100):.2f}%"
        labels.append((label,cx,cy,pct))
    # Outline only the full simplex. A hollow dot marks equal weights.
    svg.append('<polygon points="400,176 110,678 690,678" fill="none" stroke="#26333a" stroke-width="1.7"/>')
    for label,x,y,pct in labels:
        svg.append(f'<text x="{x:.2f}" y="{y-4:.2f}" text-anchor="middle" font-size="19" font-weight="700">{escape(label)}</text>')
        svg.append(f'<text x="{x:.2f}" y="{y+22:.2f}" text-anchor="middle" font-size="22" font-weight="650">{pct}</text>')
    x,y=project((F(1,3),)*3)
    svg.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="7" fill="#fff" stroke="#18272f" stroke-width="2.5"/>')
    svg += ['<text x="400" y="152" text-anchor="middle" font-size="15" font-weight="700">Stage 1-1 · 100%</text>',
            '<text x="110" y="706" text-anchor="middle" font-size="15" font-weight="700">Stage 1-4 · 100%</text>',
            '<text x="690" y="706" text-anchor="middle" font-size="15" font-weight="700">Stage 2-1 · 100%</text>',
            '<circle cx="49" cy="740" r="6" fill="#fff" stroke="#18272f" stroke-width="2"/>',
            f'<text x="64" y="745" font-size="14">Equal weights: {escape(equal_label)}</text>',
            '<text x="42" y="772" font-size="13" fill="#52636a">Areas describe geometric weight space, not probabilities or current model quality.</text>',
            '</g></svg>']
    return "\n".join(svg)+"\n"


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    args=p.parse_args()
    print(render(json.loads(args.report.read_text(encoding="utf-8"))),end="")
