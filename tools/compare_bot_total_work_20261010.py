"""Read-only: compare directly timed 8-bot CPU work with complete per-frame
Oxide Station timings. No game launch, no source/binary mutation.
Reports overhead caveats and does not allocate shared GPU time to bots.
"""
from pathlib import Path
import csv, statistics, collections, re
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
folder=root/"debug"/"perf"/"2026-10-10_23-22-19_v2.0.8"
log=root/"debug"/"qa_sweeps"/"baseline_runtime.log"
session=log.read_text(encoding="utf-8",errors="replace")
start=re.search(r"measurement started at profiler frame=(\d+)",session)
finish=re.search(r"\[PERF TEST\] RESULT frames=(\d+)",session)
if not start or not finish:raise SystemExit("Missing complete benchmark markers")
begin=int(start.group(1)); count=int(finish.group(1));end=begin+count
if count!=5000:raise SystemExit("Unexpected benchmark length="+str(count))
frame={}
with (folder/"frame_times.csv").open(encoding="utf-8-sig",newline="") as f:
 for row in csv.DictReader(f):
  i=int(row["frame_index"])
  if begin<=i<end:frame[i]=row
if len(frame)!=count:raise SystemExit("Incomplete per-frame CSV %d/%d"%(len(frame),count))
bybot=collections.defaultdict(list)
sums={i:[0.0,0.0,0,0] for i in frame}
with (folder/"bot_profile.csv").open(encoding="utf-8-sig",newline="") as f:
 for row in csv.DictReader(f):
  i=int(row["frame"])
  if i not in frame:continue
  b=int(row["driver_id"]);bybot[b].append(row)
  sums[i][0]+=float(row["ai_cpu_ms"]);sums[i][1]+=float(row["render_cpu_ms"])
  sums[i][2]+=int(row["ai_calls"]);sums[i][3]+=int(row["render_calls"])
def f(row,key):
 try:return float(row.get(key,0) or 0.0)
 except ValueError:return 0.0
def mean(vals):return statistics.mean(vals) if vals else 0.
def quant(vals,p):
 s=sorted(vals);pos=(len(s)-1)*p;lo=int(pos);frac=pos-lo
 return s[lo]*(1-frac)+s[min(lo+1,len(s)-1)]*frac
metric=["work_ms","game_logic_ms","mainframe_level_geometry_ms","level_sky_ms",
        "level_draw_ovr_ms","mainframe_execute_instances_ms","mainframe_effects_ms",
        "particle_render_ms","mainframe_hud_ms","draw_otag_parse_ms",
        "render_submit_ms","swap_window_ms","gpu_frame_ms_latest",
        "draw_calls","triangles","texture_binds","gpu_splits"]
print("SESSION",folder.name,"measured_range",begin,end,"frames",len(frame),"bots",len(bybot))
t=sorted(frame);total=[f(frame[i],"work_ms") for i in t]
ai=[sums[i][0] for i in t];rend=[sums[i][1] for i in t]
direct=[ai[j]+rend[j] for j in range(len(t))]
rest=[max(0.,total[j]-direct[j]) for j in range(len(t))]
print("\nFRAME mean_work_ms=%.4f p95=%.4f p99=%.4f avg_fps=%.1f"%(
 mean(total),quant(total,.95),quant(total,.99),1000/mean(total)))
for label,v in (("Bots direct measured AI+model CPU",direct),
 ("  AI BOTS_ThTick_Drive",ai),
 ("  model prep RenderBucket_Execute",rend),
 ("Remainder of frame (not all 'no bots')",rest)):
 print("%-44s avg=%8.5fms p95=%8.5fms p99=%8.5fms frac_frame=%6.2f%%"%(
 label,mean(v),quant(v,.95),quant(v,.99),100*mean(v)/mean(total)))
print("\nPER-FRAME STAGES: note several nested; DO NOT ADD.")
for k in metric:
 v=[f(frame[i],k) for i in t]
 print("%-36s avg=%8.4f p95=%8.4f p99=%8.4f"%(
 k,mean(v),quant(v,.95),quant(v,.99)))
print("\nPER-BOT direct active 5000 frames and model preparation calls")
for bot,rs in sorted(bybot.items()):
 a=[float(x["ai_cpu_ms"])+float(x["render_cpu_ms"]) for x in rs]
 c=[int(x["render_calls"]) for x in rs]
 kind=collections.Counter((x["character_id"],x["kart_id"],x["wheels_id"],x["kart_color"]) for x in rs)
 print("bot=%d n=%d directAvg=%.5fms p95=%.5fms render_calls_per_frame=%.3f id=%s"%(
 bot,len(rs),mean(a),quant(a,.95),mean(c),kind.most_common(1)))
print("\nGPU timings are whole-frame async (not per bot). Bot shader/triangle/GPU effects and"
      " physics shared outside AI tick are part of remainder, so this is a lower-bound"
      " attribution, not the exact total cost of removing bots.")
print("THEORETICAL perfect removal ONLY direct measured work: avg work=%.4fms, fps=%.1f"
      %(mean(total)-mean(direct),1000/(mean(total)-mean(direct))))
slow=[i for i in t if f(frame[i],"work_ms")>5.0]
print(">5MS frames=",len(slow))
if slow:
 print(">5MS mean_work=%.3fms mean_direct_bot=%.3fms mean_direct_share=%.1f%%"%(
 mean([f(frame[i],"work_ms") for i in slow]),
 mean([sums[i][0]+sums[i][1] for i in slow]),
 100*mean([sums[i][0]+sums[i][1] for i in slow])/mean([f(frame[i],"work_ms") for i in slow])))
 print(">5ms dominant=",collections.Counter(frame[i]["dominant_bucket"] for i in slow).most_common(7))
