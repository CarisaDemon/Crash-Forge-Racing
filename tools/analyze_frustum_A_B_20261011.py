from pathlib import Path
import csv,statistics,re
from PIL import Image,ImageChops,ImageStat
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug")
out=root/"qa_sweeps"
perf=root/"perf"
modes=("native","retail")
result={}
pics={}
for mode in modes:
 logf=out/f"frustum_{mode}_runtime.log"
 log=logf.read_text(errors="replace")
 result_line=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\r\n]*",log)
 assert result_line,mode+" incomplete benchmark"
 print("PERF_LOG",mode,result_line[-1])
 if mode=="retail":assert "PS1 retail frustum forced in 8-bot stress" in log
 session={"native":"2026-10-11_17-14-20_v2.0.8",
          "retail":"2026-10-11_17-15-23_v2.0.8"}[mode]
 f=perf/session/"frame_times.csv"
 assert f.is_file(),(mode,f)
 columns=("total_ms","mainframe_level_geometry_ms","level_renderlists_ms",
          "level_draw_ovr_ms","render_submit_ms","mainframe_execute_instances_ms")
 rows={key:[] for key in columns}
 with f.open(encoding="utf-8-sig",newline="") as csvfile:
  for row in csv.DictReader(csvfile):
   if not(row["level_id"]=="13" and row["bool_demo_mode"]=="1" and
          row["game_mode1"]=="4194304" and row["loading_stage"]=="-1"):
    continue
   for k in columns:rows[k].append(float(row[k]))
 assert 4500<=len(rows["total_ms"])<=5500,(mode,len(rows["total_ms"]),f)
 x=sorted(rows["total_ms"])
 result[mode]=dict(fps=1000/statistics.fmean(x),p95=x[int(len(x)*.95)],
                   p99=x[int(len(x)*.99)])
 print("BENCH",mode,"fps",round(result[mode]["fps"],1),
       "P95ms",round(result[mode]["p95"],3),
       "P99ms",round(result[mode]["p99"],3),
       "renderlists",round(statistics.fmean(rows["level_renderlists_ms"]),3),
       "geometry",round(statistics.fmean(rows["mainframe_level_geometry_ms"]),3),
       "submit",round(statistics.fmean(rows["render_submit_ms"]),3),
       "N",len(x))
 pics[mode]=Image.open(out/f"frustum_{mode}_after.ppm").convert("RGB")
a,b=[pics[k] for k in modes]
a=a.crop((0,40,a.width,a.height))
b=b.crop((0,40,b.width,b.height))
delta=ImageChops.difference(a,b)
n=delta.convert("L").point(lambda v:255 if v>5 else 0).histogram()[255]
print("VISUAL_COMPARE_SAME_FRAMEINDEX_DIFFERENT_RUNS_CHANGED_PCT",
      round(100*n/(a.width*a.height),3),
      "AVG_RGB",[round(t,3) for t in ImageStat.Stat(delta).mean],
      "BBOX",delta.getbbox())
native=result["native"];retail=result["retail"]
fpgain=(native["fps"]/retail["fps"]-1)*100
p99gain=(retail["p99"]/native["p99"]-1)*100
print("NATIVE_VS_RETAIL_GAINS",round(fpgain,2),"pct FPS,",
      round(p99gain,2),"pct p99-reciprocal FPS")
print("SCREENING_PASS",fpgain>=25 and p99gain>=20)
print("SCREENING_NEEDS_SAME_CAMERA_PIXEL_PARITY","YES")
