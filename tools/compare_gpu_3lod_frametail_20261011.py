"""Compare stress frame-tail stability across the exact CFR GPU3LOD A/B.
The spectator camera and bot paths are not perfectly deterministic. This is
diagnostics, NOT a user gameplay 1% low guarantee.
"""
from pathlib import Path
import csv,statistics
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug\perf")
runs=[
 ("Retail PS1","2026-10-11_16-50-25_v2.0.8"),
 ("GPU 3LOD","2026-10-11_16-51-25_v2.0.8"),
 ("GPU 3LOD Z>=672","2026-10-11_16-53-24_v2.0.8")
]
metrics=("work_ms","mainframe_level_geometry_ms","render_submit_ms","mainframe_execute_instances_ms","swap_window_ms","gpu_frame_ms_latest")
for title,folder in runs:
 f=root/folder/"frame_times.csv"
 arr={key:[] for key in metrics}
 with f.open(encoding="utf-8-sig",newline="") as stream:
  reader=csv.DictReader(stream)
  for row in reader:
   if not (row["level_id"]=="13" and row["bool_demo_mode"]=="1"
           and row["game_mode1"]=="4194304" and row["loading_stage"]=="-1"):
    continue
   for key in metrics:arr[key].append(float(row[key]))
 def percentile(x,p):
  s=sorted(x)
  q=(len(s)-1)*p
  i=int(q)
  return s[i]*(1-(q-i))+s[min(i+1,len(s)-1)]*(q-i)
 x=arr["work_ms"]
 print(title,"frames",len(x),"mean FPS",round(1000/statistics.fmean(x),1),
       "p95 ms",round(percentile(x,.95),3),
       "p99 ms",round(percentile(x,.99),3),
       "fps 1pct framed",round(1000/percentile(x,.99),1))
 for key in metrics[1:]:
  a=arr[key]
  print("  ",key,"mean",round(statistics.fmean(a),3),"p99",round(percentile(a,.99),3))
