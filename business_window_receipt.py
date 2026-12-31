"""Audit exact integer rolling sums on ordered, distinct, date-only observations.

Calendar: Monday–Friday, no holidays; positive business-day offset.
The endpoint names are relative to traversal, rather than chronological order.
"""
import argparse
from bisect import bisect_left, bisect_right
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
from nullable_topk_receipt import _read

MAX_ROWS = 10000


def _validate(plan):
    if type(plan) is not dict or set(plan) != {"direction", "business_days", "closed", "rows"}:
        raise ValueError("explicit calendar policy and rows required")
    direction = plan["direction"]
    offset = plan["business_days"]
    closed = plan["closed"]
    rows = plan["rows"]
    if (direction not in ("asc", "desc") or type(offset) is not int or not 1 <= offset <= 366
            or closed not in ("both", "left", "right", "neither")
            or type(rows) is not list or not 1 <= len(rows) <= MAX_ROWS):
        raise ValueError("unsupported window policy")
    dates, values, ids = [], [], []
    seen = set()
    sign = 1 if direction == "asc" else -1
    for row in rows:
        if type(row) is not dict or set(row) != {"id", "date", "value"}:
            raise ValueError("row shape")
        ident, stamp, value = row["id"], row["date"], row["value"]
        if type(ident) is not str or not 1 <= len(ident) <= 256 or ident in seen:
            raise ValueError("distinct row IDs")
        if type(stamp) is not str:
            raise ValueError("date required")
        d = date.fromisoformat(stamp)
        if d.isoformat() != stamp or not 3 <= d.year <= 9997:
            raise ValueError("canonical date")
        if dates and (d - dates[-1]).days * sign <= 0:
            raise ValueError("strictly ordered distinct dates required")
        if type(value) is not int or not -(2**63) <= value < 2**63:
            raise ValueError("exact signed integer value required")
        dates.append(d)
        values.append(value)
        ids.append(ident)
        seen.add(ident)
    return dates, values, ids, sign, offset, closed


def _shift(d, n):
    step = timedelta(days=1 if n > 0 else -1)
    for _ in range(abs(n)):
        d += step
        while d.weekday() >= 5:
            d += step
    return d


def expected(plan):
    dates, values, ids, sign, offset, closed = _validate(plan)
    coordinates = [d.toordinal() * sign for d in dates]
    prefix = [0]
    for value in values:
        prefix.append(prefix[-1] + value)
    result = []
    for i, d in enumerate(dates):
        boundary = _shift(d, -sign * offset).toordinal() * sign
        start = (bisect_left if closed in ("left", "both") else bisect_right)(coordinates, boundary, 0, i+1)
        end = i + int(closed in ("right", "both"))
        result.append({"id": ids[i], "sum": prefix[end] - prefix[start]})
    return result


def review(plan, observed):
    wanted = expected(plan)
    if type(observed) is not list or len(observed) > MAX_ROWS:
        raise ValueError("observed rows required")
    got = {}
    for row in observed:
        if (type(row) is not dict or set(row) != {"id", "sum"} or type(row["id"]) is not str
                or not 1 <= len(row["id"]) <= 256 or type(row["sum"]) is not int):
            raise ValueError("observed exact integer rows required")
        if row["id"] in got:
            raise ValueError("duplicate observed ID")
        got[row["id"]] = row["sum"]
    wanted_ids = {r["id"] for r in wanted}
    missing = sorted(wanted_ids - got.keys())
    unexpected = sorted(got.keys() - wanted_ids)
    wrong = [r["id"] for r in wanted if r["id"] in got and got[r["id"]] != r["sum"]]
    return {"matched": not (missing or unexpected or wrong), "expected_rows": len(wanted),
            "observed_rows": len(observed), "missing_ids": missing,
            "unexpected_ids": unexpected, "wrong_sum_ids": wrong}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("observed", type=Path)
    p.add_argument("--plan-sha256", required=True)
    a = p.parse_args()
    try:
        raw, plan = _read(a.plan)
        if hashlib.sha256(raw).hexdigest() != a.plan_sha256:
            raise ValueError("approved plan digest mismatch")
        _, observed = _read(a.observed)
        receipt = review(plan, observed)
    except (ValueError, TypeError, OSError, OverflowError, RecursionError, UnicodeError):
        p.exit(2, "business window evidence unavailable\n")
    print(json.dumps(receipt, sort_keys=True))
    return int(not receipt["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
