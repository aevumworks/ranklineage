"""Native pinned RSIGame LiveMonitor with a fictional decision boundary only."""
import importlib
import itertools
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import types
from unittest.mock import patch
from live_stop_receipt import review,sha

PINS={"live.py":"1e9fd54d5679911408cf68d0463435522d2318f0b1911903b36505b5f90d8484",
      "value_stop.py":"a691be5a454b0331a1628af5186fe05c2924af28a556c4b1fdc83cffffa1bcb7"}


def raw(value):return json.dumps(value,sort_keys=True).encode()


def replay(source):
    root=Path(source)
    with TemporaryDirectory(prefix="rsigame-native-") as td:
        work=Path(td);pkg=work/"pinned_live";pkg.mkdir()
        for name,pin in PINS.items():
            data=(root/name).read_bytes()
            if sha(data)!=pin:raise ValueError("pinned native source differs")
            (pkg/name).write_bytes(data)
        (pkg/"__init__.py").write_text("")
        sys.path.insert(0,str(work))
        try:
            native=importlib.import_module("pinned_live.live")
            label="pinned_live.vm_replay"
            stub=types.ModuleType(label);stub.setup=lambda **kwargs:None
            stub.load_rubric=lambda game:{}
            def trial(events,k):
                def decide(game,r,champion,rubric):
                    event=events[r//3-1]
                    rec={"game":game,"round":r,"event":event,"champion":champion}
                    if event in ("first","replaced"):
                        rec.update(champion=r,vs=champion)
                    if event in ("kept","null_delta"):
                        rec.update(event="kept",vs=champion,delta=-.02 if event=="kept" else None)
                    return rec
                stub.decide_checkpoint=decide
                with TemporaryDirectory(dir=work) as out,patch.dict(sys.modules,{label:stub}):
                    monitor=native.LiveMonitor("fictional",Path(out),k=k)
                    claim=None
                    # Deliberately complete the hypothetical trace to evaluate later alternatives.
                    for i in range(len(events)):
                        monitor.consider((i+1)*3)
                        stop=monitor.stop()
                        if stop is not None and claim is None:
                            claim={"round":stop.round,"champion":stop.champion}
                    disk=[json.loads(line) for line in monitor.trace_file.read_text().splitlines()]
                    if disk!=monitor.trace:raise ValueError("trace persistence differs")
                    evidence=raw({"trace":disk,"claimed_stop":claim})
                    result={}
                    for policy in ("reset","pause"):
                        contract=raw({"k":k,"ungraded_policy":policy})
                        result[policy]=review(contract,evidence,sha(contract))
                    return {"native_stop":claim,"reset_stop":result["reset"]["expected_stop"],
                            "pause_stop":result["pause"]["expected_stop"],
                            "reset_match":result["reset"]["matched"],"pause_match":result["pause"]["matched"]}
            cases={}
            for name,events in (
                ("no_recording",("first",)+("no_recording",)*3),
                ("judge_failed",("first",)+("compare_failed",)*3),
                ("valid",("first",)+("kept",)*3),
                ("null_delta",("first",)+("null_delta",)*3),
                ("mixed",("first","kept","no_recording","kept","kept","kept"))):
                cases[name]=trial(events,3)
            totals={"cases":0,"reset_mismatch":0,"pause_mismatch":0,"reset_pause_different":0}
            for k in (1,2,3):
                for suffix in itertools.product(("kept","no_recording","compare_failed","replaced"),repeat=4):
                    r=trial(("first",)+suffix,k);totals["cases"]+=1
                    totals["reset_mismatch"]+=not r["reset_match"]
                    totals["pause_mismatch"]+=not r["pause_match"]
                    totals["reset_pause_different"]+=r["reset_stop"]!=r["pause_stop"]
        finally:
            sys.path.remove(str(work))
            for name in list(sys.modules):
                if name=="pinned_live" or name.startswith("pinned_live."):sys.modules.pop(name,None)
    return {"source_sha256":PINS,"fixtures":cases,"exhaustive":totals,"provider_calls":0}


if __name__=="__main__":print(json.dumps(replay(sys.argv[1]),sort_keys=True,indent=2))
