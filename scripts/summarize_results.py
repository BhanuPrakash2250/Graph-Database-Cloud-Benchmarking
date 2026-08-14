import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/"results"; CHARTS=ROOT/"charts"; CHARTS.mkdir(exist_ok=True)
records=[]
for p in RESULTS.glob("*.json"):
    data=json.loads(p.read_text(encoding="utf-8"))
    records.extend(data["results"])

if not records:
    raise SystemExit("No benchmark results. Run run_benchmark.py first.")

df=pd.DataFrame(records)
df.to_csv(RESULTS/"results_matrix.csv",index=False)

reads=df[df.workload.isin(["1-hop","2-hop","3-hop","point-lookup","filtered-lookup","aggregation"])]
if not reads.empty:
    for metric,title,file in [
        ("p50_ms","Read latency p50","p50_read_latency.png"),
        ("p95_ms","Read latency p95","p95_read_latency.png")]:
        if metric in reads:
            ax=reads.pivot_table(index="workload",columns="platform",values=metric).plot(kind="bar")
            ax.set_ylabel("milliseconds"); ax.set_title(title)
            fig=ax.get_figure(); fig.tight_layout(); fig.savefig(CHARTS/file,dpi=180); plt.close(fig)

mixed=df[df.workload=="mixed-workload"]
if not mixed.empty:
    ax=mixed.set_index("platform")["throughput_qps"].plot(kind="bar")
    ax.set_ylabel("queries/sec"); ax.set_title("Mixed workload throughput")
    fig=ax.get_figure(); fig.tight_layout(); fig.savefig(CHARTS/"mixed_throughput.png",dpi=180); plt.close(fig)

print(df.to_markdown(index=False))
