"""Compare a complete pinned Chat Completions SSE body with selected SDK logprobs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from logprob_roster_receipt import (CHANNELS, MAX_FILE, MAX_ENTRIES, from_roster,
                                    invalid_constant, load, review, unique)


def capture(body, request_id, channel, n):
    if not isinstance(body, bytes) or len(body) > MAX_FILE or not body:
        raise ValueError("bounded SSE body required")
    if channel not in CHANNELS or type(n) is not int or not 1 <= n <= 128:
        raise ValueError("independent channel and choice count required")
    # Narrow HTTP-body subset: LF or CRLF, comments and data fields only.
    text = body.decode("utf-8").replace("\r\n", "\n")
    if "\r" in text or not text.endswith("\n\n"):
        raise ValueError("complete blank-line event delimiters required")
    rows = {i: [] for i in range(n)}
    finished = set()
    pending = []
    done = False
    count = 0
    frames = 0
    for line in text.split("\n"):
        if line.startswith(":"):
            continue
        if line.startswith("data:"):
            if done:
                raise ValueError("data after terminal marker")
            data = line[5:]
            pending.append(data[1:] if data.startswith(" ") else data)
            continue
        if line:
            raise ValueError("unsupported SSE field")
        if not pending:
            continue
        event = "\n".join(pending)
        pending.clear()
        if event == "[DONE]":
            if finished != set(rows):
                raise ValueError("terminal marker before all choices finish")
            done = True
            continue
        frames += 1
        if frames > 100_000:
            raise ValueError("event budget")
        frame = json.loads(event, object_pairs_hook=unique, parse_constant=invalid_constant)
        if (not isinstance(frame, dict) or frame.get("id") != request_id
                or frame.get("object") != "chat.completion.chunk"
                or not isinstance(frame.get("choices"), list)):
            raise ValueError("unexpected frame or response identity")
        seen = set()
        for choice in frame["choices"]:
            if not isinstance(choice, dict):
                raise ValueError("invalid choice")
            index = choice.get("index")
            if type(index) is not int or index not in rows or index in seen or index in finished:
                raise ValueError("choice identity, duplicate or late continuation")
            seen.add(index)
            if "finish_reason" not in choice:
                raise ValueError("missing finish status")
            terminal = choice["finish_reason"]
            if terminal is not None and (not isinstance(terminal, str) or not terminal):
                raise ValueError("finish shape")
            lp = choice.get("logprobs")
            if lp is not None:
                if not isinstance(lp, dict):
                    raise ValueError("logprob container")
                records = lp.get(channel)
                if records is not None:
                    if not isinstance(records, list) or count + len(records) > MAX_ENTRIES:
                        raise ValueError("occurrence budget")
                    count += len(records)
                    for r in records:
                        if not isinstance(r, dict) or not {"token", "bytes", "logprob"} <= set(r):
                            raise ValueError("incomplete selected token")
                        if type(r["logprob"]) not in (float, int):
                            raise ValueError("numeric logprob required")
                        if r["bytes"] is not None and not isinstance(r["bytes"], list):
                            raise ValueError("token byte shape")
                        rows[index].append((r["token"], r["bytes"], float(r["logprob"])))
            if terminal is not None:
                finished.add(index)
    if not done or pending:
        raise ValueError("missing complete terminal event")
    return from_roster(request_id, channel, rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved_sse", type=Path)
    p.add_argument("received_json", type=Path)
    p.add_argument("--require-sse-sha256", required=True)
    p.add_argument("--response-id", required=True)
    p.add_argument("--channel", choices=CHANNELS, required=True)
    p.add_argument("--choices", type=int, required=True)
    a = p.parse_args()
    try:
        with a.approved_sse.open("rb") as f:
            raw = f.read(MAX_FILE + 1)
        if len(raw) > MAX_FILE or hashlib.sha256(raw).hexdigest() != a.require_sse_sha256:
            raise ValueError("unapproved source bytes")
        result = review(capture(raw, a.response_id, a.channel, a.choices), load(a.received_json))
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("unavailable: invalid or incomplete selected stream", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["matches"] else 1


if __name__ == "__main__":
    sys.exit(main())
