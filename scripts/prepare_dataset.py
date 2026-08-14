import gzip, csv, json, urllib.request, os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"data"/"soc-Epinions1.txt.gz"
OUT=ROOT/"data"/"edges.csv"
META=ROOT/"data"/"dataset_metadata.json"
LIMIT=int(os.getenv("DATASET_MAX_EDGES","120000"))
URL="https://snap.stanford.edu/data/soc-Epinions1.txt.gz"

if not RAW.exists():
    print("Downloading SNAP soc-Epinions1...")
    urllib.request.urlretrieve(URL, RAW)

edges=[]
with gzip.open(RAW,"rt",encoding="utf-8",errors="replace") as f:
    for line in f:
        if line.startswith("#") or not line.strip(): continue
        a,b=line.split()[:2]
        edges.append((int(a),int(b)))
        if len(edges)>=LIMIT: break

edges=sorted(set(edges))
nodes=sorted({x for e in edges for x in e})

with OUT.open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["source","target"]); w.writerows(edges)

meta={"source":"SNAP soc-Epinions1",
      "source_page":"https://snap.stanford.edu/data/soc-Epinions1.html",
      "direct_file":URL,
      "sampling_rule":f"First {LIMIT} source edges, then deterministic sort/deduplicate",
      "relationship_count":len(edges),"node_count":len(nodes),"node_ids":nodes}
META.write_text(json.dumps(meta,indent=2),encoding="utf-8")
print({k:v for k,v in meta.items() if k!="node_ids"})
