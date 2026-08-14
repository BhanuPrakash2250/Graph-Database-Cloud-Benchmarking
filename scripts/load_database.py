import sys, json
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.dataset import read_edges
from src.adapters import get

if len(sys.argv)!=2: raise SystemExit("Usage: python scripts/load_database.py <platform>")
name=sys.argv[1]
db=get(name)
try:
    print("Resetting...")
    db.reset()
    print("Loading...")
    result=db.load(read_edges())
    print(json.dumps(result,indent=2))
    print("Creating indexes...")
    db.indexes()
finally:
    db.close()
