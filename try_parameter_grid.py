"""Replay real sweep-index evidence with a stdlib-only file receipt."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from parameter_grid_native_trial import PLAN, explicit

ROOT = Path(__file__).resolve().parent
CAPTURES = {
    "180": ("1.8.0", "f9a00cecc111daeb1feedb23f71bfe75b4a016423838cb17f825a744500ed2d0"),
    "191": ("1.9.1", "b94c1264228c7d5b9992f9f4cdbddd9cb5f1c62376bece516b4855e6c3f5ce22"),
}


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def run():
    plan = encoded(PLAN)
    pin = sha(plan)
    controls = explicit()
    cases = []
    for tag, (version, digest) in CAPTURES.items():
        captured = (ROOT / f"parameter-grid-native-trial-{tag}.json").read_bytes()
        if sha(captured) != digest:
            raise ValueError("pinned native capture changed")
        capture = json.loads(captured)
        if capture["sklearn"] != version or capture["plan"] != PLAN:
            raise ValueError("capture identity differs")
        cases.append((f"native-{version}", capture["direct"], pin, 1,
                      [f"index--{i}" for i in range(1, 10)], [], []))
    extra = [*controls, {"id": "unplanned", "status": "returned", "value": {}}]
    cases.extend([
        ("enumerated", controls, pin, 0, [], [], []),
        ("reverse-ledger", controls[::-1], pin, 0, [], [], []),
        ("missing", controls[1:], pin, 1, [], ["index--9"], []),
        ("extra", extra, pin, 1, [], [], ["unplanned"]),
        ("duplicate", controls + controls[:1], pin, 2, [], [], []),
        ("stale-plan", controls, "0" * 64, 2, [], [], []),
    ])
    outcomes = {}
    with tempfile.TemporaryDirectory() as tmp:
        p, o = Path(tmp) / "approved plan.json", Path(tmp) / "lookup ledger.json"
        p.write_bytes(plan)
        for name, evidence, selected_pin, want, changed, missing, extra in cases:
            raw = encoded(evidence)
            o.write_bytes(raw)
            result = subprocess.run(
                [sys.executable, "-S", "-B", str(ROOT / "parameter_grid_file_review.py"),
                 str(p), str(o), "--plan-sha256", selected_pin],
                capture_output=True, text=True, timeout=15,
            )
            if result.returncode != want or p.read_bytes() != plan or o.read_bytes() != raw:
                raise RuntimeError(f"verdict or input mismatch for {name}")
            report = json.loads(result.stdout) if want < 2 else None
            if report is not None and (report["changed_ids"], report["missing_ids"], report["extra_ids"]) != (changed, missing, extra):
                raise RuntimeError(f"difference roster mismatch for {name}")
            outcomes[name] = {"exit": want, "report": report}
    return {"approved_sha256": pin, "native_capture_pins": CAPTURES, "outcomes": outcomes}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
