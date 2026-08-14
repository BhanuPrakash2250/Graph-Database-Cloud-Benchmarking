import sys, time, json, random, concurrent.futures
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.dataset import start_nodes, group_for_user, metadata
from src.metrics import summarize
from src.adapters import get

ITER=int(__import__("os").getenv("ITERATIONS","100"))
WARM=int(__import__("os").getenv("WARMUP","20"))
CONC=int(__import__("os").getenv("CONCURRENCY","10"))
OPS=int(__import__("os").getenv("MIXED_OPERATIONS","300"))
SEED=int(__import__("os").getenv("RANDOM_SEED","42"))

def measure(fn, ids):
    for i in range(WARM): fn(ids[i%len(ids)])
    vals=[]; errors=[]
    for i in range(ITER):
        try:
            t=time.perf_counter(); fn(ids[i%len(ids)])
            vals.append((time.perf_counter()-t)*1000)
        except Exception as e:
            errors.append(type(e).__name__+": "+str(e)[:160])
    out=summarize(vals); out["errors"]=errors[:10]; return out

def mixed(name):
    def worker(n):
        db=get(name); rng=random.Random(SEED+n); ids=start_nodes(SEED+n,100)
        done=0; errors=[]
        try:
            for i in range(max(1,OPS//CONC)):
                u=rng.choice(ids)
                if rng.random()<0.70: db.one_hop(u)
                else: db.write(u,i)
                done+=1
        except Exception as e: errors.append(type(e).__name__+": "+str(e)[:160])
        finally: db.close()
        return done,errors
    t=time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=CONC) as ex:
        rr=list(ex.map(worker,range(CONC)))
    elapsed=time.perf_counter()-t
    return {"concurrency":CONC,"read_ratio":0.70,"write_ratio":0.30,
            "completed_operations":sum(x[0] for x in rr),
            "elapsed_seconds":elapsed,
            "throughput_qps":sum(x[0] for x in rr)/elapsed,
            "errors":[e for x in rr for e in x[1]][:20]}

if len(sys.argv)!=2: raise SystemExit("Usage: python scripts/run_benchmark.py <platform>")
name=sys.argv[1]; db=get(name); ids=start_nodes(SEED,150)
rows=[]
try:
    tests=[
        ("1-hop",lambda u:db.one_hop(u)),
        ("2-hop",lambda u:db.two_hop(u)),
        ("3-hop",lambda u:db.three_hop(u)),
        ("point-lookup",lambda u:db.point(u)),
        ("filtered-lookup",lambda u:db.filtered(group_for_user(u))),
        ("aggregation",lambda u:db.aggregate()),
    ]
    for label,fn in tests:
        print("Running",label)
        rows.append({"platform":name,"workload":label,**measure(fn,ids)})
    rows.append({"platform":name,"workload":"mixed-workload",**mixed(name)})
finally:
    db.close()

out=ROOT/"results"; out.mkdir(exist_ok=True)
(out/f"{name}.json").write_text(json.dumps({
    "platform":name,
    "dataset":{k:v for k,v in metadata().items() if k!="node_ids"},
    "settings":{"iterations":ITER,"warmup":WARM,"concurrency":CONC,"mixed_operations":OPS,"seed":SEED},
    "results":rows},indent=2),encoding="utf-8")
print("Saved",out/f"{name}.json")
