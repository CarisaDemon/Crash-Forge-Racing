"""Read installed CF:R profiler CSV and isolate real game vs idle/menu.
No game launch or UI interaction; output only aggregated measurements.
"""
from pathlib import Path
import csv,collections,statistics,sys,time
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf\2026-10-11_00-34-14_v2.0.8\frame_times.csv")
fields=["total_ms","swap_window_ms","mainframe_level_geometry_ms","level_sky_ms","mainframe_execute_instances_ms","render_submit_ms","gpu_frame_ms_latest","draw_calls","level_draw_ovr_ms"]
groups={}
states=collections.Counter()
start=time.monotonic()
with p.open(encoding="utf-8-sig",newline="") as f:
 r=csv.reader(f)
 head=next(r)
 ix={v:head.index(v) for v in ("level_id","game_mode1","loading_stage","bool_demo_mode",*fields)}
 n=0
 for row in r:
  n+=1
  if n%400000==0:
   print("STREAM_READ_ROWS",n,"seconds",round(time.monotonic()-start,1),flush=True)
  level=row[ix["level_id"]];stage=row[ix["loading_stage"]]
  if stage!="-1":
   continue
  demo=row[ix["bool_demo_mode"]]
  mode=row[ix["game_mode1"]]
  states[(level,demo,mode)]+=1
  if level not in groups:groups[level]={"count":0,"sums":[0.0]*len(fields),"over5":0,"over10":0,"dominant":collections.Counter(),"work":[],"swap":[]}
  g=groups[level];g["count"]+=1
  nums=[float(row[ix[k]]) for k in fields]
  for i,x in enumerate(nums):g["sums"][i]+=x
  if nums[0]>5:g["over5"]+=1
  if nums[0]>10:
   g["over10"]+=1
   keys=fields[1:6]
   # These scopes can overlap; dominant identifies largest bucket,
   # not a sum of all buckets.
   k=max(range(1,6),key=lambda j:nums[j])
   g["dominant"][fields[k]]+=1
  g["work"].append(nums[0])
  g["swap"].append(nums[1])
print("TOTAL_CSV_ROWS",n,"SECONDS",round(time.monotonic()-start,1),flush=True)
print("TOP_ACTIVE_STATES",states.most_common(20),flush=True)
def pctl(vals,p):
 s=sorted(vals)
 return s[min(len(s)-1,int(p*(len(s)-1)))]
for level,g in sorted(groups.items(),key=lambda kv:kv[1]["count"],reverse=True)[:18]:
 ct=g["count"]
 print("LEVEL",level,"N",ct,"FPS",round(1000*ct/g["sums"][0],2),
       "P95_MS",round(pctl(g["work"],.95),3),"P99_MS",round(pctl(g["work"],.99),3),
       "SLOW>10",g["over10"],"SWAP_P99",round(pctl(g["swap"],.99),3),flush=True)
 print(" MEANS",[(key,round(x/ct,3)) for key,x in zip(fields,g["sums"])],
       "SLOW_DOMINANT",g["dominant"].most_common(),flush=True)
