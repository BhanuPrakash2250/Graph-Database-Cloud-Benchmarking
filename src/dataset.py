import csv, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDGE_FILE = ROOT / "data" / "edges.csv"
META_FILE = ROOT / "data" / "dataset_metadata.json"

def read_edges():
    with EDGE_FILE.open(newline="", encoding="utf-8") as f:
        return [(int(r["source"]), int(r["target"])) for r in csv.DictReader(f)]

def metadata():
    return json.loads(META_FILE.read_text(encoding="utf-8"))

def start_nodes(seed=42, count=150):
    rng = random.Random(seed)
    ids = metadata()["node_ids"]
    return rng.sample(ids, min(count, len(ids)))

def group_for_user(uid):
    return uid % 10
