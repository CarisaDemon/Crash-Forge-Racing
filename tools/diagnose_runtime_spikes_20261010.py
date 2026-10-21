"""Read existing CF:R perf logs; does not launch or modify the game."""
import csv, statistics
from pathlib import Path
from collections import Counter,defaultdict
from sys import argv
home=Path(r"C:\Crash Team Racing")
source=Path(argv[1]) if len(argv)>1 else home/"Crash Team Racing Compiled Custom Music"/"debug"/"perf"/"2026-10-10_19-02-47_v2.0.8"/"frame_times.csv"
def value(r,k):
    try: return float(r.get(k,0) or 0)
    except: return 0.
def p(q,f):
    if not q:return 0.0
    a=sorted(q);i=(len(a)-1)*f;lo=int(i)
    return a[lo]*(1-(i-lo))+a[min(lo+1,len(a)-1)]*(i-lo)
cols=["work_ms","gpu_frame_ms_latest","game_logic_ms","mainframe_level_geometry_ms",
"mainframe_execute_instances_ms","render_submit_ms","level_draw_ovr_ms",
"level_renderlists_ms","level_sky_ms","particle_render_ms","swap_window_ms",
"draw_all_splits_ms","draw_otag_parse_ms","renderer_vertex_upload_ms",
"renderer_draw_triangles_ms","vram_upload_bytes","draw_calls","triangles"]
bylvl=defaultdict(list);allrows=[]
with source.open(encoding="utf-8-sig",newline="") as h:
    for r in csv.DictReader(h):
        if value(r,"loading_stage") not in (-1,0):continue
        if value(r,"draw_calls")<30:continue
        allrows.append(r)
        bylvl[r.get("level_id","?")].append(r)
print("SOURCE",source,"GAMEPLAY FRAMES",len(allrows),"LEVELS",sorted([(k,len(v)) for k,v in bylvl.items()],key=lambda kv:-kv[1]))
def report(label,rs):
    w=[value(r,"work_ms") for r in rs];g=[value(r,"gpu_frame_ms_latest") for r in rs]
    if not rs:return
    print("\nGROUP",label,"frames",len(rs),"work avg %.3f median %.3f p95 %.3f p99 %.3f max %.3f"%(statistics.mean(w),p(w,.5),p(w,.95),p(w,.99),max(w)))
    print("GPU async latest avg %.3f p95 %.3f p99 %.3f (not exact same-frame)"%(statistics.mean(g),p(g,.95),p(g,.99)))
    print("BELOW 5ms %.1f%% ABOVE10ms %.2f%% ABOVE20ms %.2f%%"%(100*sum(x<=5 for x in w)/len(w),100*sum(x>10 for x in w)/len(w),100*sum(x>20 for x in w)/len(w)))
    for k in cols[2:]:
        a=[value(r,k) for r in rs]
        if len(a)>0 and (statistics.mean(a)>.05 or p(a,.99)>.15):
            print("  %-34s avg=%6.3f p95=%7.3f p99=%7.3f max=%8.3f"%(k,statistics.mean(a),p(a,.95),p(a,.99),max(a)))
    for cut in (5,10,20):
        slow=[r for r in rs if value(r,"work_ms")>cut]
        print(" SLOW work >%dms frames %d dominant"% (cut,len(slow)),Counter(r.get("dominant_bucket") for r in slow).most_common(7))
        swap=[r for r in slow if value(r,"swap_window_ms") >= 0.7*value(r,"work_ms")]
        print("  swap >=70%% whole work",len(swap))
    top=sorted(rs,key=lambda x:value(x,"work_ms"),reverse=True)[:9]
    print(" WORST frames index,work,gpu,logic,instances,geom,sky,submit,swap,draws,dominant")
    for r in top:
        print(" ",r["frame_index"],*[round(value(r,k),2) for k in ("work_ms","gpu_frame_ms_latest","game_logic_ms","mainframe_execute_instances_ms","mainframe_level_geometry_ms","level_sky_ms","render_submit_ms","swap_window_ms","draw_calls")],r["dominant_bucket"])
if allrows:report("ALL rendered gameplay",allrows)
for k,rs in sorted(bylvl.items(),key=lambda kv:-len(kv[1])):
    if len(rs)>=300:report("level "+k,rs)
