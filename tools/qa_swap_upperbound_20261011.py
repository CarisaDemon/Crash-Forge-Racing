"""Bound the MAX theoretical 200FPS benefit of removing SwapWindow entirely.
This does not assume the driver wait can truly be eliminated; just subtracts
the already measured swap bucket from the SAME frame's total.
"""
from pathlib import Path
import csv,statistics,json
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tests\swap_decouple_final_20261011")
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
for name in ("decoupled_A","present_every_frame","decoupled_B"):
    f=root/(name+".json")
    if not f.exists():continue
    m=json.loads(f.read_text(encoding="utf8"))
    rows=[]
    with (p/m["session"]/"frame_times.csv").open(newline="",encoding="utf8",errors="replace") as h:
        for row in csv.DictReader(h):
            if all(row.get(k)==v for k,v in (("level_id","13"),("game_mode1","4194304"),
                  ("bool_demo_mode","1"),("loading_stage","-1"))):
                rows.append(row)
    total=[float(r["total_ms"]) for r in rows]
    swap=[float(r["swap_window_ms"]) for r in rows]
    without=[max(0,t-s) for t,s in zip(total,swap)]
    slow=sum(t>5 for t in total)
    slowWithout=sum(x>5 for x in without)
    p95=lambda x:sorted(x)[int(.95*(len(x)-1))]
    print("BOUNDS",name,"frames",len(rows),
          "FPS_actual",round(1000/statistics.fmean(total),2),
          "FPS_if_swap_zero",round(1000/statistics.fmean(without),2),
          "slow_frames_actual",slow,"slow_if_swap_zero",slowWithout,
          "slow_recoverable_by_perfect_swap",slow-slowWithout,
          "recoverable_fraction_pct",round(100*(slow-slowWithout)/slow,2) if slow else 0,
          "p95_actual",p95(total),"p95_if_swap_zero",p95(without))
