"""Compare only stable root Mods overlay (no Crash) with both binaries.
The scene is level=39, game_mode=8192, exactly 10 draw calls, zero
visible instance draw cost, after Mods-button mouse-click. Source CSV only.
"""
from pathlib import Path
import csv,statistics,math
from collections import Counter
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug\menu_mods_ab")
keys=("work_ms","mainframe_execute_instances_ms","mainframe_ui_ms",
      "draw_otag_parse_ms","render_submit_ms","gpu_frame_ms_latest",
      "swap_window_ms","renderer_vertex_upload_ms","renderer_draw_triangles_ms",
      "mainframe_game_logic_ms","draw_calls","triangles","texture_binds",
      "gpu_splits","vram_upload_bytes")
def f(r,k):
 try:return float(r.get(k,0) or 0)
 except:return 0.
def pt(s,p):
 s=sorted(s); q=(len(s)-1)*p; i=int(q);return s[i]*(1-(q-i))+s[min(len(s)-1,i+1)]*(q-i)
def load(n):
 pfile=root/(n+"_perf_session.txt")
 if not pfile.exists():raise RuntimeError("No bench for "+n)
 csv_file=Path(pfile.read_text(encoding="utf-8").strip())/"frame_times.csv"
 with csv_file.open(encoding="utf-8-sig",newline="") as h:rows=list(csv.DictReader(h))
 counts=Counter((r["level_id"],r["game_mode1"],r["draw_calls"]) for r in rows)
 print("RUN",n,"all",len(rows),"top scene signatures",counts.most_common(7))
 # Stable root Mods exactly: 0 expensive characters, ten UI/overlay draws.
 mods=[r for r in rows if r["level_id"]=="39" and
       r["game_mode1"]=="8192" and 7<=f(r,"draw_calls")<=16 and
       f(r,"mainframe_execute_instances_ms")<=.01]
 if len(mods)<2000:
  print("WARNING Mods signature missing",n,len(mods))
  return None
 if len(mods)>14000:mods=mods[-14000:]
 print("VERIFIED_MODS",n,"n",len(mods),"firstFrame",mods[0]["frame_index"],
       "lastFrame",mods[-1]["frame_index"],
       "avgDraws",round(statistics.mean(f(r,"draw_calls") for r in mods),2))
 s={}
 for k in keys:
  a=[f(r,k) for r in mods];s[k]=(statistics.mean(a),pt(a,.95),pt(a,.99),max(a))
  print("%-36s avg=%8.4f p95=%8.4f p99=%8.4f max=%7.3f"%(k,*s[k]))
 good=sum(f(r,"work_ms")<=.5 for r in mods)
 print("FPS effective by average",round(1000/s["work_ms"][0],1),
       "under0.5ms",round(100*good/len(mods),1),"%")
 print()
 return s
current=load("main")
previous=load("old_pgo")
trained=load("current_pgo")
if current and previous:
 print("DELTA CURRENT vs OLD (negative time is improvement)")
 for k in keys:
  a=previous[k][0];b=current[k][0]
  print("%-36s mean_delta=%+.4f relative=%+.1f%%"%(k,b-a,100*(b/a-1) if a else 0))
 print("FPS change current minus old:",
       round(1000/current["work_ms"][0]-1000/previous["work_ms"][0],1))
