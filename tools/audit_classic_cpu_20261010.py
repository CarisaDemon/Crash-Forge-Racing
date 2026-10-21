"""Read-only analysis of existing native CPU/GPU frame timings; never starts CTR."""
from pathlib import Path
import csv,statistics
d=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
names=("2026-10-10_14-49-47_v2.0.8","2026-10-10_18-00-33_v2.0.8")
keys=("work_ms","mainframe_execute_instances_ms","mainframe_level_geometry_ms",
      "level_renderlists_ms","level_draw_ovr_ms","draw_all_splits_ms",
      "renderer_vertex_upload_ms","renderer_draw_triangles_ms",
      "draw_otag_parse_ms","render_submit_ms","gpu_frame_ms_latest")
def pct(v,q):
 v=sorted(v)
 if not v:return 0.
 i=(len(v)-1)*q
 return v[int(i)]*(1-(i%1))+v[min(int(i)+1,len(v)-1)]*(i%1)
for name in names:
 p=d/name/"frame_times.csv"
 if not p.exists():continue
 with p.open(encoding="utf-8-sig",newline="") as f:rows=list(csv.DictReader(f))
 actual=[r for r in rows if r.get("level_id") not in ("41","","0") and float(r.get("draw_calls") or 0)>25]
 print("SESSION",name,"total",len(rows),"actual",len(actual))
 # Table by real level and compare the slowest decile rather than UI idle
 by={}
 for r in actual:by.setdefault(r.get("level_id"),[]).append(r)
 for level,vs in sorted(by.items(),key=lambda x:-len(x[1])):
  if len(vs)<50:continue
  slow=sorted(vs,key=lambda r:-float(r.get("work_ms",0)))[:max(30,len(vs)//10)]
  print(" LEVEL",level,"sample",len(vs),"fps",round(1000/statistics.mean(float(r["work_ms"]) for r in vs),1),
        "p95",round(pct([float(r["work_ms"]) for r in vs],.95),3),
        "p99",round(pct([float(r["work_ms"]) for r in vs],.99),3),
        "over5ms",round(100*sum(float(r["work_ms"])>5 for r in vs)/len(vs),1),"%")
  for k in keys:
   s=[float(r.get(k) or 0) for r in vs]
   h=[float(r.get(k) or 0) for r in slow]
   print("  %-34s mean %.3fms p95 %.3fms slow10avg %.3fms"%(k,statistics.mean(s),pct(s,.95),statistics.mean(h)))
