"""Check ordered selected-token logprob rosters before a ranking is trusted."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

SCHEMA = "ranklineage.logprob-roster.v1"
MAX_FILE = 4 * 1024 * 1024
MAX_ENTRIES = 50_000
CHANNELS = ("content", "refusal")


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate JSON member")
        result[k] = v
    return result


def invalid_constant(_):
    raise ValueError("nonfinite JSON constant")


def load(path, pin=None):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_FILE + 1)
    if not raw or len(raw) > MAX_FILE:
        raise ValueError("capture byte limit")
    if pin is not None and hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("approved capture digest mismatch")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=invalid_constant)


def validate(obj):
    if not isinstance(obj, dict) or set(obj) != {"schema", "request_id", "complete", "channel", "choices"}:
        raise ValueError("invalid capture shape")
    if obj["schema"] != SCHEMA or obj["complete"] is not True or obj["channel"] not in CHANNELS:
        raise ValueError("explicit complete selected channel required")
    rid = obj["request_id"]
    if not isinstance(rid, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", rid):
        raise ValueError("request identity required")
    choices = obj["choices"]
    if not isinstance(choices, list) or not 1 <= len(choices) <= 128:
        raise ValueError("choice roster limit")
    result = {}
    count = 0
    for row in choices:
        if not isinstance(row, dict) or set(row) != {"index", "tokens"}:
            raise ValueError("choice shape")
        index, tokens = row["index"], row["tokens"]
        if type(index) is not int or not 0 <= index <= 65535 or index in result:
            raise ValueError("invalid or duplicate choice")
        if not isinstance(tokens, list) or count + len(tokens) > MAX_ENTRIES:
            raise ValueError("token occurrence budget")
        count += len(tokens)
        digest = hashlib.sha256()
        for token in tokens:
            if not isinstance(token, dict) or set(token) != {"token", "bytes", "logprob_hex"}:
                raise ValueError("token shape")
            t, raw, value = token["token"], token["bytes"], token["logprob_hex"]
            if not isinstance(t, str) or len(t.encode("utf-8")) > 4096:
                raise ValueError("token text limit")
            if raw is not None and (not isinstance(raw, list) or len(raw) > 4096
                                    or any(type(x) is not int or not 0 <= x <= 255 for x in raw)):
                raise ValueError("invalid token byte roster")
            if not isinstance(value, str) or len(value) > 32:
                raise ValueError("canonical binary64 hex required")
            num = float.fromhex(value)
            if not math.isfinite(num) or num > 0 or num.hex() != value:
                raise ValueError("finite nonpositive canonical binary64 required")
            # Length and representation boundaries are unambiguous JSON lines.
            # Distinct occurrences, including equal repeated tokens, stay distinct.
            digest.update(json.dumps([t, raw, value], ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8") + b"\n")
        result[index] = (len(tokens), digest.hexdigest())
    return rid, obj["channel"], result


def review(approved, received):
    ar, ac, a = validate(approved)
    br, bc, b = validate(received)
    missing = len(a.keys() - b.keys())
    extra = len(b.keys() - a.keys())
    changed = sum(a[i] != b[i] for i in a.keys() & b.keys())
    associated = ar == br and ac == bc
    return {"association_matches": associated, "approved_choices": len(a),
            "received_choices": len(b), "approved_occurrences": sum(v[0] for v in a.values()),
            "received_occurrences": sum(v[0] for v in b.values()),
            "missing_choices": missing, "extra_choices": extra, "changed_choices": changed,
            "matches": associated and not (missing or extra or changed)}


def from_roster(request_id, channel, roster):
    """Adapter for independently observed (token, bytes, binary64) sequences."""
    return {"schema": SCHEMA, "request_id": request_id, "complete": True,
            "channel": channel, "choices": [{"index": i, "tokens": [
                {"token": token, "bytes": list(raw) if raw is not None else None,
                 "logprob_hex": value.hex()} for token, raw, value in entries]}
                for i, entries in sorted(roster.items())]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved")
    p.add_argument("received")
    p.add_argument("--require-approved-sha256", required=True)
    args = p.parse_args()
    try:
        result = review(load(args.approved, args.require_approved_sha256), load(args.received))
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("unavailable: invalid or unapproved capture", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["matches"] else 1


if __name__ == "__main__":
    sys.exit(main())
