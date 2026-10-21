from pathlib import Path
import csv,statistics,re
from PIL import Image,ImageChops,ImageStat
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug")
out=root/"qa_sweeps"
perf=root/"perf"
modes=["baseline","projection","selector"]
baseline=None
result={}
def percentile(data,p):
 values=sorted(data)
 i=int((len(values)-1)*p)
 return values[i]
for mode in modes:
 runtime=(out/f"cpu_pivot_{mode}.log").read_text(errors="replace")
 lines=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\r\n]*",runtime)
 assert lines,mode+" missing complete PERF"
 print("PERF_RESULT",mode,lines[-1])
 sessions=[x for x in perf.iterdir() if x.is_dir() and x.name in
           re.findall(r"2026-10-11_\d\d-\d\d-\d\d_v2\.0\.8",runtime)]
 if not sessions:
  # run script's tail emits PERF_SESSION path but its copied runtime lacks that:
  # look for CSV folder matching timestamp of the copied benchmark log.
  stamp=(out/f"cpu_pivot_{mode}.log").stat().st_mtime
  sessions=sorted((x for x in perf.iterdir() if x.is_dir()),
                  key=lambda x:abs(x.stat().st_mtime-stamp))[:1]
 assert sessions,mode+" session not found"
 csvp=sessions[0]/"frame_times.csv"
 data={key:[] for key in ("work_ms","mainframe_level_geometry_ms","level_draw_ovr_ms",
                          "render_submit_ms","swap_window_ms","gpu_frame_ms_latest")}
 with csvp.open(encoding="utf-8-sig",newline="") as f:
  for row in csv.DictReader(f):
   if not (row["level_id"]=="13" and row["bool_demo_mode"]=="1" and
           row["game_mode1"]=="4194304" and row["loading_stage"]=="-1"):
    continue
   for key in data:data[key].append(float(row[key]))
 assert 4500<=len(data["work_ms"])<=5500,(mode,len(data["work_ms"]))
 mean=statistics.mean(data["work_ms"])
 result[mode]=(mean,percentile(data["work_ms"],.95),percentile(data["work_ms"],.99))
 print("WORK",mode,"rows",len(data["work_ms"]),"ms",round(mean,4),
       "FPS",round(1000/mean,1),"P95",round(result[mode][1],3),"P99",round(result[mode][2],3),
       "GEOMETRY",round(statistics.mean(data["mainframe_level_geometry_ms"]),4),
       "OT",round(statistics.mean(data["level_draw_ovr_ms"]),4),
       "SUBMIT",round(statistics.mean(data["render_submit_ms"]),4))
 full=Image.open(out/f"cpu_pivot_{mode}_after.ppm").convert("RGB")
 if baseline is None:baseline=full
 else:
  # HUD FPS counter is dynamic. Exclude the first 40 rows, and compare
  # the frame's spatial coverage. This may still include bot motion.
  a=baseline.crop((0,40,full.width,full.height))
  b=full.crop((0,40,full.width,full.height))
  delta=ImageChops.difference(a,b)
  n=delta.convert("L").point(lambda z:255 if z>5 else 0).histogram()[255]
  diffpct=100*n/(a.width*a.height)
  print("VISUAL",mode,"percent_gt5_exHUD",round(diffpct,3),
        "mean_RGB",[round(x,4) for x in ImageStat.Stat(delta).mean],
        "bbox",delta.getbbox())
r=result["baseline"]
for mode in modes[1:]:
 v=result[mode]
 faster=(r[0]/v[0]-1)*100
 tail=(r[2]/v[2]-1)*100
 print("DECISION",mode,"gain_fps_pct",round(faster,2),"gain_reciprocal_p99_pct",
       round(tail,2),"passes_speed_gate",faster>=25 and tail>=20,
       "NEEDS_PIXEL_VALIDATION_TRUE")
