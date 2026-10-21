"""Read-only menu performance A/B from focused identical QA sandbox.
Use the same scene subset and last 8000 frames to reduce logo/startup noise.
"""
import csv,statistics,re
from pathlib import Path
from collections import Counter
w=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
p=w/"debug"/"menu_ab"
cols=["work_ms","mainframe_level_geometry_ms","mainframe_execute_instances_ms",
 "mainframe_effects_ms","mainframe_ui_ms","draw_otag_parse_ms","render_submit_ms",
 "renderer_vertex_upload_ms","renderer_draw_triangles_ms","swap_window_ms","gpu_frame_ms_latest",
 "draw_calls","triangles","gpu_splits","shader_switches","texture_binds"]
def fl(x,k):
 try:return float(x.get(k,0) or 0)
 except:return 0.
def percentile(x,f):
 v=sorted(x);z=(len(v)-1)*f;k=int(z)
 return v[k]*(1-(z-k))+v[min(len(v)-1,k+1)]*(z-k)
groups={}
for name in ("main","old_pgo","stage4","stage11"):
 loc=p/(name+"_perf_session.txt")
 if not loc.exists():continue
 path=Path(loc.read_text(encoding="utf-8").strip())/"frame_times.csv"
 if not path.exists():print(name,"no CSV",path);continue
 with path.open(encoding="utf-8-sig",newline="") as f:
  rows=list(csv.DictReader(f))
 counts=Counter((r.get("level_id","?"),r.get("game_mode1","?")) for r in rows)
 print("\nVERSION",name,"frames",len(rows),"LEVEL_AND_MODE",counts.most_common(10))
 # Ignore loading/intro and compare final stable menu state, not first 2000 frames.
 # Title currently reports level_id=39 for active scene.
 menu=[r for r in rows if r.get("level_id")=="39" and fl(r,"loading_stage")<=0 and fl(r,"draw_calls")>10]
 if not menu:
  most=counts.most_common(1)[0][0][0] if counts else "-"
  menu=[r for r in rows if r.get("level_id")==most and fl(r,"loading_stage")<=0]
 if len(menu)>=4000:menu=menu[-8000:]
 if not menu:
  print(name,"NO MENU FRAMES found");continue
 print("MENUS",name,"n",len(menu),"minIndex",menu[0]["frame_index"],"maxIndex",menu[-1]["frame_index"])
 stats={}
 for k in cols:
  values=[fl(r,k) for r in menu]
  stats[k]=(statistics.mean(values),percentile(values,.95),percentile(values,.99))
  print(" %-36s avg=%8.4f p95=%8.4f p99=%8.4f"%(k,*stats[k]))
 good=[fl(r,"work_ms")<=1.0 for r in menu]
 print("WORK FPS BY MEAN",round(1000/stats["work_ms"][0],1),"under1ms",round(100*sum(good)/len(good),1),"%")
 groups[name]=stats
if "main" in groups:
 base=groups["main"]
 for name in ("old_pgo","stage4","stage11"):
  if name not in groups:continue
  print("\nDELTA",name,"vs current MAIN; negative time=better")
  for k in cols:
   a=base[k][0];b=groups[name][k][0]
   if a>0:
    print(" %-36s delta=%+.4f percentage=%+.1f%%"%(k,b-a,100*(b/a-1)))
