"""Single-run paired benchmark: every other legacy 30Hz simulation tick
skips BOT 3D model submission, while retaining all eight AI/physics drivers.
Camera/track/bot loadouts unchanged, background scene continuously running.
Paired averages, not a per-bot GPU timing claim.
"""
from pathlib import Path
from collections import defaultdict, Counter
import csv,re,statistics,math
qa=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
log=(qa/"debug"/"qa_sweeps"/"bot_visual_ab_runtime.log").read_text(encoding="utf-8",errors="replace")
begin=re.search(r"measurement started at profiler frame=(\d+)",log)
finish=re.search(r"\[PERF TEST\] RESULT frames=(\d+)",log)
session=re.search(r"\[CTR Perf\] capturing frame times:\s+(debug/perf/[^\s]+/frame_times.csv)",log)
if not all((begin,finish,session)):raise SystemExit("Missing measurement markers")
start=int(begin.group(1));stop=start+int(finish.group(1))
folder=(qa/Path(session.group(1).replace("/","\\"))).parent
frame={}
with (folder/"frame_times.csv").open(encoding="utf-8-sig",newline="") as f:
 for r in csv.DictReader(f):
  idx=int(r["frame_index"])
  if start<=idx<stop:frame[idx]=r
bot_by_frame=defaultdict(lambda:{"ai":0.,"render":0.,"render_calls":0,"bots":0})
with (folder/"bot_profile.csv").open(encoding="utf-8-sig",newline="") as f:
 for r in csv.DictReader(f):
  idx=int(r["frame"])
  if idx not in frame:continue
  b=bot_by_frame[idx]
  b["ai"]+=float(r["ai_cpu_ms"])
  b["render"]+=float(r["render_cpu_ms"])
  b["render_calls"]+=int(r["render_calls"])
  b["bots"]+=1
def val(r,k):
 try:return float(r.get(k,0) or 0)
 except:return 0.
def avg(a):return statistics.mean(a) if a else 0.
def pct(a,p):
 a=sorted(a);i=(len(a)-1)*p;j=int(i)
 return a[j]*(1-(i-j))+a[min(j+1,len(a)-1)]*(i-j)
fields=["work_ms","game_logic_ms","mainframe_level_geometry_ms","mainframe_execute_instances_ms",
"mainframe_effects_ms","draw_otag_parse_ms","render_submit_ms","swap_window_ms",
"gpu_frame_ms_latest","draw_calls","triangles","texture_binds","gpu_splits"]
phases={0:[],1:[]}
ticks=defaultdict(list)
for idx,r in frame.items():
 sim=int(r["frameCounter"])
 hidden=(sim&1)==0
 phases[0 if hidden else 1].append(idx)
 ticks[sim].append(idx)
print("SESSION",folder.name,"measured frames",len(frame),"range",start,stop)
print("HIDDEN = EVEN sim tick, VISIBLE = ODD sim tick. AI/physics run in both.")
for phase,ids in phases.items():
 print("\nMODE",("HIDDEN" if phase==0 else "VISIBLE"),"frames",len(ids),
       "unique_sim_ticks",len({frame[i]["frameCounter"] for i in ids}))
 for field in fields:
  data=[val(frame[i],field) for i in ids]
  print("  %-39s mean=%8.4f p95=%8.4f p99=%8.4f"%(
    field,avg(data),pct(data,.95),pct(data,.99)))
 for bfield in ("ai","render","render_calls","bots"):
  data=[bot_by_frame[i][bfield] for i in ids]
  print("  direct BOT %-28s avg=%.5f"%(bfield,avg(data)))
stats={}
for field in fields:
 hidden=avg([val(frame[i],field) for i in phases[0]])
 visible=avg([val(frame[i],field) for i in phases[1]])
 stats[field]=(hidden,visible)
print("\nALL FRAME A/B DELTA VISIBLE MINUS HIDDEN, same session:")
for field,(h,v) in stats.items():
 print(" %-38s delta=%+.4f unit"% (field,v-h))
paired=defaultdict(list)
for tick,ids in ticks.items():
 if len(ids)<2:continue
 for field in fields:
  paired[(tick,field)]=avg([val(frame[i],field) for i in ids])
for field in ("work_ms","mainframe_execute_instances_ms","render_submit_ms","gpu_frame_ms_latest","draw_calls","triangles","mainframe_level_geometry_ms"):
 differences=[]
 for tick in sorted(ticks):
  if tick%2==0 and (tick+1) in ticks and len(ticks[tick])>1 and len(ticks[tick+1])>1:
   differences.append(paired[(tick+1,field)]-paired[(tick,field)])
 if differences:
  mean=avg(differences)
  ci95=1.96*statistics.stdev(differences)/math.sqrt(len(differences)) if len(differences)>1 else 0.
  print("PAIRED %s visible-minus-hidden mean=%+.4f 95%% approx_ci=+/-%.4f n=%d"%(field,mean,ci95,len(differences)))
print("Notes: grouped camera paths continue but differ slightly between adjacent physics ticks; 95% CI assumes independent pairs and is descriptive, not formal causal inference. GPU frame timer asynchronous from prior frame; do not assign it to individual bot meshes.")
