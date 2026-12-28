"""Audit a forecasting fold against an independently declared model-fit cutoff."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re

HEADER = ("sample_id", "prediction_tick", "feature_ready_tick", "label_ready_tick")
MAX_BYTES = 32 * 1024 * 1024
MAX_ROWS = 250_000
TICK = re.compile(r"-?(?:0|[1-9][0-9]{0,18})\Z")


def tick(value):
    if not TICK.fullmatch(value):
        raise ValueError("invalid integer tick")
    number = int(value)
    if not -(2**63) <= number < 2**63:
        raise ValueError("tick outside signed 64-bit range")
    return number


def capture(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise ValueError("input byte budget exceeded")
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if tuple(next(reader, [])) != HEADER:
        raise ValueError("unsupported header")
    rows = {}
    for line, row in enumerate(reader, 1):
        if len(row) != 4 or line > MAX_ROWS or not row[0].strip() or row[0] in rows:
            raise ValueError("invalid width, sample ID, duplication or row budget")
        p, f, label = map(tick, row[1:])
        if label < p:
            raise ValueError("forecasting label cannot precede prediction")
        rows[row[0]] = (p, f, label)
    if not rows:
        raise ValueError("empty fold")
    return rows, hashlib.sha256(data).hexdigest()


def audit(train, test, cutoff):
    if not train or not test or train.keys() & test.keys():
        raise ValueError("fold must have nonempty disjoint sample rosters")
    # At the recorded instant is allowed (inclusive policy). Use a finer
    # source tick or stricter earlier cutoff if events have ambiguous order.
    counts = {
        "train_prediction_after_fit": sum(p > cutoff for p, f, label in train.values()),
        "train_feature_after_prediction": sum(f > p for p, f, label in train.values()),
        "train_label_after_fit": sum(label > cutoff for p, f, label in train.values()),
        "test_prediction_before_fit": sum(p < cutoff for p, f, label in test.values()),
        "test_feature_after_prediction": sum(f > p for p, f, label in test.values()),
    }
    return {"train_rows": len(train), "test_rows": len(test),
            "fit_cutoff_tick": cutoff, "violations": counts,
            "matched": not any(counts.values())}


def review(train_path, test_path, cutoff):
    train, train_hash = capture(train_path)
    test, test_hash = capture(test_path)
    result = audit(train, test, cutoff)
    result.update(train_sha256=train_hash, test_sha256=test_hash)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("train", type=Path)
    parser.add_argument("test", type=Path)
    parser.add_argument("--fit-cutoff", required=True, type=tick,
                        help="independently recorded fit time in the same integer time unit")
    try:
        args = parser.parse_args(argv)
        result = review(args.train, args.test, args.fit_cutoff)
    except (OSError, UnicodeError, ValueError, csv.Error, OverflowError) as exc:
        print(json.dumps({"status": "unavailable", "error_type": type(exc).__name__}))
        return 2
    print(json.dumps(result, indent=2))
    return int(not result["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
