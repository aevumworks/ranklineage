"""Native sklearn TF-IDF ranking on a fictional maintenance-document collection."""
import json
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from retrieval_document_receipt import score

def replay():
    if sklearn.__version__!="1.8.0":raise ValueError("pinned sklearn")
    cases=[]
    for n in (1,2,4,8):
        rows=[(f"a{i}","A","bearing vibration") for i in range(n)]+[
          ("b","B","bearing vibration failure"),("c","C","bearing vibration service"),("d","D","engine office notes")]
        v=TfidfVectorizer()
        mat=v.fit_transform([r[2] for r in rows])
        values=cosine_similarity(v.transform(["bearing vibration"]),mat)[0]
        ranking=[rows[i][0] for i in sorted(range(len(rows)),key=lambda i:(-values[i],rows[i][0]))]
        approved={"k":3,"chunks":[{"id":r[0],"source_id":r[1]} for r in rows],
                  "queries":[{"id":"q","relevant_source_ids":["A","B","C"]}]}
        observed={"queries":[{"id":"q","ranked_chunk_ids":ranking}]}
        r=score(approved,observed)["queries"][0]
        if r["relevant_chunk_slots"]!=3 or r["unique_document_recall"]!="1" or r["distinct_documents_in_chunk_slots"]!=max(1,4-n):
            raise ValueError("unexpected native ranking")
        short=score(approved,{"queries":[{"id":"q","ranked_chunk_ids":ranking[:3]}]})
        cases.append({"copies_of_source_a":n,"full_ranking":r,"top_three_only":short})
    return {"sklearn":sklearn.__version__,"cases":cases}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
