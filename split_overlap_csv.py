"""Check exact overlap between explicitly selected train/test CSV feature keys."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
import re
import sys
from pathlib import Path

from feature_overlap import audit

DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")


def read_keys(path, columns, decimal_columns, delimiter):
    """Rows are CSV records (not physical lines); no key values are returned."""
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter=delimiter, strict=True)
        header = next(rows, [])
        if not header or any(not name for name in header) or len(set(header)) != len(header):
            raise ValueError("missing, empty, or duplicate header")
        if any(col not in header for col in columns):
            raise ValueError("selected column absent")
        positions = [header.index(col) for col in columns]
        keys = []
        for index, row in enumerate(rows):
            if len(row) != len(header):
                raise ValueError(f"record {index}: incorrect width")
            key = []
            for col, pos in zip(columns, positions):
                value = row[pos]
                if not value.strip():
                    raise ValueError(f"record {index}: empty selected value")
                if col in decimal_columns:
                    if not DECIMAL.fullmatch(value):
                        raise ValueError(f"record {index}: invalid decimal")
                    try:
                        value = Decimal(value)
                    except InvalidOperation:
                        raise ValueError(f"record {index}: invalid decimal") from None
                    if not value.is_finite():
                        raise ValueError(f"record {index}: nonfinite decimal")
                key.append(value)
            keys.append(tuple(key))
        return keys


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("train", type=Path)
    p.add_argument("test", type=Path)
    p.add_argument("--column", action="append", required=True, help="selected feature; repeat for a composite key")
    p.add_argument("--decimal-column", action="append", default=[], help="compare this selected column numerically instead of literally")
    p.add_argument("--delimiter", choices=[",", ";", "\t"], default=",")
    a = p.parse_args(argv)
    try:
        if len(set(a.column)) != len(a.column) or not set(a.decimal_column) <= set(a.column):
            raise ValueError("select unique columns and decimal columns from that selection")
        result = audit(read_keys(a.train, a.column, set(a.decimal_column), a.delimiter),
                       read_keys(a.test, a.column, set(a.decimal_column), a.delimiter))
    except (OSError, UnicodeError, csv.Error, ValueError, OverflowError) as err:
        # Do not print input data, paths, or CSV parser implementation details.
        print(json.dumps({"status": "unavailable", "error_type": type(err).__name__}))
        return 2
    result.update(status="overlap" if result["shared_keys"] else "disjoint",
                  columns=a.column, decimal_columns=a.decimal_column)
    print(json.dumps(result, indent=2))
    return int(bool(result["shared_keys"]))


if __name__ == "__main__":
    sys.exit(main())
