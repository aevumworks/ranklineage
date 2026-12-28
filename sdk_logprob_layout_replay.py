"""Native offline OpenAI SDK chat logprob layout replay; no provider requests."""
import asyncio
import json
import math
from logprob_roster_receipt import from_roster, review
from sse_logprob_receipt import capture as capture_sse

import httpx2
from openai import AsyncOpenAI, OpenAI, __version__ as sdk_version

# Single declared sum-of-logprobs metric; no inference or model comparison.
LAYOUTS = ("together", "late", "early_role", "late_order", "late_repeated")


def entry(index, tokens, channel, role=False, finish=False):
    # Identical repeated tokens are legitimate and must not be deduplicated.
    delta = {"role": "assistant"} if role else {}
    if tokens:
        delta[channel] = "".join(t for t, _ in tokens)
    return {"index": index, "delta": delta, "finish_reason": "stop" if finish else None,
            "logprobs": {channel: [{"token": t, "bytes": list(t.encode()),
                                      "logprob": p, "top_logprobs": []}
                                     for t, p in tokens]} if tokens else None}


def fixture(layout, channel):
    a = [("A", -0.25), ("A", -0.25)]
    b = [("B", -0.375)] if layout != "late_repeated" else [("B", -0.1875), ("B", -0.1875)]
    if layout == "together":
        frames = [[entry(0, a[:1], channel, True), entry(1, b, channel, True)],
                  [entry(0, a[1:], channel)]]
    elif layout == "early_role":
        frames = [[entry(0, [], channel, True), entry(1, [], channel, True)],
                  [entry(0, a[:1], channel), entry(1, b, channel)], [entry(0, a[1:], channel)]]
    elif layout == "late_order":
        frames = [[entry(0, a[:1], channel, True)], [entry(0, a[1:], channel)],
                  [entry(1, b, channel, True)]]
    else:
        frames = [[entry(0, a[:1], channel, True)], [entry(1, b, channel, True)],
                  [entry(0, a[1:], channel)]]
    frames.append([entry(i, [], channel, finish=True) for i in (0, 1)])
    return [dict(id="chatcmpl-fixture", object="chat.completion.chunk", created=1,
                 model="fixture", choices=choices) for choices in frames]


def raw_reference(frames, channel):
    roster = {0: [], 1: []}
    for frame in frames:
        for choice in frame["choices"]:
            logprobs = choice["logprobs"]
            if logprobs and channel in logprobs:
                roster[choice["index"]].extend((e["token"], tuple(e["bytes"]), e["logprob"])
                                               for e in logprobs[channel])
    return roster


def score(roster):
    return {i: math.fsum(e[2] for e in values) for i, values in roster.items()}


def winner(roster):
    scores = score(roster)
    best = max(scores.values())
    return sorted(i for i, s in scores.items() if s == best)


def capture(result, channel):
    return {choice.index: [(e.token, tuple(e.bytes), e.logprob)
                           for e in getattr(choice.logprobs, channel)]
            for choice in result.choices}


def body(frames):
    return ("".join("data: " + json.dumps(frame) + "\n\n" for frame in frames)
            + "data: [DONE]\n\n").encode()


def sync_result(frames):
    def response(request):
        if request.url.host != "fixture.invalid":
            raise RuntimeError("unexpected request")
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=body(frames))
    with OpenAI(api_key="offline-fixture", base_url="https://fixture.invalid/v1",
                max_retries=0, http_client=httpx2.Client(transport=httpx2.MockTransport(response))) as client:
        with client.chat.completions.stream(model="fixture", n=2, logprobs=True,
                                            messages=[{"role": "user", "content": "fictional"}]) as stream:
            return stream.get_final_completion()


async def async_result(frames):
    async def response(request):
        if request.url.host != "fixture.invalid":
            raise RuntimeError("unexpected request")
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=body(frames))
    async with AsyncOpenAI(api_key="offline-fixture", base_url="https://fixture.invalid/v1",
                          max_retries=0, http_client=httpx2.AsyncClient(
                              transport=httpx2.MockTransport(response))) as client:
        async with client.chat.completions.stream(model="fixture", n=2, logprobs=True,
                                                  messages=[{"role": "user", "content": "fictional"}]) as stream:
            return await stream.get_final_completion()


async def run():
    output = []
    for channel in ("content", "refusal"):
        for layout in LAYOUTS:
            frames = fixture(layout, channel)
            approved = raw_reference(frames, channel)
            for mode in ("sync", "async"):
                result = sync_result(frames) if mode == "sync" else await async_result(frames)
                actual = capture(result, channel)
                receipt = review(capture_sse(body(frames), frames[0]["id"], channel, 2),
                                 from_roster(result.id, channel, actual))
                if receipt["matches"] != (actual == approved):
                    raise RuntimeError("independent receipt disagrees")
                expected_text = ["AA", "BB" if layout == "late_repeated" else "B"]
                if [getattr(c.message, channel) for c in result.choices] != expected_text:
                    raise RuntimeError("final text changed")
                output.append({"channel": channel, "layout": layout, "mode": mode,
                               "expected_counts": [len(approved[i]) for i in (0, 1)],
                               "actual_counts": [len(actual[i]) for i in (0, 1)],
                               "expected_winners": winner(approved), "actual_winners": winner(actual),
                               "roster_matches": actual == approved,
                               "expected_scores": [score(approved)[i] for i in (0, 1)],
                               "actual_scores": [score(actual)[i] for i in (0, 1)]})
    return {"sdk": sdk_version, "httpx2": httpx2.__version__, "cases": output,
            "ranking_reversals": sum(x["expected_winners"] != x["actual_winners"] for x in output),
            "roster_mismatches": sum(not x["roster_matches"] for x in output)}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), indent=2, sort_keys=True))
