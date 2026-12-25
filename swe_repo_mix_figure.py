"""Render the pinned SWE repository-mix report as a compact, accessible SVG."""
import argparse
from fractions import Fraction as Q
from html import escape
import json
from pathlib import Path

NAMES = {
    "20250928_trae_doubao_seed_code": ("1", "Trae + Doubao Seed Code", "#c8ded5"),
    "20251215_livesweagent_claude-opus-4-5": ("2", "LiveSWE + Claude Opus 4.5", "#efd5a2"),
    "20251205_sonar-foundation-agent_claude-opus-4-5": ("3", "Sonar + Claude Opus 4.5", "#cbd8ed"),
}
ORDER = list(NAMES)
X0, X1 = 64, 896


def bar_position(w, low, high):
    return Q(X0) + (X1-X0)*(w-low)/(high-low)


def render(report):
    region = report["focus_weight_regions"]
    rows = [(Q(r["lower"]), Q(r["upper"]), r["winners"]) for r in region["open_intervals"]]
    if (report["total"] != 500 or len(report["roster"]) != 10
            or report["focus_repo"] != "django/django"
            or len(rows)!=3 or [r[2] for r in rows] != [[k] for k in ORDER]
            or rows[0][0] != 0 or rows[-1][1] != 1
            or not all(a < b for a,b,_ in rows)
            or any(a[1]!=b[0] for a,b in zip(rows,rows[1:]))):
        raise ValueError("not the supported pinned three-region report")
    first, observed = rows[0][1], rows[1][1]
    if (Q(report["observed_focus_weight"]) != observed
            or Q(report["groups"]["django/django"],report["total"]) != observed
            or not Q(35,100)<first<observed<Q(52,100)):
        raise ValueError("unsupported focus or zoom")
    ties = {Q(x["weight"]):set(x["winners"]) for x in region["boundary_winners"]}
    if (ties.get(first) != set(ORDER[:2]) or ties.get(observed) != set(ORDER[1:])
            or ties.get(Q(0)) != {ORDER[0]}
            or ties.get(Q(1)) != {ORDER[2], "20251120_livesweagent_gemini-3-pro-preview"}):
        raise ValueError("unexpected boundary ties")
    title = "Same task outcomes. Different leaders."
    desc = (
        "Ten archived SWE-bench Verified submissions, 500 fixed instance IDs. "
        f"Trae leads below {float(first)*100:.6f}% Django weight; LiveSWE with Claude leads "
        f"between that and {float(observed)*100:.1f}%; Sonar leads above {float(observed)*100:.1f}% "
        "in the open intervals. Both transitions are ties; the all-Django endpoint also ties "
        f"Sonar and LiveSWE with Gemini. The observed weight is {float(observed)*100:g}%. Not a probability or current model ranking."
    )
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 478" role="img" aria-labelledby="title desc">',
           f'<title id="title">{escape(title)}</title>', f'<desc id="desc">{escape(desc)}</desc>',
           '<rect width="960" height="478" fill="#fcfbf8"/>',
           '<g font-family="system-ui, sans-serif" fill="#18272f">',
           '<text x="48" y="35" font-size="13" font-weight="700" letter-spacing="2">RANKLINEAGE / SWE-BENCH VERIFIED</text>',
           f'<text x="48" y="75" font-size="31" font-weight="750">{title}</text>',
           '<text x="48" y="106" font-size="16">One variable: Django share; other repositories preserve their relative weights.</text>',
           '<text x="48" y="128" font-size="15" fill="#52636a">Fixed roster of 10 reported submissions · 500 instances · no new evaluations</text>']
    for y,low,high,label in [(167,Q(0),Q(1),"Full range"),(286,Q(35,100),Q(52,100),"Zoom: 35–52% Django weight")]:
        out.append(f'<text x="48" y="{y-12}" font-size="15" font-weight="700">{label}</text>')
        for a,b,win in rows:
            left,right=max(a,low),min(b,high)
            if left >= right:
                continue
            x1,x2=bar_position(left,low,high),bar_position(right,low,high)
            number,name,color=NAMES[win[0]]
            out.append(f'<rect data-model="{win[0]}" data-lower="{left}" data-upper="{right}" x="{float(x1):.5f}" y="{y}" width="{float(x2-x1):.5f}" height="45" fill="{color}" stroke="#fcfbf8"/>')
            out.append(f'<text x="{float((x1+x2)/2):.5f}" y="{y+29}" text-anchor="middle" font-size="17" font-weight="750">{number}</text>')
        out += [f'<rect x="{X0}" y="{y}" width="{X1-X0}" height="45" fill="none" stroke="#52636a"/>',
                f'<text x="{X0}" y="{y+65}" font-size="14">{float(low)*100:g}%</text>',
                f'<text x="{X1}" y="{y+65}" text-anchor="end" font-size="14">{float(high)*100:g}%</text>']
        for w,lab,anchor,delta in [(first,f"{float(first)*100:.6f}% tie","end",-6),(observed,f"{float(observed)*100:g}% observed · tie","start",6)]:
            x=float(bar_position(w,low,high))
            out.append(f'<line data-breakpoint="{w}" x1="{x:.5f}" y1="{y-3}" x2="{x:.5f}" y2="{y+49}" stroke="#18272f" stroke-width="1.8"/>')
            out.append(f'<text x="{x+delta:.5f}" y="{y+65}" text-anchor="{anchor}" font-size="14" font-weight="650">{lab}</text>')
    for i,k in enumerate(ORDER):
        number,name,color=NAMES[k];x=48+i*305
        out += [f'<rect x="{x}" y="382" width="22" height="22" rx="3" fill="{color}" stroke="#52636a"/>',
                f'<text x="{x+11}" y="398" text-anchor="middle" font-size="14" font-weight="750">{number}</text>',
                f'<text x="{x+29}" y="398" font-size="14" font-weight="650">{escape(name)}</text>']
    out += ['<text x="48" y="433" font-size="14" fill="#52636a">At 100%, Sonar also ties with LiveSWE + Gemini. The bars encode weight space, not win probability.</text>',
            '<text x="48" y="454" font-size="14" fill="#52636a">Archived reported outcomes only; this does not establish model superiority or statistical confidence.</text>',
            '</g></svg>']
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    args=p.parse_args()
    print(render(json.loads(args.report.read_text(encoding="utf-8"))),end="")
