"""Compare presentation pacing by approximately matched scene load (draws+tris).
No executable interaction, read-only stress CSVs.
"""
from pathlib import Path
from collections import defaultdict
from statistics import mean
import json,csv
ROOT=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tests\swap_pacing_20261011")
PERF=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
MODES=("unlimited","cap240","cap200")
def load(mode):
    meta=json.loads((ROOT/(mode+".json")).read_text("utf-8"))
    f=PERF/meta["session"]/"frame_times.csv"
    rows=[]
    with f.open(newline="",encoding="utf-8",errors="replace") as f:
        for r in csv.DictReader(f):
            if r.get("level_id")=="13" and r.get("game_mode1")=="4194304" and r.get("bool_demo_mode")=="1" and r.get("loading_stage")=="-1":
                draws=int(r["draw_calls"]);tris=int(r["triangles"])
                # broad enough bins for several hundred matched frames
                sig=(draws//50,tris//1000)
                rows.append((sig,float(r["work_ms"]),float(r["total_ms"]),
                             float(r["swap_window_ms"]),draws,tris))
    return rows
def qt(v,p):return sorted(v)[int(p*(len(v)-1))]
def table(rows):
    by=defaultdict(list)
    for r in rows:by[r[0]].append(r)
    return by
runs={m:table(load(m)) for m in MODES}
joint=set.intersection(*(set(b.keys()) for b in runs.values()))
usable=[sig for sig in joint if min(len(runs[m][sig]) for m in MODES)>=15]
usable.sort(key=lambda sig:-sum(len(runs[m][sig]) for m in MODES))
print("COMMON_WORKLOAD_BINS",len(usable),"min15permode")
for sig in usable[:25]:
    print("BIN draws",f"{sig[0]*50}-{sig[0]*50+49}",
          "triangles",f"{sig[1]*1000}-{sig[1]*1000+999}")
    for m in MODES:
        data=runs[m][sig]
        print(" ",m,"n",len(data),
             "mean_work",round(mean(r[1] for r in data),3),
             "p95_work",round(qt([r[1] for r in data],.95),3),
             "mean_swap",round(mean(r[3] for r in data),3),
             "p95_swap",round(qt([r[3] for r in data],.95),3),
             "slow_work_over5",sum(r[1]>5 for r in data))
print("COMPARE_TOTAL_MATCHED")
for m in MODES:
    matched=[r for sig in usable for r in runs[m][sig]]
    if not matched:continue
    print(m,"frames",len(matched),"workMean",round(mean(r[1] for r in matched),3),
          "workP95",round(qt([r[1] for r in matched],.95),3),
          "swapMean",round(mean(r[3] for r in matched),3),
          "swapP95",round(qt([r[3] for r in matched],.95),3),
          "workOver5",sum(r[1]>5 for r in matched))
