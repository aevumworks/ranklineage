import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from retrieval_document_receipt import score

class RetrievalTests(unittest.TestCase):
    def test_distinct_document_budget_and_invalid_evidence(self):
        spec={"k":2,"chunks":[{"id":"a","source_id":"A"},{"id":"a2","source_id":"A"},{"id":"b","source_id":"B"}],
              "queries":[{"id":"q","relevant_source_ids":["A","B"]}]}
        def observed(rank):return {"queries":[{"id":"q","ranked_chunk_ids":rank}]}
        r=score(spec,observed(["a","a2","b"]))["queries"][0]
        self.assertEqual(r["relevant_chunk_slots"],2)
        self.assertEqual(r["chunk_slot_document_recall"],"1/2")
        self.assertEqual(r["unique_document_recall"],"1")
        self.assertIsNone(score(spec,observed(["a","a2"]))["queries"][0]["unique_document_recall"])
        for rank in (["a","a"],["other","b"]):
            with self.assertRaises(ValueError):score(spec,observed(rank))
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"a.json";b=Path(td)/"b.json"
            a.write_bytes(json.dumps(spec).encode());pin=hashlib.sha256(a.read_bytes()).hexdigest()
            for rank,h,exit_code in ((["a","a2","b"],pin,0),(["a","a2"],pin,1),(["a","b"],"0"*64,2)):
                b.write_bytes(json.dumps(observed(rank)).encode())
                r=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("retrieval_document_receipt.py")),str(a),str(b),"--require-approved-sha256",h],capture_output=True)
                self.assertEqual(r.returncode,exit_code,r.stderr)
